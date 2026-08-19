"""Configuration constants for the detection app."""

# Camera
CAMERA_ID = 0
CAMERA_WIDTH = 1280
CAMERA_HEIGHT = 720
TARGET_FPS = 15

# YOLO
YOLO_MODEL = "yolov8n.pt"
CONFIDENCE_THRESHOLD = 0.5
IOU_THRESHOLD = 0.45
DEVICE = "cuda"

YOLO_CLASSES = [
    "car", "truck", "bus", "motorcycle", "bicycle",
    "person", "dog", "cat", "bird",
]

# Ollama
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "qwen2-vl"
OLLAMA_TIMEOUT_SECONDS = 2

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
