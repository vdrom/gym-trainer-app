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

// --- storage helpers ---

function load<T>(key: string, fallback: T): T {
  try { return JSON.parse(localStorage.getItem(key) || "") ?? fallback; }
  catch { return fallback; }
}
function save(key: string, val: unknown) {
  localStorage.setItem(key, JSON.stringify(val));
}
function nextId(items: { id: number }[]): number {
  return items.length ? Math.max(...items.map((x) => x.id)) + 1 : 1;
}

// --- api ---

export const api = {
  // clients
  getClients(): Promise<Client[]> {
    return Promise.resolve(load<Client[]>("clients", []));
  },
  addClient(name: string): Promise<Client> {
    const clients = load<Client[]>("clients", []);
    const client: Client = { id: nextId(clients), name };
    save("clients", [...clients, client]);
    return Promise.resolve(client);
  },
  deleteClient(id: number): Promise<void> {
    save("clients", load<Client[]>("clients", []).filter((c) => c.id !== id));
    // remove workouts for this client
    save("workouts", load<Workout[]>("workouts", []).filter((w) => w.client_id !== id));
    return Promise.resolve();
  },

  // exercises library
  getExercises(): Promise<Exercise[]> {
    return Promise.resolve(load<Exercise[]>("exercises", []));
  },
  addExercise(name: string): Promise<Exercise> {
    const exercises = load<Exercise[]>("exercises", []);
    const ex: Exercise = { id: nextId(exercises), name };
    save("exercises", [...exercises, ex]);
    return Promise.resolve(ex);
  },
  deleteExercise(id: number): Promise<void> {
    save("exercises", load<Exercise[]>("exercises", []).filter((e) => e.id !== id));
    return Promise.resolve();
  },

  // workouts
  getWorkouts(clientId: number): Promise<Workout[]> {
    const all = load<Workout[]>("workouts", []);
    return Promise.resolve(all.filter((w) => w.client_id === clientId).reverse());
  },
  createWorkout(clientId: number): Promise<Workout> {
    const workouts = load<Workout[]>("workouts", []);
    const workout: Workout = {
      id: nextId(workouts),
      client_id: clientId,
      date: new Date().toISOString().slice(0, 10),
      notes: null,
      exercises: [],
    };
    save("workouts", [...workouts, workout]);
    return Promise.resolve(workout);
  },
  deleteWorkout(id: number): Promise<void> {
    save("workouts", load<Workout[]>("workouts", []).filter((w) => w.id !== id));
    return Promise.resolve();
  },

  // workout exercises
  addToWorkout(workoutId: number, data: { exercise_id: number; weight?: number | null; sets: number }): Promise<WorkoutExercise> {
    const workouts = load<Workout[]>("workouts", []);
    const exercises = load<Exercise[]>("exercises", []);
    const ex = exercises.find((e) => e.id === data.exercise_id)!;
    const workout = workouts.find((w) => w.id === workoutId)!;
    const allWe = workouts.flatMap((w) => w.exercises);
    const we: WorkoutExercise = {
      id: nextId(allWe),
      exercise_id: data.exercise_id,
      exercise_name: ex.name,
      weight: data.weight ?? null,
      sets: data.sets,
    };
    workout.exercises = [...workout.exercises, we];
    save("workouts", workouts);
    return Promise.resolve(we);
  },
  updateWorkoutExercise(workoutId: number, weId: number, data: { weight?: number | null; sets?: number }): Promise<WorkoutExercise> {
    const workouts = load<Workout[]>("workouts", []);
    const workout = workouts.find((w) => w.id === workoutId)!;
    const we = workout.exercises.find((e) => e.id === weId)!;
    if (data.weight !== undefined) we.weight = data.weight;
    if (data.sets !== undefined) we.sets = data.sets;
    save("workouts", workouts);
    return Promise.resolve(we);
  },
  removeFromWorkout(workoutId: number, weId: number): Promise<void> {
    const workouts = load<Workout[]>("workouts", []);
    const workout = workouts.find((w) => w.id === workoutId)!;
    workout.exercises = workout.exercises.filter((e) => e.id !== weId);
    save("workouts", workouts);
    return Promise.resolve();
  },
};
