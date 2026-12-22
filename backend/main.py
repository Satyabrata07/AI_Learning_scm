
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


from database import engine, Base
import models
from services.ai import memory_models
from routers import purchase_orders, mappings, ingestion, analytics, shipments, inventory, cost_analysis, ai_assistant, google_drive
# Create database tables
Base.metadata.create_all(bind=engine)


# Initialize FastAPI
app = FastAPI(
    title="SupplyIQ API",
    description="Supply Chain Management API",
    version="1.0.0"
)


# Allow React frontend to communicate with FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5173",
    "https://tours-offers-updated-base.trycloudflare.com",
],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register API routes
app.include_router(purchase_orders.router)
app.include_router(mappings.router)
app.include_router(ingestion.router)
app.include_router(analytics.router)
app.include_router(shipments.router)
app.include_router(inventory.router)
app.include_router(cost_analysis.router)
app.include_router(ai_assistant.router)
app.include_router(google_drive.router)

@app.get("/")
def home():
    return {
        "message": "Hello, AI World!",
        "status": "Backend is working successfully"
    }


@app.get("/greet")
def greet(name: str):
    return {
        "message": f"Hello, {name}!",
        "status": "success"
    }
