import { useState } from "react";
import { useApp } from "../context/AppContext";
import ObjectTypeSelector from "./ObjectTypeSelector";
import DetectionSettings from "./DetectionSettings";
import StatsPanel from "./StatsPanel";
import HealthStatus from "./HealthStatus";
import SettingsModal from "./SettingsModal";

export default function ControlPanel() {
  const { cameraActive, startCamera, stopCamera, resetStats, exportData, errorMessage } = useApp();
  const [settingsOpen, setSettingsOpen] = useState(false);

  return (
    <div className="h-full overflow-y-auto bg-gray-900 p-4 space-y-5 border-l border-gray-800">
      {errorMessage && (
        <div className="bg-red-900/50 border border-red-700 text-red-200 text-xs rounded px-3 py-2">
          {errorMessage}
        </div>
      )}

      <div className="grid grid-cols-2 gap-2">
        <button
          onClick={cameraActive ? stopCamera : startCamera}
          className={`col-span-2 rounded-lg py-2 font-medium text-sm ${
            cameraActive ? "bg-red-600 hover:bg-red-500" : "bg-green-600 hover:bg-green-500"
          } text-white`}
        >
          {cameraActive ? "Stop Camera" : "Start Camera"}
        </button>
        <button
          onClick={resetStats}
          className="rounded-lg py-2 text-sm bg-gray-700 hover:bg-gray-600 text-white"
        >
          Reset Counters
        </button>
        <button
          onClick={() => setSettingsOpen(true)}
          className="rounded-lg py-2 text-sm bg-gray-700 hover:bg-gray-600 text-white"
        >
          Settings
        </button>
        <button
          onClick={() => exportData("csv")}
          className="rounded-lg py-2 text-sm bg-blue-700 hover:bg-blue-600 text-white"
        >
          Export CSV
        </button>
        <button
          onClick={() => exportData("json")}
          className="rounded-lg py-2 text-sm bg-blue-700 hover:bg-blue-600 text-white"
        >
          Export JSON
        </button>
      </div>

      <HealthStatus />
      <ObjectTypeSelector />
      <DetectionSettings />
      <StatsPanel />

      <SettingsModal open={settingsOpen} onClose={() => setSettingsOpen(false)} />
    </div>
  );
}
