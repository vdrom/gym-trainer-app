import { useEffect, useState } from "react";
import { api, Client, Exercise, Workout, WorkoutExercise } from "../api/client";
import { s } from "../styles";

interface Props {
  client: Client;
  workout: Workout;
  onBack: () => void;
  onWorkoutChange: (w: Workout) => void;
}

export function WorkoutPage({ client, workout, onBack, onWorkoutChange }: Props) {
  const [exercises, setExercises] = useState<Exercise[]>([]);
  const [current, setCurrent] = useState<Workout>(workout);

  // add exercise form
  const [showAdd, setShowAdd] = useState(false);
  const [selectedEx, setSelectedEx] = useState<number | "">("");
  const [newExName, setNewExName] = useState("");
  const [weight, setWeight] = useState("");
  const [sets, setSets] = useState("3");

  useEffect(() => { api.getExercises().then(setExercises); }, []);

  const update = (we: WorkoutExercise[]) => {
    const updated = { ...current, exercises: we };
    setCurrent(updated);
    onWorkoutChange(updated);
  };

  const addExercise = async () => {
    let exId = selectedEx as number;

    // создать новое упражнение если нужно
    if (!exId && newExName.trim()) {
      const created = await api.addExercise(newExName.trim());
      setExercises((prev) => [...prev, created].sort((a, b) => a.name.localeCompare(b.name)));
      exId = created.id;
    }
    if (!exId) return;

    const we = await api.addToWorkout(current.id, {
      exercise_id: exId,
      weight: weight ? parseFloat(weight) : null,
      sets: parseInt(sets) || 1,
    });
    update([...current.exercises, we]);
    setShowAdd(false);
    setSelectedEx("");
    setNewExName("");
    setWeight("");
    setSets("3");
  };

  const removeExercise = async (weId: number) => {
    await api.removeFromWorkout(current.id, weId);
    update(current.exercises.filter((we) => we.id !== weId));
  };

  const updateField = async (we: WorkoutExercise, field: "weight" | "sets", val: string) => {
    const num = parseFloat(val);
    if (isNaN(num)) return;
    const patch = field === "weight" ? { weight: num } : { sets: Math.round(num) };
    const updated = await api.updateWorkoutExercise(current.id, we.id, patch);
    update(current.exercises.map((x) => (x.id === we.id ? updated : x)));
  };

  const fmt = (d: string) =>
    new Date(d).toLocaleDateString("ru-RU", { day: "numeric", month: "long" });

  return (
    <div style={s.page}>
      <div style={s.header}>
        <button onClick={onBack} style={s.back}>←</button>
        <div>
          <h1 style={s.title}>{client.name}</h1>
          <div style={s.subtitle}>{fmt(current.date)}</div>
        </div>
      </div>

      {/* Список упражнений */}
      <div style={s.list}>
        {current.exercises.length === 0 && <div style={s.empty}>Нет упражнений</div>}
        {current.exercises.map((we) => (
          <div key={we.id} style={exCard}>
            <div style={exName}>{we.exercise_name}</div>
            <div style={exFields}>
              <label style={s.label}>Вес (кг)</label>
              <input
                style={numInput}
                type="number"
                inputMode="decimal"
                defaultValue={we.weight ?? ""}
                placeholder="—"
                onBlur={(e) => updateField(we, "weight", e.target.value)}
              />
              <label style={s.label}>Подходов</label>
              <input
                style={numInput}
                type="number"
                inputMode="numeric"
                defaultValue={we.sets}
                onBlur={(e) => updateField(we, "sets", e.target.value)}
              />
              <button onClick={() => removeExercise(we.id)} style={s.btnIcon}>✕</button>
            </div>
          </div>
        ))}
      </div>

      {/* Форма добавления */}
      {showAdd ? (
        <div style={addBox}>
          <div style={s.label}>Выбрать из библиотеки</div>
          <select
            style={s.input}
            value={selectedEx}
            onChange={(e) => { setSelectedEx(Number(e.target.value) || ""); setNewExName(""); }}
          >
            <option value="">— выбрать —</option>
            {exercises.map((ex) => (
              <option key={ex.id} value={ex.id}>{ex.name}</option>
            ))}
          </select>

          {!selectedEx && (
            <>
              <div style={{ ...s.label, marginTop: 10 }}>или новое упражнение</div>
              <input
                style={s.input}
                placeholder="Название"
                value={newExName}
                onChange={(e) => setNewExName(e.target.value)}
              />
            </>
          )}

          <div style={{ display: "flex", gap: 10, marginTop: 12 }}>
            <div style={{ flex: 1 }}>
              <div style={s.label}>Вес (кг)</div>
              <input
                style={{ ...s.input, textAlign: "center", fontSize: 20, fontWeight: 700 }}
                type="number"
                inputMode="decimal"
                value={weight}
                onChange={(e) => setWeight(e.target.value)}
                placeholder="0"
              />
            </div>
            <div style={{ flex: 1 }}>
              <div style={s.label}>Подходов</div>
              <input
                style={{ ...s.input, textAlign: "center", fontSize: 20, fontWeight: 700 }}
                type="number"
                inputMode="numeric"
                value={sets}
                onChange={(e) => setSets(e.target.value)}
              />
            </div>
          </div>

          <div style={{ display: "flex", gap: 8, marginTop: 14 }}>
            <button onClick={() => setShowAdd(false)} style={{ ...s.btnSecondary, flex: 1 }}>Отмена</button>
            <button
              onClick={addExercise}
              disabled={!selectedEx && !newExName.trim()}
              style={{ ...s.btnPrimary, flex: 2 }}
            >
              Добавить
            </button>
          </div>
        </div>
      ) : (
        <button onClick={() => setShowAdd(true)} style={{ ...s.btnPrimary, ...s.fullWidth }}>
          + Добавить упражнение
        </button>
      )}
    </div>
  );
}

const exCard: React.CSSProperties = {
  background: "var(--tg-theme-secondary-bg-color, #f5f5f5)",
  borderRadius: 12,
  padding: "12px 14px",
  marginBottom: 10,
};
const exName: React.CSSProperties = { fontSize: 16, fontWeight: 700, marginBottom: 10 };
const exFields: React.CSSProperties = { display: "flex", alignItems: "flex-end", gap: 10 };
const numInput: React.CSSProperties = {
  width: 70, padding: "8px 6px", borderRadius: 8, border: "1.5px solid #ddd",
  fontSize: 18, fontWeight: 700, textAlign: "center",
  background: "var(--tg-theme-bg-color, #fff)", color: "inherit",
};
const addBox: React.CSSProperties = {
  margin: "0 0 16px",
  background: "var(--tg-theme-secondary-bg-color, #f5f5f5)",
  borderRadius: 14,
  padding: 16,
};
