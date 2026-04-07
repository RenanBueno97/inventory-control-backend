from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select

from app.config import get_settings
from app.database import AsyncSessionLocal
from app.models.enums import Role
from app.models.user import User
from app.routers import auth, financial, health, movements, products, promotions
from app.security import hash_password

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    async with AsyncSessionLocal() as session:
        n = await session.scalar(select(func.count()).select_from(User))
        if (n or 0) == 0 and settings.bootstrap_admin_email and settings.bootstrap_admin_password:
            u = User(
                email=settings.bootstrap_admin_email.lower().strip(),
                password_hash=hash_password(settings.bootstrap_admin_password),
                role=Role.admin,
            )
            session.add(u)
            await session.commit()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(products.router)
app.include_router(movements.router)
app.include_router(promotions.router)
app.include_router(financial.router)
