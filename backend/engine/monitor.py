import json
import logging
import asyncio
import websockets
import os
import time
from sqlalchemy import select, update
from app.database import AsyncSessionLocal
from app.models import Trade, TradeStatus

logger = logging.getLogger(__name__)

OPENALGO_WS_URL = os.getenv("OPENALGO_WS_URL", "ws://openalgo:8080/ws")

# Keep track of active subscriptions
active_subscriptions = set()

# Shared state to be accessed by API
from api.routes import openalgo_state

async def subscribe_symbol(symbol: str):
    """
    Called by executor.py to dynamically add a symbol to the monitor
    """
    if symbol not in active_subscriptions:
        active_subscriptions.add(symbol)
        logger.info(f"Added symbol {symbol} to monitor list")
        # In actual implementation, send a subscription payload over the active WS connection
        pass

async def process_live_price(symbol: str, ltp: float):
    openalgo_state["last_tick_time"] = int(time.time())
    
    async with AsyncSessionLocal() as session:
        # Fetch all ACTIVE trades for this symbol
        result = await session.execute(
            select(Trade).where(Trade.symbol == symbol, Trade.status == TradeStatus.ACTIVE)
        )
        trades = result.scalars().all()
        
        for trade in trades:
            # Check exit conditions
            
            # 1. Stoploss condition
            stoploss_hit = False
            if trade.action == "BUY" and ltp <= trade.stoploss:
                stoploss_hit = True
            elif trade.action == "SELL" and ltp >= trade.stoploss:
                stoploss_hit = True
                
            if stoploss_hit:
                logger.info(f"Stoploss hit for Trade {trade.id} @ {ltp}")
                await trigger_exit(session, trade, TradeStatus.STOPLOSS_HIT, ltp, trade.stoploss_order_type)
                continue
                
            # 2. Target condition (assuming single ultimate target for simplicity, 
            # if using partial targets we would check remaining_quantity and target1/2/3)
            # For this simple implementation, we exit fully on target3 if set, else target1
            target_price = trade.target3 or trade.target2 or trade.target1
            if target_price:
                target_hit = False
                if trade.action == "BUY" and ltp >= target_price:
                    target_hit = True
                elif trade.action == "SELL" and ltp <= target_price:
                    target_hit = True
                    
                if target_hit:
                    logger.info(f"Target hit for Trade {trade.id} @ {ltp}")
                    await trigger_exit(session, trade, TradeStatus.TARGET_HIT, ltp, trade.target_order_type)


async def trigger_exit(session, trade, final_status: TradeStatus, price: float, order_type: str):
    """
    Implements Duplicate Exit Protection: Atomic update ACTIVE -> EXITING.
    """
    # Attempt atomic transition to EXITING
    stmt = (
        update(Trade)
        .where(Trade.id == trade.id, Trade.status == TradeStatus.ACTIVE)
        .values(status=TradeStatus.EXITING)
        .execution_options(synchronize_session=False)
    )
    result = await session.execute(stmt)
    
    if result.rowcount == 0:
        logger.warning(f"Trade {trade.id} exit race condition detected. Ignoring.")
        return
        
    await session.commit()
    logger.info(f"Trade {trade.id} status changed to EXITING atomically")
    
    # Place opposite order to square off
    exit_action = "SELL" if trade.action == "BUY" else "BUY"
    from .executor import place_order
    success = await place_order(
        symbol=trade.symbol,
        exchange=trade.exchange,
        action=exit_action,
        quantity=trade.remaining_quantity,
        price=price,  # If limit, else ignored if MARKET
        order_type=order_type
    )
    
    if success:
        # Mark as closed with the reason
        trade.status = final_status
        await session.commit()
        logger.info(f"Trade {trade.id} successfully exited and marked as {final_status}")
    else:
        # If exit fails after 3 retries, keep it exiting so manual intervention can happen
        logger.error(f"Trade {trade.id} failed to exit. Manual intervention required!")
        

async def start_websocket_monitor():
    """
    Continuous WebSocket loop with auto-reconnect.
    """
    logger.info("Starting OpenAlgo WebSocket Monitor...")
    
    # Load initially active trades on restart
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Trade).where(Trade.status.in_([TradeStatus.ACTIVE, TradeStatus.ENTRY_PENDING]))
        )
        trades = result.scalars().all()
        for t in trades:
            active_subscriptions.add(t.symbol)
            if t.status == TradeStatus.ENTRY_PENDING:
                from .executor import process_new_trade
                asyncio.create_task(process_new_trade(t.id))

    while True:
        try:
            # Websockets connection
            async with websockets.connect(OPENALGO_WS_URL) as ws:
                openalgo_state["ws_status"] = "CONNECTED"
                logger.info("Connected to OpenAlgo WebSocket")
                
                # Resubscribe to all active symbols
                if active_subscriptions:
                    pass # Send payload to WS
                
                while True:
                    message = await ws.recv()
                    data = json.loads(message)
                    
                    # Example payload from openalgo WS:
                    # {"symbol": "RELIANCE", "ltp": 2455.5}
                    symbol = data.get("symbol")
                    ltp = data.get("ltp")
                    
                    if symbol and ltp:
                        await process_live_price(symbol, ltp)

        except (websockets.ConnectionClosed, websockets.InvalidURI, Exception) as e:
            openalgo_state["ws_status"] = "DISCONNECTED"
            logger.error(f"WebSocket Error: {e}. Reconnecting in 5 seconds...")
            await asyncio.sleep(5)
