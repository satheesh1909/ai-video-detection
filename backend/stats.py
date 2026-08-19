"""Running statistics aggregator for detection + car analysis results."""
import csv
import io
import json
import os
import threading
import time
from collections import Counter, deque

import config


class StatsAggregator:
    def __init__(self, window_frames=config.STATS_WINDOW_FRAMES):
        self._lock = threading.Lock()
        self.window_frames = window_frames

        self.frame_count = 0
        self.total_detections = 0
        self.by_class = Counter()
        self.confidence_sums = Counter()
        self.car_models = Counter()
        self.car_colors = Counter()

        self._inference_times = deque(maxlen=window_frames)
        self._frame_timestamps = deque(maxlen=window_frames)

        self._log_rows = []
        self._start_time = time.time()

    def record_frame(self, detection_result, car_details=None):
        """detection_result: output of Detector.detect().
        car_details: optional list of {model, color, confidence} for cars
        analyzed this frame."""
        with self._lock:
            self.frame_count += 1
            self._inference_times.append(detection_result["inference_time_ms"])
            self._frame_timestamps.append(time.time())

            for det in detection_result["detections"]:
                self.total_detections += 1
                self.by_class[det["class"]] += 1
                self.confidence_sums[det["class"]] += det["confidence"]

                self._log_rows.append({
                    "frame_id": detection_result["frame_id"],
                    "timestamp": detection_result["timestamp"],
                    "class": det["class"],
                    "confidence": det["confidence"],
                    "model": "",
                    "color": "",
                })

            for car in (car_details or []):
                if car.get("model") and car["model"] != "Unknown":
                    self.car_models[car["model"]] += 1
                if car.get("color") and car["color"] != "Unknown":
                    self.car_colors[car["color"]] += 1
                if self._log_rows:
                    self._log_rows[-1]["model"] = car.get("model", "")
                    self._log_rows[-1]["color"] = car.get("color", "")

    def snapshot(self):
        with self._lock:
            avg_inference = (
                sum(self._inference_times) / len(self._inference_times)
                if self._inference_times else 0.0
            )
            elapsed = self._frame_timestamps[-1] - self._frame_timestamps[0] \
                if len(self._frame_timestamps) >= 2 else 0.0
            active_fps = (len(self._frame_timestamps) - 1) / elapsed if elapsed > 0 else 0.0

            avg_confidence = {
                cls: round(self.confidence_sums[cls] / count, 4)
                for cls, count in self.by_class.items() if count
            }

            return {
                "frame_count": self.frame_count,
                "total_detections": self.total_detections,
                "by_class": dict(self.by_class),
                "avg_confidence_by_class": avg_confidence,
                "car_models": dict(self.car_models.most_common(5)),
                "car_colors": dict(self.car_colors.most_common(5)),
                "avg_inference_ms": round(avg_inference, 2),
                "active_fps": round(active_fps, 2),
                "uptime_seconds": round(time.time() - self._start_time, 1),
            }

    def reset(self):
        with self._lock:
            self.frame_count = 0
            self.total_detections = 0
            self.by_class.clear()
            self.confidence_sums.clear()
            self.car_models.clear()
            self.car_colors.clear()
            self._inference_times.clear()
            self._frame_timestamps.clear()
            self._log_rows.clear()
            self._start_time = time.time()

    def export_csv(self):
        with self._lock:
            rows = list(self._log_rows)
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=[
            "frame_id", "timestamp", "class", "confidence", "model", "color"
        ])
        writer.writeheader()
        writer.writerows(rows)
        return buf.getvalue()

    def export_json(self):
        with self._lock:
            rows = list(self._log_rows)
        return json.dumps({"snapshot": self.snapshot(), "log": rows}, indent=2)

    def append_to_log_file(self):
        """Write buffered rows to the CSV log file and clear the buffer."""
        with self._lock:
            rows = list(self._log_rows)
        if not rows:
            return
        os.makedirs(config.LOG_DIR, exist_ok=True)
        path = os.path.join(config.LOG_DIR, "detections.csv")
        write_header = not os.path.exists(path)
        with open(path, "a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=[
                "frame_id", "timestamp", "class", "confidence", "model", "color"
            ])
            if write_header:
                writer.writeheader()
            writer.writerows(rows)
