from __future__ import annotations
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from database import get_db
from models import User, Exercise

router = APIRouter(prefix="/exercises", tags=["exercises"])


class ExerciseCreate(BaseModel):
    name: str
    tips: Optional[str] = None
    video_file_id: Optional[str] = None
    rest_seconds: int = 90


class ExerciseUpdate(BaseModel):
    name: Optional[str] = None
    tips: Optional[str] = None
    video_file_id: Optional[str] = None
    rest_seconds: Optional[int] = None


def exercise_to_dict(e: Exercise) -> dict:
    return {
        "id": e.id,
        "name": e.name,
        "tips": e.tips,
        "video_file_id": e.video_file_id,
        "rest_seconds": e.rest_seconds,
        "trainer_id": e.trainer_id,
    }


@router.get("")
async def list_exercises(trainer_telegram_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.telegram_id == trainer_telegram_id))
    trainer = result.scalar_one_or_none()
    if not trainer or not trainer.is_trainer:
        raise HTTPException(status_code=403, detail="Not a trainer")

    result = await db.execute(select(Exercise).where(Exercise.trainer_id == trainer.id))
    exercises = result.scalars().all()
    return [exercise_to_dict(e) for e in exercises]


@router.post("")
async def create_exercise(trainer_telegram_id: int, data: ExerciseCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.telegram_id == trainer_telegram_id))
    trainer = result.scalar_one_or_none()
    if not trainer or not trainer.is_trainer:
        raise HTTPException(status_code=403, detail="Not a trainer")

    exercise = Exercise(
        trainer_id=trainer.id,
        name=data.name,
        tips=data.tips,
        video_file_id=data.video_file_id,
        rest_seconds=data.rest_seconds,
    )
    db.add(exercise)
    await db.commit()
    await db.refresh(exercise)
    return exercise_to_dict(exercise)


@router.patch("/{exercise_id}")
async def update_exercise(
    exercise_id: int, trainer_telegram_id: int, data: ExerciseUpdate, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(User).where(User.telegram_id == trainer_telegram_id))
    trainer = result.scalar_one_or_none()
    if not trainer or not trainer.is_trainer:
        raise HTTPException(status_code=403, detail="Not a trainer")

    result = await db.execute(
        select(Exercise).where(Exercise.id == exercise_id, Exercise.trainer_id == trainer.id)
    )
    exercise = result.scalar_one_or_none()
    if not exercise:
        raise HTTPException(status_code=404, detail="Exercise not found")

    if data.name is not None:
        exercise.name = data.name
    if data.tips is not None:
        exercise.tips = data.tips
    if data.video_file_id is not None:
        exercise.video_file_id = data.video_file_id
    if data.rest_seconds is not None:
        exercise.rest_seconds = data.rest_seconds

    await db.commit()
    await db.refresh(exercise)
    return exercise_to_dict(exercise)


@router.delete("/{exercise_id}")
async def delete_exercise(exercise_id: int, trainer_telegram_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.telegram_id == trainer_telegram_id))
    trainer = result.scalar_one_or_none()
    if not trainer or not trainer.is_trainer:
        raise HTTPException(status_code=403, detail="Not a trainer")

    result = await db.execute(
        select(Exercise).where(Exercise.id == exercise_id, Exercise.trainer_id == trainer.id)
    )
    exercise = result.scalar_one_or_none()
    if not exercise:
        raise HTTPException(status_code=404, detail="Exercise not found")

    await db.delete(exercise)
    await db.commit()
    return {"ok": True}
