from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers.format_router import router as format_router

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # during dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(format_router)
