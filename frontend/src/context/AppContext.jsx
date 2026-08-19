import { createContext, useContext, useState, useCallback, useRef, useEffect } from "react";

const API_BASE = "http://localhost:5000";

const AppContext = createContext(null);

export function AppProvider({ children }) {
  // The set of recognizable classes isn't predefined in the frontend — it's
  // fetched from the YOLO model itself via /api/classes (~80 COCO classes),
  // so the app records whatever it sees rather than a curated shortlist.
  const [availableClasses, setAvailableClasses] = useState([]);
  const [classesLoaded, setClassesLoaded] = useState(false);
  const [selectedClasses, setSelectedClasses] = useState([]);
  const [cameras, setCameras] = useState([]);
  const [currentCameraId, setCurrentCameraId] = useState(null);
  const [cameraSwitching, setCameraSwitching] = useState(false);
  const [confidenceThreshold, setConfidenceThreshold] = useState(0.5);
  const [fps, setFps] = useState(15);
  const [analyzeCars, setAnalyzeCars] = useState(true);
  const [mirrorVideo, setMirrorVideo] = useState(false);
  const [cameraActive, setCameraActive] = useState(false);

  const [currentFrame, setCurrentFrame] = useState(null);
  const [currentDetections, setCurrentDetections] = useState([]);
  const [currentStats, setCurrentStats] = useState(null);
  const [healthStatus, setHealthStatus] = useState({
    backend: "unknown", camera: "unknown", yolo: "unknown", ollama: "unknown",
  });
  const [errorMessage, setErrorMessage] = useState(null);
  const [feedConnected, setFeedConnected] = useState(false);

  const abortRef = useRef(null);
  const cameraActiveRef = useRef(false);

  const pushConfig = useCallback(async (overrides = {}) => {
    const body = {
      confidence_threshold: overrides.confidence_threshold ?? confidenceThreshold,
      fps: overrides.fps ?? fps,
      analyze_cars: overrides.analyze_cars ?? analyzeCars,
    };
    // Only send "classes" once we know the real list (from /api/classes) or
    // the caller explicitly provided one — otherwise we'd overwrite the
    // backend's full-class default with an empty array before it loads.
    if (overrides.classes !== undefined) {
      body.classes = overrides.classes;
    } else if (classesLoaded) {
      body.classes = selectedClasses;
    }
    try {
      await fetch(`${API_BASE}/api/config`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
    } catch {
      setErrorMessage("Failed to reach backend to update config.");
    }
  }, [selectedClasses, confidenceThreshold, fps, analyzeCars, classesLoaded]);

  const fetchClasses = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/api/classes`);
      const data = await res.json();
      if (data.classes && data.classes.length) {
        setAvailableClasses(data.classes);
        setSelectedClasses((prev) => (prev.length ? prev : data.classes));
        setClassesLoaded(true);
      }
    } catch {
      // health polling will surface the connectivity error
    }
  }, []);

  const toggleClass = useCallback((className) => {
    setSelectedClasses((prev) => {
      const next = prev.includes(className)
        ? prev.filter((c) => c !== className)
        : [...prev, className];
      pushConfig({ classes: next });
      return next;
    });
  }, [pushConfig]);

  const selectAllClasses = useCallback(() => {
    setSelectedClasses([...availableClasses]);
    pushConfig({ classes: [...availableClasses] });
  }, [pushConfig, availableClasses]);

  const deselectAllClasses = useCallback(() => {
    setSelectedClasses([]);
    pushConfig({ classes: [] });
  }, [pushConfig]);

  const updateConfidenceThreshold = useCallback((value) => {
    setConfidenceThreshold(value);
    pushConfig({ confidence_threshold: value });
  }, [pushConfig]);

  const updateFps = useCallback((value) => {
    setFps(value);
    pushConfig({ fps: value });
  }, [pushConfig]);

  const toggleCarAnalysis = useCallback(() => {
    setAnalyzeCars((prev) => {
      const next = !prev;
      pushConfig({ analyze_cars: next });
      return next;
    });
  }, [pushConfig]);

  const fetchHealth = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/api/health`);
      const data = await res.json();
      setHealthStatus(data);
      setErrorMessage(null);
    } catch {
      setHealthStatus({ backend: "disconnected", camera: "unknown", yolo: "unknown", ollama: "unknown" });
      setErrorMessage("Cannot reach backend at " + API_BASE);
    }
  }, []);

  const fetchStats = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/api/stats`);
      setCurrentStats(await res.json());
    } catch {
      // health polling will surface the connectivity error
    }
  }, []);

  useEffect(() => {
    fetchClasses();
  }, [fetchClasses]);

  const fetchCameras = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/api/cameras`);
      const data = await res.json();
      setCameras(data.cameras || []);
      setCurrentCameraId(data.current);
      if (data.error) setErrorMessage(`Camera error: ${data.error}`);
    } catch {
      // health polling will surface the connectivity error
    }
  }, []);

  useEffect(() => {
    fetchCameras();
  }, [fetchCameras]);

  const switchCamera = useCallback(async (cameraId) => {
    setCameraSwitching(true);
    try {
      await fetch(`${API_BASE}/api/camera`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ camera_id: cameraId }),
      });
      // The switch happens on the backend's next capture loop tick, not
      // synchronously with this request — poll briefly until it lands.
      for (let attempt = 0; attempt < 8; attempt++) {
        await new Promise((r) => setTimeout(r, 400));
        const res = await fetch(`${API_BASE}/api/cameras`);
        const data = await res.json();
        if (data.error) {
          setErrorMessage(`Couldn't switch camera: ${data.error}`);
          setCurrentCameraId(data.current);
          break;
        }
        if (data.current === cameraId) {
          setCurrentCameraId(data.current);
          break;
        }
      }
    } catch {
      setErrorMessage("Failed to reach backend to switch camera.");
    } finally {
      setCameraSwitching(false);
    }
  }, []);

  const resetStats = useCallback(async () => {
    await fetch(`${API_BASE}/api/stats/reset`, { method: "POST" });
    fetchStats();
  }, [fetchStats]);

  const exportData = useCallback(async (format) => {
    const res = await fetch(`${API_BASE}/api/export`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ format }),
    });
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = format === "csv" ? "detections.csv" : "detections.json";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }, []);

  const subscribeToFeed = useCallback(async () => {
    if (abortRef.current) return;
    const controller = new AbortController();
    abortRef.current = controller;
    setFeedConnected(true);

    try {
      const res = await fetch(`${API_BASE}/api/feed`, { signal: controller.signal });
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop();
        for (const line of lines) {
          if (!line.trim()) continue;
          try {
            const payload = JSON.parse(line);
            setCurrentFrame(payload.frame);
            setCurrentDetections(payload.detections || []);
            setCurrentStats(payload.stats);
            setErrorMessage(null);
          } catch {
            // skip malformed line
          }
        }
      }
    } catch (err) {
      if (err.name !== "AbortError") {
        setErrorMessage("Video feed disconnected. Retrying...");
      }
    } finally {
      setFeedConnected(false);
      const wasAborted = abortRef.current === null; // stopCamera() already cleared it
      abortRef.current = null;
      if (!wasAborted && cameraActiveRef.current) {
        setTimeout(() => {
          if (cameraActiveRef.current) subscribeToFeed();
        }, 3000);
      }
    }
  }, []);

  const unsubscribeFromFeed = useCallback(() => {
    if (abortRef.current) {
      abortRef.current.abort();
      abortRef.current = null;
    }
  }, []);

  const startCamera = useCallback(async () => {
    await pushConfig();
    cameraActiveRef.current = true;
    setCameraActive(true);
    subscribeToFeed();
  }, [pushConfig, subscribeToFeed]);

  const stopCamera = useCallback(() => {
    cameraActiveRef.current = false;
    setCameraActive(false);
    unsubscribeFromFeed();
  }, [unsubscribeFromFeed]);

  const value = {
    availableClasses, classesLoaded, selectedClasses,
    cameras, currentCameraId, cameraSwitching, switchCamera,
    confidenceThreshold, fps, analyzeCars, mirrorVideo, cameraActive,
    currentFrame, currentDetections, currentStats, healthStatus, errorMessage, feedConnected,
    toggleClass, selectAllClasses, deselectAllClasses,
    setConfidenceThreshold: updateConfidenceThreshold,
    setFps: updateFps,
    toggleCarAnalysis,
    setMirrorVideo,
    startCamera, stopCamera,
    resetStats, exportData, fetchStats, fetchHealth,
    setErrorMessage,
  };

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used within AppProvider");
  return ctx;
}

export { API_BASE };
