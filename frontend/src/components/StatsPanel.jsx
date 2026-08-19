import { PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";
import { useApp } from "../context/AppContext";

const COLORS = ["#3b82f6", "#22c55e", "#f59e0b", "#ef4444", "#a855f7", "#06b6d4", "#ec4899", "#84cc16", "#f97316"];

export default function StatsPanel() {
  const { currentStats } = useApp();

  const byClass = currentStats?.by_class || {};
  const carModels = currentStats?.car_models || {};
  const carColors = currentStats?.car_colors || {};
  const totalObjects = Object.values(byClass).reduce((a, b) => a + b, 0);

  const pieData = Object.entries(byClass).map(([name, value]) => ({ name, value }));
  const modelData = Object.entries(carModels).map(([name, value]) => ({ name, value }));

  return (
    <div className="space-y-4">
      <div>
        <h3 className="text-sm font-semibold text-gray-300 mb-2">Statistics</h3>
        <div className="grid grid-cols-2 gap-2">
          <StatCard label="Unique Objects Seen" value={totalObjects} />
          <StatCard label="Frames" value={currentStats?.frame_count ?? 0} />
          <StatCard label="Active FPS" value={currentStats?.active_fps?.toFixed(1) ?? "0.0"} />
          <StatCard label="Avg Inference" value={`${currentStats?.avg_inference_ms?.toFixed(0) ?? 0}ms`} />
        </div>
        <p className="text-xs text-gray-500 mt-1">
          Each object is counted once while continuously in view (tracked by motion, not
          identity) — leaving and re-entering frame counts as a new object.
        </p>
      </div>

      {Object.keys(byClass).length > 0 && (
        <div className="grid grid-cols-2 gap-1.5">
          {Object.entries(byClass).map(([cls, count]) => (
            <div key={cls} className="bg-gray-800 rounded px-2 py-1 flex justify-between text-xs">
              <span className="capitalize text-gray-300">{cls}</span>
              <span className="text-white font-medium">{count}</span>
            </div>
          ))}
        </div>
      )}

      {pieData.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-gray-400 mb-1">Unique Objects by Class</h4>
          <ResponsiveContainer width="100%" height={160}>
            <PieChart>
              <Pie data={pieData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={60}>
                {pieData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
              </Pie>
              <Tooltip contentStyle={{ background: "#1f2937", border: "none", fontSize: 12 }} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      )}

      {modelData.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-gray-400 mb-1">Top Car Models</h4>
          <ResponsiveContainer width="100%" height={140}>
            <BarChart data={modelData} layout="vertical" margin={{ left: 10 }}>
              <XAxis type="number" hide />
              <YAxis type="category" dataKey="name" width={90} tick={{ fill: "#d1d5db", fontSize: 11 }} />
              <Tooltip contentStyle={{ background: "#1f2937", border: "none", fontSize: 12 }} />
              <Bar dataKey="value" fill="#3b82f6" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {Object.keys(carColors).length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-gray-400 mb-1">Top Car Colors</h4>
          <div className="flex flex-wrap gap-2">
            {Object.entries(carColors).map(([color, count]) => (
              <div key={color} className="flex items-center gap-1.5 bg-gray-800 rounded-full px-2 py-1 text-xs">
                <span
                  className="w-3 h-3 rounded-full border border-gray-600"
                  style={{ backgroundColor: color }}
                />
                <span className="text-gray-300 capitalize">{color}</span>
                <span className="text-white font-medium">{count}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function StatCard({ label, value }) {
  return (
    <div className="bg-gray-800 rounded-lg px-3 py-2">
      <div className="text-lg font-bold text-white">{value}</div>
      <div className="text-xs text-gray-400">{label}</div>
    </div>
  );
}
