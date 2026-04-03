from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import news, onboarding

app = FastAPI(
    title="Taza Khabar API",
    description="Impact-ranked Indian news aggregator backend",
    version="1.0.0"
)

# CORS — allows Flutter app to talk to this backend later
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten this in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(news.router)
app.include_router(onboarding.router)


@app.get("/")
async def root():
    return {
        "app": "Taza Khabar",
        "status": "running",
        "version": "1.0.0"
    }


@app.get("/health")
async def health():
    return {"status": "ok"}
    