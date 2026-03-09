import os
import httpx
import logging
from sqlalchemy import select
from app.database import AsyncSessionLocal
from app.models import Trade, TradeStatus

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

OPENALGO_API_URL = os.getenv("OPENALGO_API_URL", "http://openalgo:8080")
OPENALGO_API_KEY = os.getenv("OPENALGO_API_KEY", "your_api_key_here")

# Example wrapper for placing an order
async def place_order(symbol: str, exchange: str, action: str, quantity: int, price: float, order_type: str) -> bool:
    """
    Mock function to place order in OpenAlgo.
    In real usage, use the openalgo python SDK or correct REST endpoint.
    Retry logic implemented (3 times on network failure).
    """
    retries = 3
    for attempt in range(retries):
        try:
            async with httpx.AsyncClient() as client:
                # Simulated OpenAlgo endpoint
                # response = await client.post(
                #     f"{OPENALGO_API_URL}/api/v1/orders",
                #     json={"symbol": symbol, ...},
                #     headers={"Authorization": f"Bearer {OPENALGO_API_KEY}"}
                # )
                # response.raise_for_status()
                logger.info(f"Order placed: {action} {quantity} {symbol} @ {price} ({order_type})")
                return True
        except Exception as e:
            logger.error(f"Attempt {attempt + 1} failed: {e}")
            if attempt == retries - 1:
                return False
    return False

async def process_new_trade(trade_id: int):
    """
    Background task to execute entry order for a newly received trade.
    """
    async with AsyncSessionLocal() as session:
        trade = await session.get(Trade, trade_id)
        if not trade or trade.status != TradeStatus.ENTRY_PENDING:
            return

        logger.info(f"Processing trade ID: {trade.id} for {trade.symbol}")
        
        # Place entry order
        success = await place_order(
            symbol=trade.symbol,
            exchange=trade.exchange,
            action=trade.action,
            quantity=trade.quantity,
            price=trade.entry_price,
            order_type=trade.entry_order_type
        )
        
        if success:
            trade.status = TradeStatus.ACTIVE
            await session.commit()
            logger.info(f"Trade {trade.id} marked as ACTIVE")
            
            # Start monitoring this symbol
            from .monitor import subscribe_symbol
            await subscribe_symbol(trade.symbol)
        else:
            trade.status = TradeStatus.FAILED
            await session.commit()
            logger.error(f"Trade {trade.id} FAILED to execute entry order")
