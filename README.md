# Real-Time Object Detection & Car Analysis App

Live camera object detection (YOLOv8 on GPU) with car model/color
classification via a local vision model through Ollama. Two-panel React
dashboard: live annotated video feed + controls/stats.

Recognition is open-set, not a curated shortlist: the app detects and
records every class the YOLO model knows (~80 COCO categories — people,
vehicles, animals, furniture, electronics, food, etc.), queried live from
the model via `GET /api/classes` rather than hardcoded anywhere. The
"Object Types" panel is a filter over what's recorded/displayed, seeded
from that full list.

## Status

Fully built and verified end-to-end (camera → GPU detection → async car
analysis → Flask/SSE API → React dashboard). See `backend/README.md` and
`frontend/README.md` for setup, and git log for the build history.

## Quick start

```bash
cd backend && ./setup.ps1 && ./.venv/Scripts/python main.py
```

In a second terminal:

```bash
cd frontend && npm install && npm run dev
```

Open `http://localhost:3000`, click **Start Camera**.

## Deviations from the original spec

- **Python 3.11**, not whatever's on `PATH` — this machine's default is
  3.14, which has no torch/ultralytics wheels yet.
- **Car analysis model is `llava:7b`**, not Qwen2-VL — not pulled on this
  Ollama instance. `qwen3.5:4b` was tried first since it's vision-capable
  and already local, but it's a reasoning model that spends most of its
  output on chain-of-thought before answering (~13s for one word) —
  unusable for this. `llava:7b` has no such overhead.
- **Car analysis latency is ~3.2s warm**, not the spec's 300-600ms
  estimate — that number assumed hardware/model this laptop doesn't have.
  It's kept off the video loop's hot path (background thread + queue +
  per-car cache in `car_analyzer.py`), so it never drags down the 15 FPS
  video stream.
- **Frontend hooks folded into `AppContext`** — separate `useFeed`/
  `useStats`/`useConfig` files would have been thin wrappers with no
  independent logic.
- **`/api/feed` is newline-delimited JSON over a streamed HTTP response**,
  not `text/event-stream` SSE — functionally equivalent for this one-way
  stream and simpler to consume via `fetch` + `ReadableStream` than
  shoehorning binary-frame payloads into the SSE `data:` line format.

## Verified working (this session)

Camera capture (1280×720 @ ~15 FPS target, ~12-14 FPS actual), CUDA YOLO
inference (~15-27ms/frame steady-state on an RTX 5070 Laptop GPU), stats
aggregation, all Flask endpoints, the video/detections/stats stream, async
car analysis wiring (structurally verified — no car was in frame during
testing, so model/color accuracy on a real car hasn't been spot-checked),
CSV/JSON export, health status, SSE reconnect-on-disconnect, and responsive
layout at mobile/tablet/desktop widths.

**Not yet verified**: car model/color accuracy against a real car (point
the camera at one and check the label), and no test suite exists — testing
so far is manual/scripted smoke testing per component, not automated.

Open-set detection (all 80 COCO classes, dynamic `/api/classes` +
scrollable/filterable UI instead of a hardcoded 9-item list) was added
after initial build and verified live: the app picked up "bottle" —
a class never in the original curated list — with its own
auto-generated color, alongside "person".

Object tracking + count dedup was added after that: YOLO now runs with a
built-in ByteTrack tracker (`persist=True`) instead of plain per-frame
detection, assigning each physical object a stable `track_id` while it
stays in view. Stats count unique objects (one `track_id` = one count),
not raw per-frame detections — verified live at 531 processed frames
showing "Unique Objects Seen: 1" for one bottle continuously in view,
versus the old behavior which would have shown ~531. An object that
leaves frame and comes back gets a new id and is counted again — this is
motion/position tracking, not identity recognition, so no biometric data
is stored. Found and fixed one real bug along the way: the CSV log's
column schema changed (added `track_id`), so `stats.append_to_log_file()`
now detects a header mismatch against an existing `detections.csv` and
archives the old file by timestamp instead of corrupting it with
misaligned columns.

Multi-camera support was added next: `backend/camera.py` now enumerates
connected cameras by real device name (via `pygrabber`, reading the same
DirectShow list OpenCV indexes from), and the Settings modal has a live
picker. Switching happens through the capture loop (not the Flask request
thread — `VideoCapture` objects aren't thread-safe to touch from outside
it), so the frontend requests a switch and polls briefly until it lands.
Verified live on this machine with a laptop's built-in "Integrated
Camera" (index 0) and a plugged-in "Logi C270 HD WebCam" (index 1) —
captured a frame before and after switching through the actual UI
dropdown (not just the API directly) and confirmed the video itself
changed. One thing worth knowing if you're testing this yourself: a
stale browser tab left open from much earlier in a long session can keep
running its old JS and issue its own requests independently — if a
camera switch looks like it reverted on its own, check for a duplicate
tab before suspecting the switch logic.

Switched the detection model from `yolov8n` (nano) to `yolov8s` (small)
after a user-reported accuracy problem: a yogurt cup and a spoon weren't
being recognized. Diagnosed with the model's own confidence scores rather
than guessing — nano saw the cup but never above 0.23 confidence across
10 live frames (the display threshold is 0.5, so it never appeared);
small hit 0.51-0.75 in 9 of those 10 frames. Speed cost was negligible
(~15ms either way on this GPU — the model isn't the bottleneck at this
scale), so it was a clear win. One thing the swap doesn't fix: a Coke can
was also reported as unrecognized, but "can" isn't one of COCO's 80
classes at any model size — that's a vocabulary limit, not an accuracy
one.
