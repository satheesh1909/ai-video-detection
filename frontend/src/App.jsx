import { useEffect } from "react";
import { AppProvider, useApp } from "./context/AppContext";
import VideoCanvas from "./components/VideoCanvas";
import ControlPanel from "./components/ControlPanel";

function Dashboard() {
  const { fetchHealth, fetchStats, cameraActive } = useApp();

  useEffect(() => {
    fetchHealth();
    const interval = setInterval(fetchHealth, 5000);
    return () => clearInterval(interval);
  }, [fetchHealth]);

  // Fallback stats poll for while the camera is stopped (the SSE feed
  // carries stats too, but that only flows while cameraActive).
  useEffect(() => {
    if (cameraActive) return;
    fetchStats();
    const interval = setInterval(fetchStats, 3000);
    return () => clearInterval(interval);
  }, [cameraActive, fetchStats]);

  return (
    <div className="h-screen w-screen bg-gray-950 flex flex-col">
      <header className="px-4 py-3 border-b border-gray-800">
        <h1 className="text-white text-lg font-semibold">
          Real-Time Object Detection & Car Analysis
        </h1>
      </header>
      <div className="flex-1 flex flex-col md:flex-row overflow-auto md:overflow-hidden">
        <main className="md:flex-[7] p-4 h-[45vh] md:h-auto shrink-0">
          <VideoCanvas />
        </main>
        <aside className="md:flex-[3] md:min-w-[320px] md:max-w-[420px]">
          <ControlPanel />
        </aside>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <AppProvider>
      <Dashboard />
    </AppProvider>
  );
}
