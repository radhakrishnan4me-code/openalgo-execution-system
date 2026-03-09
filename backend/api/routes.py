from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Dict

from app.database import get_db
from app.models import Trade, TradeStatus
from app.schemas import SignalPayload, TradeResponse
import time

router = APIRouter()

# Global start time for uptime
START_TIME = time.time()

# Dummy state for OpenAlgo connection (will be updated by the engine)
openalgo_state = {
    "rest_status": "DISCONNECTED",
    "ws_status": "DISCONNECTED",
    "last_tick_time": None
}

def get_uptime_str() -> str:
    uptime_seconds = int(time.time() - START_TIME)
    hours, remainder = divmod(uptime_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours}h {minutes}m {seconds}s"

@router.post("/signal", response_model=TradeResponse)
async def receive_signal(payload: SignalPayload, background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    # Create the trade
    new_trade = Trade(
        symbol=payload.symbol,
        exchange=payload.exchange,
        action=payload.action.upper(),
        quantity=payload.quantity,
        remaining_quantity=payload.quantity,
        entry_price=payload.entry_price,
        target1=payload.targets[0] if len(payload.targets) > 0 else None,
        target2=payload.targets[1] if len(payload.targets) > 1 else None,
        target3=payload.targets[2] if len(payload.targets) > 2 else None,
        stoploss=payload.stoploss,
        entry_order_type=payload.entry_order_type,
        target_order_type=payload.target_order_type,
        stoploss_order_type=payload.stoploss_order_type,
        status=TradeStatus.ENTRY_PENDING
    )
    
    db.add(new_trade)
    await db.commit()
    await db.refresh(new_trade)
    
    # We will trigger the engine executor here. 
    from engine.executor import process_new_trade
    background_tasks.add_task(process_new_trade, new_trade.id)
    
    return new_trade

@router.get("/system/status")
async def system_status(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(func.count(Trade.id)).where(Trade.status == TradeStatus.ACTIVE))
    active_trades = result.scalar()
    
    return {
        "openalgo_rest_status": openalgo_state["rest_status"],
        "openalgo_ws_status": openalgo_state["ws_status"],
        "active_trades": active_trades or 0,
        "last_tick_received": openalgo_state["last_tick_time"],
        "system_uptime": get_uptime_str()
    }

@router.get("/trades", response_model=List[TradeResponse])
async def get_trades(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Trade).order_by(Trade.created_at.desc()).offset(skip).limit(limit))
    return result.scalars().all()

@router.get("/test/api")
async def test_api():
    # Will trigger an API call to openalgo to test
    return {"status": "mock_success", "message": "Test OpenAlgo REST connectivity"}

@router.get("/test/websocket")
async def test_ws():
    # Will test ws connectivity
    return {"status": "mock_success", "message": "Test OpenAlgo WS connectivity"}

@router.post("/test/signal")
async def test_signal(background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    payload = SignalPayload(
        symbol="RELIANCE",
        exchange="NSE",
        action="BUY",
        quantity=10,
        entry_price=2450,
        targets=[2470, 2490, 2520],
        stoploss=2425
    )
    return await receive_signal(payload, background_tasks, db)
