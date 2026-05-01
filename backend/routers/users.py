from __future__ import annotations
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from database import get_db
from models import User, TrainerClient
from config import settings

router = APIRouter(prefix="/users", tags=["users"])


class TelegramAuthData(BaseModel):
    telegram_id: int
    name: str
    username: Optional[str] = None


class ClientAdd(BaseModel):
    client_telegram_id: int


@router.post("/auth")
async def auth_or_create(data: TelegramAuthData, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.telegram_id == data.telegram_id))
    user = result.scalar_one_or_none()

    is_trainer = data.telegram_id in settings.trainer_ids_list

    if not user:
        user = User(
            telegram_id=data.telegram_id,
            name=data.name,
            username=data.username,
            is_trainer=is_trainer,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
    else:
        user.name = data.name
        user.username = data.username
        user.is_trainer = is_trainer
        await db.commit()

    return {
        "id": user.id,
        "telegram_id": user.telegram_id,
        "name": user.name,
        "username": user.username,
        "is_trainer": user.is_trainer,
    }


@router.get("/clients")
async def get_clients(trainer_telegram_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.telegram_id == trainer_telegram_id))
    trainer = result.scalar_one_or_none()
    if not trainer or not trainer.is_trainer:
        raise HTTPException(status_code=403, detail="Not a trainer")

    result = await db.execute(
        select(User)
        .join(TrainerClient, TrainerClient.client_id == User.id)
        .where(TrainerClient.trainer_id == trainer.id)
    )
    clients = result.scalars().all()
    return [{"id": c.id, "telegram_id": c.telegram_id, "name": c.name, "username": c.username} for c in clients]


@router.post("/clients/add")
async def add_client(trainer_telegram_id: int, data: ClientAdd, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.telegram_id == trainer_telegram_id))
    trainer = result.scalar_one_or_none()
    if not trainer or not trainer.is_trainer:
        raise HTTPException(status_code=403, detail="Not a trainer")

    result = await db.execute(select(User).where(User.telegram_id == data.client_telegram_id))
    client = result.scalar_one_or_none()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found. They must open the app first.")

    existing = await db.execute(
        select(TrainerClient).where(
            TrainerClient.trainer_id == trainer.id,
            TrainerClient.client_id == client.id,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Already added")

    link = TrainerClient(trainer_id=trainer.id, client_id=client.id)
    db.add(link)
    await db.commit()
    return {"ok": True, "client": {"id": client.id, "name": client.name}}


@router.delete("/clients/{client_id}")
async def remove_client(client_id: int, trainer_telegram_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.telegram_id == trainer_telegram_id))
    trainer = result.scalar_one_or_none()
    if not trainer or not trainer.is_trainer:
        raise HTTPException(status_code=403, detail="Not a trainer")

    result = await db.execute(
        select(TrainerClient).where(
            TrainerClient.trainer_id == trainer.id,
            TrainerClient.client_id == client_id,
        )
    )
    link = result.scalar_one_or_none()
    if not link:
        raise HTTPException(status_code=404, detail="Not found")

    await db.delete(link)
    await db.commit()
    return {"ok": True}
