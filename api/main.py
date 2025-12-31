from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from api.routes import router
import logging
import os
from pydantic import BaseModel
from services.chatbot import get_chatbot




logger = logging.getLogger("fastapi")

app = FastAPI(
    title="Jumia Scraper API",
    description="API for Jumia phones scraping and analysis",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router)

# Serve Templates (Frontend)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")

@app.get("/")
def read_root():
    return FileResponse(os.path.join(TEMPLATES_DIR, "index.html"))

@app.get("/health")
def health():
    return {"status": "ok"}
