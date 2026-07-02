from fastapi import APIRouter
from app.api.api_v1 import live_db

# Use base path /api to match frontend expectations
api_router = APIRouter(prefix="/api")


@api_router.get("/")
async def read_root():
    return {"message": "Welcome to Sportify API"}


# include live endpoints under /api
api_router.include_router(live_db.live_router)
