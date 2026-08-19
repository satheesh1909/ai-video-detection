import { useApp } from "../context/AppContext";

export default function SettingsModal({ open, onClose }) {
  const { cameras, currentCameraId, cameraSwitching, switchCamera } = useApp();

  if (!open) return null;

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50" onClick={onClose}>
      <div
        className="bg-gray-800 rounded-lg p-5 w-80 space-y-4"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex justify-between items-center">
          <h2 className="text-white font-semibold">Advanced Settings</h2>
          <button onClick={onClose} className="text-gray-400 hover:text-white">✕</button>
        </div>

        <div>
          <label className="block text-xs font-semibold text-gray-300 mb-1.5">Camera</label>
          {cameras.length === 0 ? (
            <p className="text-xs text-gray-500 italic">Loading cameras...</p>
          ) : (
            <select
              value={currentCameraId ?? ""}
              disabled={cameraSwitching}
              onChange={(e) => switchCamera(parseInt(e.target.value, 10))}
              className="w-full bg-gray-900 text-gray-200 text-sm rounded px-2 py-1.5 border border-gray-700 focus:outline-none focus:border-blue-500 disabled:opacity-50"
            >
              {cameras.map((cam) => (
                <option key={cam.id} value={cam.id}>{cam.name}</option>
              ))}
            </select>
          )}
          {cameraSwitching && (
            <p className="text-xs text-blue-400 mt-1">Switching camera...</p>
          )}
        </div>

        <p className="text-xs text-gray-400">
          Resolution, model size, and Ollama timeout are configured server-side in
          <code className="mx-1 bg-gray-900 px-1 rounded">backend/config.py</code>
          for this build. Live-tunable settings are in the main control panel.
        </p>
        <div className="text-xs text-gray-300 space-y-1">
          <div>Camera resolution: 1280×720</div>
          <div>YOLO model: yolov8s (small)</div>
          <div>Ollama model: llava:7b</div>
          <div>Log directory: backend/logs/</div>
        </div>
      </div>
    </div>
  );
}
