from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import Optional, List
from pydantic import BaseModel
from datetime import date

from database import init_db, get_db
from models import Client, Exercise, Workout, WorkoutExercise


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="Gym Trainer API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Schemas ---

class ClientCreate(BaseModel):
    name: str

class ExerciseCreate(BaseModel):
    name: str

class WorkoutCreate(BaseModel):
    date: Optional[date] = None
    notes: Optional[str] = None

class WorkoutExerciseCreate(BaseModel):
    exercise_id: int
    weight: Optional[float] = None
    sets: int = 1

class WorkoutExerciseUpdate(BaseModel):
    weight: Optional[float] = None
    sets: Optional[int] = None


# --- Helpers ---

def we_to_dict(we: WorkoutExercise) -> dict:
    return {
        "id": we.id,
        "exercise_id": we.exercise_id,
        "exercise_name": we.exercise.name,
        "weight": float(we.weight) if we.weight is not None else None,
        "sets": we.sets,
    }

def workout_to_dict(w: Workout) -> dict:
    return {
        "id": w.id,
        "client_id": w.client_id,
        "date": w.date.isoformat(),
        "notes": w.notes,
        "exercises": [we_to_dict(we) for we in w.exercises],
    }


# --- Clients ---

@app.get("/clients")
async def list_clients(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Client).order_by(Client.name))
    return [{"id": c.id, "name": c.name} for c in result.scalars()]

@app.post("/clients", status_code=201)
async def create_client(data: ClientCreate, db: AsyncSession = Depends(get_db)):
    client = Client(name=data.name.strip())
    db.add(client)
    await db.commit()
    await db.refresh(client)
    return {"id": client.id, "name": client.name}

@app.delete("/clients/{client_id}")
async def delete_client(client_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Client).where(Client.id == client_id))
    client = result.scalar_one_or_none()
    if not client:
        raise HTTPException(404)
    await db.delete(client)
    await db.commit()
    return {"ok": True}


# --- Exercises library ---

@app.get("/exercises")
async def list_exercises(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Exercise).order_by(Exercise.name))
    return [{"id": e.id, "name": e.name} for e in result.scalars()]

@app.post("/exercises", status_code=201)
async def create_exercise(data: ExerciseCreate, db: AsyncSession = Depends(get_db)):
    name = data.name.strip()
    existing = await db.execute(select(Exercise).where(Exercise.name == name))
    if existing.scalar_one_or_none():
        raise HTTPException(400, "Exercise already exists")
    ex = Exercise(name=name)
    db.add(ex)
    await db.commit()
    await db.refresh(ex)
    return {"id": ex.id, "name": ex.name}

@app.delete("/exercises/{exercise_id}")
async def delete_exercise(exercise_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Exercise).where(Exercise.id == exercise_id))
    ex = result.scalar_one_or_none()
    if not ex:
        raise HTTPException(404)
    await db.delete(ex)
    await db.commit()
    return {"ok": True}


# --- Workouts ---

@app.get("/clients/{client_id}/workouts")
async def list_workouts(client_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Workout)
        .options(selectinload(Workout.exercises).selectinload(WorkoutExercise.exercise))
        .where(Workout.client_id == client_id)
        .order_by(Workout.date.desc())
    )
    return [workout_to_dict(w) for w in result.scalars()]

@app.post("/clients/{client_id}/workouts", status_code=201)
async def create_workout(client_id: int, data: WorkoutCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Client).where(Client.id == client_id))
    if not result.scalar_one_or_none():
        raise HTTPException(404, "Client not found")
    w = Workout(client_id=client_id, date=data.date or date.today(), notes=data.notes)
    db.add(w)
    await db.commit()
    await db.refresh(w)
    result = await db.execute(
        select(Workout)
        .options(selectinload(Workout.exercises).selectinload(WorkoutExercise.exercise))
        .where(Workout.id == w.id)
    )
    return workout_to_dict(result.scalar_one())

@app.delete("/workouts/{workout_id}")
async def delete_workout(workout_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Workout).where(Workout.id == workout_id))
    w = result.scalar_one_or_none()
    if not w:
        raise HTTPException(404)
    await db.delete(w)
    await db.commit()
    return {"ok": True}


# --- Workout exercises ---

@app.post("/workouts/{workout_id}/exercises", status_code=201)
async def add_exercise_to_workout(workout_id: int, data: WorkoutExerciseCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Workout).where(Workout.id == workout_id))
    if not result.scalar_one_or_none():
        raise HTTPException(404, "Workout not found")
    we = WorkoutExercise(workout_id=workout_id, exercise_id=data.exercise_id, weight=data.weight, sets=data.sets)
    db.add(we)
    await db.commit()
    result = await db.execute(
        select(WorkoutExercise)
        .options(selectinload(WorkoutExercise.exercise))
        .where(WorkoutExercise.id == we.id)
    )
    return we_to_dict(result.scalar_one())

@app.patch("/workouts/{workout_id}/exercises/{we_id}")
async def update_workout_exercise(workout_id: int, we_id: int, data: WorkoutExerciseUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(WorkoutExercise)
        .options(selectinload(WorkoutExercise.exercise))
        .where(WorkoutExercise.id == we_id, WorkoutExercise.workout_id == workout_id)
    )
    we = result.scalar_one_or_none()
    if not we:
        raise HTTPException(404)
    if data.weight is not None:
        we.weight = data.weight
    if data.sets is not None:
        we.sets = data.sets
    await db.commit()
    await db.refresh(we)
    result = await db.execute(
        select(WorkoutExercise)
        .options(selectinload(WorkoutExercise.exercise))
        .where(WorkoutExercise.id == we_id)
    )
    return we_to_dict(result.scalar_one())

@app.delete("/workouts/{workout_id}/exercises/{we_id}")
async def remove_exercise_from_workout(workout_id: int, we_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(WorkoutExercise).where(WorkoutExercise.id == we_id, WorkoutExercise.workout_id == workout_id)
    )
    we = result.scalar_one_or_none()
    if not we:
        raise HTTPException(404)
    await db.delete(we)
    await db.commit()
    return {"ok": True}


@app.get("/health")
async def health():
    return {"ok": True}
