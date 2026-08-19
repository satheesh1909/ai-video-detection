# Frontend

React + Vite dashboard for the object detection app: live video canvas,
object type filters, detection settings, and real-time stats/charts.

## Setup

```bash
cd frontend
npm install
```

## Run

```bash
npm run dev
```

Opens on `http://localhost:3000` (configured in `vite.config.js`). The
backend (`../backend`) must be running on `http://localhost:5000` — CORS is
already enabled there for this origin.

## Structure

- `src/context/AppContext.jsx` — all app state and backend calls (config
  push, health/stats polling, the `/api/feed` stream reader, export).
  Bounding boxes and labels are drawn server-side into the JPEG frames, so
  `VideoCanvas` just paints the image — it doesn't re-draw detections.
- `src/components/` — `VideoCanvas`, `ControlPanel` (composes
  `ObjectTypeSelector`, `DetectionSettings`, `StatsPanel`, `HealthStatus`),
  `SettingsModal`.

Separate `useFeed`/`useStats`/`useConfig` hook files from the original spec
were folded into `AppContext` directly — they'd have been thin wrappers
around the same context state with no independent behavior.
