import { useApp } from "../context/AppContext";

const OK_VALUES = new Set(["ok", "ready", "loaded", "connected"]);

function Dot({ value }) {
  const ok = OK_VALUES.has(value);
  return (
    <span
      className={`inline-block w-2 h-2 rounded-full mr-1.5 ${ok ? "bg-green-500" : "bg-yellow-500"}`}
    />
  );
}

export default function HealthStatus() {
  const { healthStatus } = useApp();
  const rows = [
    ["Backend", healthStatus.backend],
    ["Camera", healthStatus.camera],
    ["YOLO", healthStatus.yolo],
    ["Ollama", healthStatus.ollama],
  ];

  return (
    <div className="space-y-1">
      <h3 className="text-sm font-semibold text-gray-300">Health Status</h3>
      <div className="grid grid-cols-2 gap-1 text-xs text-gray-300">
        {rows.map(([label, value]) => (
          <div key={label} className="flex items-center">
            <Dot value={value} />
            {label}: {value ?? "unknown"}
          </div>
        ))}
      </div>
    </div>
  );
}
