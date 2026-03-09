from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import asyncio

from app.database import engine, Base
from api.routes import router as api_router
from engine.monitor import start_websocket_monitor
from engine.reconciliation import start_reconciliation_task

app = FastAPI(title="OpenAlgo Execution System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        
    print("Database tables created.")
    
    # Start background engines
    asyncio.create_task(start_websocket_monitor())
    asyncio.create_task(start_reconciliation_task())

app.include_router(api_router)
