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

## Endpoints

See `app.py` — `/api/health`, `/api/config` (GET/POST), `/api/stats`,
`/api/stats/reset`, `/api/export` (POST, `{"format": "csv"|"json"}`),
`/api/feed` (newline-delimited JSON stream of frame + detections + stats).

## Standalone component tests

Each module has a `__main__` block for isolated testing against the live
camera/GPU/Ollama:

```bash
./.venv/Scripts/python camera.py
./.venv/Scripts/python detector.py
./.venv/Scripts/python car_analyzer.py
```
