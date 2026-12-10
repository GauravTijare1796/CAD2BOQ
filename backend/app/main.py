import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import init_db
from app.routers import health, drawings, elements, boq, demo, auth, costing, validation

app = FastAPI(title=settings.APP_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(health.router, prefix="/api")
app.include_router(drawings.router, prefix="/api")
app.include_router(elements.router, prefix="/api")
app.include_router(boq.router, prefix="/api")
app.include_router(demo.router, prefix="/api")
app.include_router(costing.router, prefix="/api")
app.include_router(validation.router, prefix="/api")

@app.on_event("startup")
def startup_event():
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    os.makedirs(settings.SAMPLE_DXF_DIR, exist_ok=True)
    init_db()
