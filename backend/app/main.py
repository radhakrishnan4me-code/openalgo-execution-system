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
    # Create tables with retry logic (wait for DB to be ready)
    for attempt in range(5):
        try:
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            print("Database tables created successfully.")
            break
        except Exception as e:
            print(f"Database connection failed, attempt {attempt + 1}/5: {e}")
            if attempt == 4:
                raise e
            await asyncio.sleep(3)
    
    # Start background engines
    asyncio.create_task(start_websocket_monitor())
    asyncio.create_task(start_reconciliation_task())

app.include_router(api_router)
