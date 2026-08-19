# Backend

Real-time object detection (YOLOv8 + CUDA) with async car model/color
classification via a local Ollama vision model.

## Setup

Requires Python 3.11 (not 3.14 — torch/ultralytics wheels aren't published
for 3.14 yet as of this writing) and an NVIDIA GPU with CUDA drivers.

```bash
cd backend
./setup.ps1
```

This creates `.venv`, installs `requirements.txt`, then installs the CUDA
build of torch + torchvision **last** and pinned to specific versions —
installing `ultralytics` pulls in a CPU-only torch as a transitive
dependency and silently overrides any CUDA build installed earlier, so
order and version-pinning both matter here. See the comments in
`setup.ps1` if you need to bump versions.

## Ollama / vision model

The original spec called for Qwen2-VL. That model isn't pulled on this
machine, so `car_analyzer.py` defaults to `llava:7b`, which was already
available locally. To use a different model, change `OLLAMA_MODEL` in
`config.py` (and `ollama pull <model>` first if needed) — just avoid
"thinking"/reasoning-tuned models for this task; one that was tried
(`qwen3.5:4b`) burned most of its output budget on chain-of-thought before
answering, taking ~13s to say one word. `llava:7b` warm latency is ~3.2s
per crop, which is why car analysis runs on a background thread with a
per-car result cache (see `CarAnalyzer`/`CarAnalysisWorker` in
`car_analyzer.py` / `main.py`) rather than blocking the video loop.

## Run

```bash
./.venv/Scripts/python main.py
```

Starts the capture loop and the Flask API on `http://localhost:5000`.
Ctrl+C for a graceful shutdown (releases the camera, flushes the CSV log).

## Model size (nano vs small)

Started on `yolov8n` (nano) for raw speed, switched to `yolov8s` (small)
after real accuracy problems on small/everyday objects — see
`config.py`'s comment for the numbers. On this GPU both run at ~15ms/frame
(the model isn't the bottleneck at this scale), so there was no real
speed cost to the more accurate one. If you need to go back to nano for
a slower GPU, change `YOLO_MODEL` in `config.py`; larger objects (people,
vehicles, furniture) are usually fine on nano — it's small/textureless
objects (cutlery, cups, phones) that benefit most from the upgrade.
Neither size fixes categories that don't exist in COCO's 80 classes at
all (e.g. there's no "can" — a Coke can will never be labeled correctly,
regardless of model size).

## Object classes

No curated class list — the app detects everything the loaded YOLO model
knows (`Detector.class_names`, ~80 COCO categories), and
`GET /api/classes` reports that live from the model rather than a
hardcoded list anywhere in the code. `AppState.selected_classes` seeds
from it at startup and can be narrowed via `POST /api/config`. Box/label
colors are generated deterministically per class name (hash → hue, see
`utils.class_color`) instead of a fixed palette, since the class set isn't
fixed-size anymore.

## Object tracking / count dedup

`Detector.detect()` runs YOLO's built-in ByteTrack (`model.track(...,
persist=True, tracker="bytetrack.yaml")`) instead of plain per-frame
`predict()`, so each physical object gets a stable `track_id` across
consecutive frames — the same person standing in frame for 30 seconds is
one `track_id`, not one detection per frame. `StatsAggregator.by_class`
counts unique `track_id`s per class (cumulative for the session, cleared
on reset), not raw detections; `total_detections` in the API is the sum
of that, and a separate internal raw-per-frame count still backs
`avg_confidence_by_class`. `CarAnalyzer` also caches by `track_id` now
(falls back to its old bbox-proximity heuristic only for the rare
detection with no `track_id` yet, e.g. the first frame or two of a
brand-new track). An object that leaves frame and returns gets a new
`track_id` and is counted again — this is motion/position tracking
(ByteTrack), not face/identity recognition, so no biometric data is
stored or matched.

The `lap` package (ByteTrack's linear-assignment dependency) is in
`requirements.txt`; if you're on an older venv missing it, ultralytics
will auto-install it on first `track()` call, but running `setup.ps1`
avoids that first-run delay.

## Multiple cameras

`camera.list_cameras()` enumerates connected cameras with their real
device names (e.g. "Logi C270 HD WebCam") via `pygrabber`, which reads the
same DirectShow device list OpenCV's `CAP_DSHOW` backend indexes from —
so the ids line up. Falls back to generic "Camera N" names by probing
indices with cv2 if `pygrabber` isn't installed.

Switching cameras at runtime doesn't happen synchronously in the Flask
request thread — `Camera` objects aren't safe to touch from a thread that
isn't running the capture loop. `POST /api/camera` just records the
request (`AppState.request_camera`); the capture loop picks it up on its
next iteration, calls `Camera.switch_to()` (releases the old device,
opens the new one, same resolution/fps), and reports success or failure
back through `AppState.camera_switched`. `GET /api/cameras` reflects
whichever camera is actually active, which callers should poll briefly
after a switch request rather than assume it landed immediately.

## Endpoints

See `app.py` — `/api/health`, `/api/classes`, `/api/cameras`,
`/api/camera` (POST, `{"camera_id": N}`), `/api/config` (GET/POST),
`/api/stats`, `/api/stats/reset`, `/api/export` (POST,
`{"format": "csv"|"json"}`), `/api/feed` (newline-delimited JSON stream of
frame + detections + stats).

## Standalone component tests

Each module has a `__main__` block for isolated testing against the live
camera/GPU/Ollama:

```bash
./.venv/Scripts/python camera.py
./.venv/Scripts/python detector.py
./.venv/Scripts/python car_analyzer.py
```
