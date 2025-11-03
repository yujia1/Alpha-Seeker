from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from .routers import market, strategies
from .routers import indicators
from .routers import yahoo
from .config import get_settings, AppInfo

# Load environment variables from a .env file if present
load_dotenv()

app = FastAPI(
    title="AlphaSeeker API",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS (frontend dev server)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root() -> dict:
    settings = get_settings()
    return {"service": AppInfo().name, "mockMode": settings.app_mock_mode}


# Routers
app.include_router(market.public_router)
app.include_router(market.router)
app.include_router(strategies.router)
app.include_router(indicators.router)
app.include_router(yahoo.router)


