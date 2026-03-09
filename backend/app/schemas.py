from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from .models import TradeStatus

class SignalPayload(BaseModel):
    symbol: str
    exchange: str
    action: str
    quantity: int = Field(gt=0)
    entry_price: float
    targets: List[float]
    stoploss: float
    entry_order_type: str = "LIMIT"
    target_order_type: str = "LIMIT"
    stoploss_order_type: str = "SL-M"

class TradeResponse(BaseModel):
    id: int
    symbol: str
    exchange: str
    action: str
    quantity: int
    remaining_quantity: int
    entry_price: float
    target1: Optional[float]
    target2: Optional[float]
    target3: Optional[float]
    stoploss: float
    entry_order_type: str
    target_order_type: str
    stoploss_order_type: str
    status: TradeStatus
    created_at: datetime
    
    class Config:
        from_attributes = True
