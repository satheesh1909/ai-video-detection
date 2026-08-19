"""Flask REST + SSE API. Endpoints operate on a shared AppState populated
by main.py (camera, detector, stats aggregator, live config)."""
import csv
import io
import json
import threading

import requests
from flask import Flask, Response, jsonify, request, send_file
from flask_cors import CORS

import config


class AppState:
    """Shared mutable state between the capture loop (main.py) and the
    Flask API. Thread-safe via a single lock for the small bits that are
    read/written from both threads."""

    def __init__(self, stats):
        self.stats = stats
        self._lock = threading.Lock()

        self.available_classes = []  # populated once the YOLO model loads
        self.selected_classes = []
        self.confidence_threshold = config.CONFIDENCE_THRESHOLD
        self.fps = config.TARGET_FPS
        self.analyze_cars = True

        self.camera_ready = False
        self.yolo_loaded = False

        self.latest_frame_jpeg = None
        self.latest_detections = None
        self.latest_car_details = []
        self._frame_event = threading.Event()

    def set_available_classes(self, class_names):
        with self._lock:
            self.available_classes = list(class_names)
            if not self.selected_classes:
                self.selected_classes = list(class_names)

    def update_config(self, body):
        with self._lock:
            if "classes" in body:
                self.selected_classes = list(body["classes"])
            if "confidence_threshold" in body:
                self.confidence_threshold = float(body["confidence_threshold"])
            if "fps" in body:
                self.fps = int(body["fps"])
            if "analyze_cars" in body:
                self.analyze_cars = bool(body["analyze_cars"])

    def config_snapshot(self):
        with self._lock:
            return {
                "classes": list(self.selected_classes),
                "confidence_threshold": self.confidence_threshold,
                "fps": self.fps,
                "analyze_cars": self.analyze_cars,
            }

    def publish_frame(self, jpeg_bytes, detections, car_details):
        with self._lock:
            self.latest_frame_jpeg = jpeg_bytes
            self.latest_detections = detections
            self.latest_car_details = car_details
        self._frame_event.set()

    def wait_for_frame(self, timeout=1.0):
        got = self._frame_event.wait(timeout)
        self._frame_event.clear()
        return got

    def latest_payload(self):
        import base64
        with self._lock:
            if self.latest_frame_jpeg is None:
                return None
            return {
                "frame": base64.b64encode(self.latest_frame_jpeg).decode("ascii"),
                "detections": self.latest_detections,
                "stats": self.stats.snapshot() | {
                    "car_details": self.latest_car_details,
                },
            }


def check_ollama():
    try:
        r = requests.get(f"{config.OLLAMA_BASE_URL}/api/tags", timeout=config.OLLAMA_TIMEOUT_SECONDS)
        return "connected" if r.ok else "disconnected"
    except requests.RequestException:
        return "disconnected"


def create_app(state: AppState):
    app = Flask(__name__)
    CORS(app)

    @app.route("/api/health")
    def health():
        return jsonify({
            "backend": "ok",
            "camera": "ready" if state.camera_ready else "not_ready",
            "yolo": "loaded" if state.yolo_loaded else "not_loaded",
            "ollama": check_ollama(),
        })

    @app.route("/api/classes")
    def get_classes():
        with state._lock:
            return jsonify({"classes": list(state.available_classes)})

    @app.route("/api/config", methods=["POST"])
    def set_config():
        body = request.get_json(force=True, silent=True)
        if body is None:
            return jsonify({"error": "invalid JSON body"}), 400
        state.update_config(body)
        return jsonify({"status": "ok"})

    @app.route("/api/config", methods=["GET"])
    def get_config():
        return jsonify(state.config_snapshot())

    @app.route("/api/stats")
    def get_stats():
        return jsonify(state.stats.snapshot())

    @app.route("/api/stats/reset", methods=["POST"])
    def reset_stats():
        state.stats.reset()
        return jsonify({"status": "reset"})

    @app.route("/api/export", methods=["POST"])
    def export_data():
        body = request.get_json(force=True, silent=True) or {}
        fmt = body.get("format", "csv")
        if fmt == "csv":
            data = state.stats.export_csv()
            buf = io.BytesIO(data.encode("utf-8"))
            return send_file(buf, mimetype="text/csv", as_attachment=True,
                              download_name="detections.csv")
        elif fmt == "json":
            data = state.stats.export_json()
            buf = io.BytesIO(data.encode("utf-8"))
            return send_file(buf, mimetype="application/json", as_attachment=True,
                              download_name="detections.json")
        return jsonify({"error": "format must be 'csv' or 'json'"}), 400

    @app.route("/api/feed")
    def feed():
        def stream():
            while True:
                state.wait_for_frame(timeout=1.0)
                payload = state.latest_payload()
                if payload is not None:
                    yield json.dumps(payload) + "\n"

        return Response(stream(), mimetype="application/x-ndjson")

    return app


if __name__ == "__main__":
    from stats import StatsAggregator

    state = AppState(StatsAggregator())
    state.set_available_classes(["car", "person", "dog", "cat"])  # stand-in; real list comes from Detector
    app = create_app(state)
    with app.test_client() as c:
        print("GET /api/classes ->", c.get("/api/classes").get_json())
        print("GET /api/health ->", c.get("/api/health").get_json())
        print("GET /api/config ->", c.get("/api/config").get_json())
        print("POST /api/config ->", c.post(
            "/api/config", json={"classes": ["car", "person"], "confidence_threshold": 0.6}
        ).get_json())
        print("GET /api/config (after) ->", c.get("/api/config").get_json())
        print("GET /api/stats ->", c.get("/api/stats").get_json())
        print("POST /api/stats/reset ->", c.post("/api/stats/reset").get_json())
        print("POST /api/export csv status ->", c.post("/api/export", json={"format": "csv"}).status_code)
