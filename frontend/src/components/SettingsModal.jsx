export default function SettingsModal({ open, onClose }) {
  if (!open) return null;

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50" onClick={onClose}>
      <div
        className="bg-gray-800 rounded-lg p-5 w-80 space-y-3"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex justify-between items-center">
          <h2 className="text-white font-semibold">Advanced Settings</h2>
          <button onClick={onClose} className="text-gray-400 hover:text-white">✕</button>
        </div>
        <p className="text-xs text-gray-400">
          Resolution, model size, and Ollama timeout are configured server-side in
          <code className="mx-1 bg-gray-900 px-1 rounded">backend/config.py</code>
          for this build. Live-tunable settings are in the main control panel.
        </p>
        <div className="text-xs text-gray-300 space-y-1">
          <div>Camera: 1280×720</div>
          <div>YOLO model: yolov8n (nano)</div>
          <div>Ollama model: llava:7b</div>
          <div>Log directory: backend/logs/</div>
        </div>
      </div>
    </div>
  );
}
