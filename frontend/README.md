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
  `availableClasses` is fetched from `GET /api/classes` on mount (whatever
  the YOLO model actually knows, ~80 classes) rather than hardcoded here;
  `selectedClasses` seeds from that list once loaded, and `pushConfig`
  deliberately withholds the `classes` field until `classesLoaded` is true
  so an empty initial state can't overwrite the backend's default with "no
  classes."
- `src/components/` — `VideoCanvas`, `ControlPanel` (composes
  `ObjectTypeSelector`, `DetectionSettings`, `StatsPanel`, `HealthStatus`),
  `SettingsModal`. `ObjectTypeSelector` renders the class list in a
  scrollable, filterable checkbox grid (search box + max-height container)
  since ~80 items don't fit as a flat grid the way the original 9-item
  list did.

Separate `useFeed`/`useStats`/`useConfig` hook files from the original spec
were folded into `AppContext` directly — they'd have been thin wrappers
around the same context state with no independent behavior.
