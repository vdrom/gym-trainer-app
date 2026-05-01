import { useState } from "react";
import { ClientsPage } from "./pages/Clients";
import { WorkoutsPage } from "./pages/Workouts";
import { WorkoutPage } from "./pages/Workout";
import { Client, Workout } from "./api/client";

type Screen =
  | { name: "clients" }
  | { name: "workouts"; client: Client }
  | { name: "workout"; client: Client; workout: Workout };

export default function App() {
  const [screen, setScreen] = useState<Screen>({ name: "clients" });

  if (screen.name === "clients") {
    return (
      <ClientsPage
        onSelect={(client) => setScreen({ name: "workouts", client })}
      />
    );
  }

  if (screen.name === "workouts") {
    return (
      <WorkoutsPage
        client={screen.client}
        onBack={() => setScreen({ name: "clients" })}
        onSelect={(workout) => setScreen({ name: "workout", client: screen.client, workout })}
      />
    );
  }

  return (
    <WorkoutPage
      client={screen.client}
      workout={screen.workout}
      onBack={() => setScreen({ name: "workouts", client: screen.client })}
      onWorkoutChange={(updated) => setScreen({ name: "workout", client: screen.client, workout: updated })}
    />
  );
}
