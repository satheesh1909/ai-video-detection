"""Configuration constants for the detection app."""

# Camera
CAMERA_ID = 0
CAMERA_WIDTH = 1280
CAMERA_HEIGHT = 720
TARGET_FPS = 15

# YOLO
# yolov8n (nano) was the initial choice for raw speed, but measured
# ~15ms/frame on this GPU either way (nano vs small) — plenty of headroom
# under the 66ms budget for 15 FPS, so there's no real speed cost to the
# more accurate model. Switched to yolov8s (small) after a 10-frame
# side-by-side: a yogurt cup that yolov8n never got above 0.23 confidence
# (never clears the 0.5 threshold below) hit 0.51-0.75 with yolov8s in
# 9/10 frames; a spoon went from missed half the time to reliably caught.
YOLO_MODEL = "yolov8s.pt"
CONFIDENCE_THRESHOLD = 0.5
IOU_THRESHOLD = 0.45
DEVICE = "cuda"

# No hardcoded class list: the app detects and records every class the
# YOLO model knows out of the box (see Detector.class_names) rather than a
# curated subset. The "classes" filter in AppState is populated from that
# at startup and can be narrowed at runtime via the API/UI.

# Ollama
# NOTE: qwen2-vl is not pulled on this machine. qwen3.5:4b is available
# and vision-capable but is a reasoning model that burns most of its
# output budget on chain-of-thought before answering (~13s for one word),
# which is unusable for real-time labeling. llava:7b is vision-only, no
# reasoning overhead, and already pulled locally.
# Measured warm latency for llava:7b on this GPU is ~3.2s per crop (not
# the 300-600ms the original spec assumed for Qwen2-VL) — local 7B VLM
# inference is just slower than that on an 8GB laptop GPU. Timeout is set
# with margin above the observed warm latency; the per-car result cache
# (see car_analyzer.CarAnalyzer) keeps this off the hot path so it never
# blocks the video loop.
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "llava:7b"
OLLAMA_TIMEOUT_SECONDS = 8

# Flask
FLASK_HOST = "0.0.0.0"
FLASK_PORT = 5000
FLASK_DEBUG = False

# Processing
ANALYZE_TOP_N_CARS = 3
CAR_CONFIDENCE_MIN = 0.7
STATS_WINDOW_FRAMES = 60
FRAME_BUFFER_SIZE = 10

LOG_DIR = "logs"
