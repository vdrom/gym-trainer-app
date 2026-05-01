import { useEffect, useState } from "react";
import { api, Client, Workout } from "../api/client";
import { s } from "../styles";

interface Props {
  client: Client;
  onBack: () => void;
  onSelect: (workout: Workout) => void;
}

export function WorkoutsPage({ client, onBack, onSelect }: Props) {
  const [workouts, setWorkouts] = useState<Workout[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => { api.getWorkouts(client.id).then(setWorkouts); }, []);

  const add = async () => {
    setLoading(true);
    const w = await api.createWorkout(client.id);
    setWorkouts((prev) => [w, ...prev]);
    onSelect(w);
    setLoading(false);
  };

  const remove = async (id: number, e: React.MouseEvent) => {
    e.stopPropagation();
    await api.deleteWorkout(id);
    setWorkouts((prev) => prev.filter((w) => w.id !== id));
  };

  const fmt = (d: string) =>
    new Date(d).toLocaleDateString("ru-RU", { day: "numeric", month: "long", year: "numeric" });

  return (
    <div style={s.page}>
      <div style={s.header}>
        <button onClick={onBack} style={s.back}>←</button>
        <h1 style={s.title}>{client.name}</h1>
      </div>

      <button onClick={add} disabled={loading} style={{ ...s.btnPrimary, ...s.fullWidth }}>
        + Новая тренировка
      </button>

      <div style={s.list}>
        {workouts.length === 0 && <div style={s.empty}>Нет тренировок</div>}
        {workouts.map((w) => (
          <div key={w.id} style={s.card} onClick={() => onSelect(w)}>
            <div>
              <div style={s.cardName}>{fmt(w.date)}</div>
              <div style={s.cardSub}>{w.exercises.length} упражнений</div>
            </div>
            <button onClick={(e) => remove(w.id, e)} style={s.btnIcon}>✕</button>
          </div>
        ))}
      </div>
    </div>
  );
}
