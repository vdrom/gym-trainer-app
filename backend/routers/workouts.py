from __future__ import annotations
from datetime import date
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from sqlalchemy.orm import selectinload
from pydantic import BaseModel
from database import get_db
from models import User, Workout, WorkoutSet, Exercise, PersonalRecord, TrainerClient

router = APIRouter(prefix="/workouts", tags=["workouts"])


class SetIn(BaseModel):
    exercise_id: int
    set_number: int
    weight: Optional[float] = None
    reps: Optional[int] = None


class WorkoutCreate(BaseModel):
    client_id: int
    date: Optional[date] = None
    notes: Optional[str] = None
    sets: List[SetIn] = []


class SetAdd(BaseModel):
    exercise_id: int
    set_number: int
    weight: Optional[float] = None
    reps: Optional[int] = None


def set_to_dict(s: WorkoutSet) -> dict:
    return {
        "id": s.id,
        "exercise_id": s.exercise_id,
        "set_number": s.set_number,
        "weight": float(s.weight) if s.weight else None,
        "reps": s.reps,
    }


def workout_to_dict(w: Workout, include_sets: bool = True) -> dict:
    d = {
        "id": w.id,
        "client_id": w.client_id,
        "trainer_id": w.trainer_id,
        "date": w.date.isoformat(),
        "notes": w.notes,
        "created_at": w.created_at.isoformat(),
    }
    if include_sets:
        d["sets"] = [set_to_dict(s) for s in w.sets]
    return d


async def _get_trainer(telegram_id: int, db: AsyncSession) -> User:
    result = await db.execute(select(User).where(User.telegram_id == telegram_id))
    trainer = result.scalar_one_or_none()
    if not trainer or not trainer.is_trainer:
        raise HTTPException(status_code=403, detail="Not a trainer")
    return trainer


async def _update_record(client_id: int, exercise_id: int, weight: float, reps: int, db: AsyncSession):
    result = await db.execute(
        select(PersonalRecord).where(
            PersonalRecord.client_id == client_id,
            PersonalRecord.exercise_id == exercise_id,
        )
    )
    record = result.scalar_one_or_none()
    if not record or weight > float(record.weight):
        if record:
            record.weight = weight
            record.reps = reps
            record.achieved_at = date.today()
        else:
            db.add(PersonalRecord(client_id=client_id, exercise_id=exercise_id, weight=weight, reps=reps))


@router.post("")
async def create_workout(trainer_telegram_id: int, data: WorkoutCreate, db: AsyncSession = Depends(get_db)):
    trainer = await _get_trainer(trainer_telegram_id, db)

    result = await db.execute(
        select(TrainerClient).where(
            TrainerClient.trainer_id == trainer.id,
            TrainerClient.client_id == data.client_id,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Client not in your list")

    workout = Workout(
        trainer_id=trainer.id,
        client_id=data.client_id,
        date=data.date or date.today(),
        notes=data.notes,
    )
    db.add(workout)
    await db.flush()

    for s in data.sets:
        ws = WorkoutSet(
            workout_id=workout.id,
            exercise_id=s.exercise_id,
            set_number=s.set_number,
            weight=s.weight,
            reps=s.reps,
        )
        db.add(ws)
        if s.weight and s.reps:
            await _update_record(data.client_id, s.exercise_id, s.weight, s.reps, db)

    await db.commit()
    await db.refresh(workout)

    result = await db.execute(
        select(Workout).options(selectinload(Workout.sets)).where(Workout.id == workout.id)
    )
    workout = result.scalar_one()
    return workout_to_dict(workout)


@router.post("/{workout_id}/sets")
async def add_set(workout_id: int, trainer_telegram_id: int, data: SetAdd, db: AsyncSession = Depends(get_db)):
    trainer = await _get_trainer(trainer_telegram_id, db)

    result = await db.execute(
        select(Workout).options(selectinload(Workout.sets)).where(
            Workout.id == workout_id, Workout.trainer_id == trainer.id
        )
    )
    workout = result.scalar_one_or_none()
    if not workout:
        raise HTTPException(status_code=404, detail="Workout not found")

    ws = WorkoutSet(
        workout_id=workout.id,
        exercise_id=data.exercise_id,
        set_number=data.set_number,
        weight=data.weight,
        reps=data.reps,
    )
    db.add(ws)

    if data.weight and data.reps:
        await _update_record(workout.client_id, data.exercise_id, data.weight, data.reps, db)

    await db.commit()
    await db.refresh(ws)
    return set_to_dict(ws)


@router.delete("/{workout_id}/sets/{set_id}")
async def delete_set(workout_id: int, set_id: int, trainer_telegram_id: int, db: AsyncSession = Depends(get_db)):
    trainer = await _get_trainer(trainer_telegram_id, db)

    result = await db.execute(select(Workout).where(Workout.id == workout_id, Workout.trainer_id == trainer.id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Workout not found")

    result = await db.execute(select(WorkoutSet).where(WorkoutSet.id == set_id, WorkoutSet.workout_id == workout_id))
    ws = result.scalar_one_or_none()
    if not ws:
        raise HTTPException(status_code=404, detail="Set not found")

    await db.delete(ws)
    await db.commit()
    return {"ok": True}


@router.get("/client/{client_id}")
async def get_client_workouts(client_id: int, telegram_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # trainer can see any client, client can only see themselves
    if not user.is_trainer and user.id != client_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    result = await db.execute(
        select(Workout)
        .options(selectinload(Workout.sets))
        .where(Workout.client_id == client_id)
        .order_by(desc(Workout.date))
    )
    workouts = result.scalars().all()
    return [workout_to_dict(w) for w in workouts]


@router.get("/client/{client_id}/records")
async def get_client_records(client_id: int, telegram_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if not user.is_trainer and user.id != client_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    result = await db.execute(
        select(PersonalRecord, Exercise)
        .join(Exercise, Exercise.id == PersonalRecord.exercise_id)
        .where(PersonalRecord.client_id == client_id)
    )
    rows = result.all()
    return [
        {
            "exercise_id": r.PersonalRecord.exercise_id,
            "exercise_name": r.Exercise.name,
            "weight": float(r.PersonalRecord.weight),
            "reps": r.PersonalRecord.reps,
            "achieved_at": r.PersonalRecord.achieved_at.isoformat(),
        }
        for r in rows
    ]
