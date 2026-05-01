import { useEffect, useState } from "react";
import { api, Client } from "../api/client";
import { s } from "../styles";

interface Props {
  onSelect: (client: Client) => void;
}

export function ClientsPage({ onSelect }: Props) {
  const [clients, setClients] = useState<Client[]>([]);
  const [name, setName] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => { api.getClients().then(setClients); }, []);

  const add = async () => {
    if (!name.trim()) return;
    setLoading(true);
    const c = await api.addClient(name.trim());
    setClients((prev) => [...prev, c]);
    setName("");
    setLoading(false);
  };

  const remove = async (id: number, e: React.MouseEvent) => {
    e.stopPropagation();
    await api.deleteClient(id);
    setClients((prev) => prev.filter((c) => c.id !== id));
  };

  return (
    <div style={s.page}>
      <h1 style={s.title}>Клиенты</h1>

      <div style={s.row}>
        <input
          style={s.input}
          placeholder="Имя клиента"
          value={name}
          onChange={(e) => setName(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && add()}
        />
        <button onClick={add} disabled={loading || !name.trim()} style={s.btnPrimary}>
          Добавить
        </button>
      </div>

      <div style={s.list}>
        {clients.length === 0 && <div style={s.empty}>Нет клиентов</div>}
        {clients.map((c) => (
          <div key={c.id} style={s.card} onClick={() => onSelect(c)}>
            <span style={s.cardName}>{c.name}</span>
            <button onClick={(e) => remove(c.id, e)} style={s.btnIcon}>✕</button>
          </div>
        ))}
      </div>
    </div>
  );
}
