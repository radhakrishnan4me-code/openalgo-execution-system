import enum
from sqlalchemy import Column, Integer, String, Float, Enum, DateTime, func
from .database import Base

class TradeStatus(str, enum.Enum):
    ENTRY_PENDING = "ENTRY_PENDING"
    ACTIVE = "ACTIVE"
    EXITING = "EXITING"
    TARGET_HIT = "TARGET_HIT"
    STOPLOSS_HIT = "STOPLOSS_HIT"
    CLOSED = "CLOSED"
    CLOSED_MANUAL = "CLOSED_MANUAL"
    FAILED = "FAILED"

class Trade(Base):
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, index=True)
    exchange = Column(String)
    action = Column(String)  # BUY or SELL
    quantity = Column(Integer)
    remaining_quantity = Column(Integer)
    
    entry_price = Column(Float)
    target1 = Column(Float, nullable=True)
    target2 = Column(Float, nullable=True)
    target3 = Column(Float, nullable=True)
    stoploss = Column(Float)
    
    entry_order_type = Column(String)
    target_order_type = Column(String)
    stoploss_order_type = Column(String)
    
    status = Column(Enum(TradeStatus), default=TradeStatus.ENTRY_PENDING)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
