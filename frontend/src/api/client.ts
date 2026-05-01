const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function req<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Ошибка запроса");
  }
  return res.json();
}

export interface Client { id: number; name: string; }
export interface Exercise { id: number; name: string; }
export interface WorkoutExercise {
  id: number;
  exercise_id: number;
  exercise_name: string;
  weight: number | null;
  sets: number;
}
export interface Workout {
  id: number;
  client_id: number;
  date: string;
  notes: string | null;
  exercises: WorkoutExercise[];
}

export const api = {
  // clients
  getClients: () => req<Client[]>("/clients"),
  addClient: (name: string) => req<Client>("/clients", { method: "POST", body: JSON.stringify({ name }) }),
  deleteClient: (id: number) => req(`/clients/${id}`, { method: "DELETE" }),

  // exercises library
  getExercises: () => req<Exercise[]>("/exercises"),
  addExercise: (name: string) => req<Exercise>("/exercises", { method: "POST", body: JSON.stringify({ name }) }),
  deleteExercise: (id: number) => req(`/exercises/${id}`, { method: "DELETE" }),

  // workouts
  getWorkouts: (clientId: number) => req<Workout[]>(`/clients/${clientId}/workouts`),
  createWorkout: (clientId: number) => req<Workout>(`/clients/${clientId}/workouts`, { method: "POST", body: JSON.stringify({}) }),
  deleteWorkout: (id: number) => req(`/workouts/${id}`, { method: "DELETE" }),

  // workout exercises
  addToWorkout: (workoutId: number, data: { exercise_id: number; weight?: number | null; sets: number }) =>
    req<WorkoutExercise>(`/workouts/${workoutId}/exercises`, { method: "POST", body: JSON.stringify(data) }),
  updateWorkoutExercise: (workoutId: number, weId: number, data: { weight?: number | null; sets?: number }) =>
    req<WorkoutExercise>(`/workouts/${workoutId}/exercises/${weId}`, { method: "PATCH", body: JSON.stringify(data) }),
  removeFromWorkout: (workoutId: number, weId: number) =>
    req(`/workouts/${workoutId}/exercises/${weId}`, { method: "DELETE" }),
};
