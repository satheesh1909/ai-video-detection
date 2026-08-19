import { useApp } from "../context/AppContext";

export default function DetectionSettings() {
  const {
    confidenceThreshold, setConfidenceThreshold,
    fps, setFps,
    analyzeCars, toggleCarAnalysis,
    mirrorVideo, setMirrorVideo,
  } = useApp();

  return (
    <div className="space-y-3">
      <h3 className="text-sm font-semibold text-gray-300">Detection Settings</h3>

      <div>
        <div className="flex justify-between text-xs text-gray-400 mb-1">
          <span>Confidence Threshold</span>
          <span>{confidenceThreshold.toFixed(2)}</span>
        </div>
        <input
          type="range" min="0.3" max="0.95" step="0.05"
          value={confidenceThreshold}
          onChange={(e) => setConfidenceThreshold(parseFloat(e.target.value))}
          className="w-full accent-blue-500"
        />
      </div>

      <div>
        <div className="flex justify-between text-xs text-gray-400 mb-1">
          <span>FPS</span>
          <span>{fps}</span>
        </div>
        <input
          type="range" min="5" max="30" step="1"
          value={fps}
          onChange={(e) => setFps(parseInt(e.target.value, 10))}
          className="w-full accent-blue-500"
        />
      </div>

      <label className="flex items-center justify-between text-sm text-gray-200 cursor-pointer">
        <span>Analyze Car Models/Colors</span>
        <input
          type="checkbox" checked={analyzeCars} onChange={toggleCarAnalysis}
          className="accent-blue-500"
        />
      </label>

      <label className="flex items-center justify-between text-sm text-gray-200 cursor-pointer">
        <span>Mirror Video</span>
        <input
          type="checkbox" checked={mirrorVideo} onChange={(e) => setMirrorVideo(e.target.checked)}
          className="accent-blue-500"
        />
      </label>
    </div>
  );
}
