import asyncio
import logging
import httpx
from sqlalchemy import select
from app.database import AsyncSessionLocal
from app.models import Trade, TradeStatus
from api.routes import openalgo_state
from .executor import OPENALGO_API_URL, OPENALGO_API_KEY

logger = logging.getLogger(__name__)

async def fetch_open_positions():
    """
    Mock function to call openalgo openposition() API.
    Returns: List of open positions or None if failed.
    """
    try:
        async with httpx.AsyncClient() as client:
            # response = await client.get(
            #     f"{OPENALGO_API_URL}/api/v1/positions",
            #     headers={"Authorization": f"Bearer {OPENALGO_API_KEY}"}
            # )
            # response.raise_for_status()
            openalgo_state["rest_status"] = "CONNECTED"
            # return response.json().get("data", [])
            return []  # Mock empty positions
    except Exception as e:
        logger.error(f"Failed to fetch open positions: {e}")
        openalgo_state["rest_status"] = "DISCONNECTED"
        return None

async def start_reconciliation_task():
    """
    Runs every 60 seconds to reconcile DB trades with OpenAlgo broker positions.
    """
    logger.info("Starting OpenAlgo Reconciliation Loop (every 60s)...")
    while True:
        try:
            positions = await fetch_open_positions()
            
            if positions is not None:
                # Convert list of positions to a dictionary of {symbol: quantity}
                broker_positions = {p["symbol"]: p["quantity"] for p in positions}
                
                async with AsyncSessionLocal() as session:
                    result = await session.execute(
                        select(Trade).where(Trade.status == TradeStatus.ACTIVE)
                    )
                    active_trades = result.scalars().all()
                    
                    for trade in active_trades:
                        broker_qty = broker_positions.get(trade.symbol, 0)
                        
                        if broker_qty == 0:
                            # Position is zero in broker but ACTIVE in DB -> closed somewhere else
                            logger.warning(f"Reconciliation trigger: Trade {trade.id} ({trade.symbol}) not found in broker open positions. Marking CLOSED_MANUAL")
                            trade.status = TradeStatus.CLOSED_MANUAL
                            trade.remaining_quantity = 0
                            await session.commit()
                            
                            # Alternatively remove from active subscriptions
                            from .monitor import active_subscriptions
                            if trade.symbol in active_subscriptions:
                                active_subscriptions.remove(trade.symbol)
                                
                        elif broker_qty != trade.remaining_quantity:
                            logger.info(f"Reconciliation trigger: Trade {trade.id} qty updated from {trade.remaining_quantity} to {broker_qty}")
                            trade.remaining_quantity = broker_qty
                            await session.commit()
                            
        except Exception as e:
            logger.error(f"Error in reconciliation loop: {e}")
            
        await asyncio.sleep(60)
