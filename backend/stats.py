"""Running statistics aggregator for detection + car analysis results."""
import csv
import io
import json
import os
import threading
import time
from collections import Counter, defaultdict, deque

import config

LOG_FIELDNAMES = ["frame_id", "timestamp", "class", "track_id", "confidence", "model", "color"]


class StatsAggregator:
    """Counts are deduplicated by track_id: a person/car/etc. that stays
    continuously in frame is counted once, not once per frame. If it
    leaves and re-enters later it gets a new track_id (from YOLO's
    ByteTrack) and is counted again — this is motion tracking, not
    identity recognition. "by_class" is therefore a cumulative count of
    unique objects seen this session, not raw per-frame detections."""

    def __init__(self, window_frames=config.STATS_WINDOW_FRAMES):
        self._lock = threading.Lock()
        self.window_frames = window_frames

        self.frame_count = 0
        self.by_class = Counter()          # cumulative unique objects per class
        self._seen_track_ids = defaultdict(set)  # class -> {track_id, ...} already counted
        self._raw_counts = Counter()       # per-frame instance counts, for confidence averaging
        self.confidence_sums = Counter()
        self.car_models = Counter()
        self.car_colors = Counter()
        self._seen_car_track_ids = set()   # track_ids already counted toward car_models/colors

        self._inference_times = deque(maxlen=window_frames)
        self._frame_timestamps = deque(maxlen=window_frames)

        self._log_rows = []
        self._start_time = time.time()

    def record_frame(self, detection_result, car_details=None):
        """detection_result: output of Detector.detect().
        car_details: optional list of {model, color, confidence, track_id}
        for cars analyzed/cached this frame."""
        with self._lock:
            self.frame_count += 1
            self._inference_times.append(detection_result["inference_time_ms"])
            self._frame_timestamps.append(time.time())

            for det in detection_result["detections"]:
                cls = det["class"]
                track_id = det.get("track_id")

                self._raw_counts[cls] += 1
                self.confidence_sums[cls] += det["confidence"]

                is_new_object = True
                if track_id is not None:
                    seen = self._seen_track_ids[cls]
                    is_new_object = track_id not in seen
                    seen.add(track_id)
                if is_new_object:
                    self.by_class[cls] += 1

                self._log_rows.append({
                    "frame_id": detection_result["frame_id"],
                    "timestamp": detection_result["timestamp"],
                    "class": cls,
                    "track_id": track_id if track_id is not None else "",
                    "confidence": det["confidence"],
                    "model": "",
                    "color": "",
                })

            for car in (car_details or []):
                track_id = car.get("track_id")
                is_new_car = track_id is None or track_id not in self._seen_car_track_ids
                if track_id is not None:
                    self._seen_car_track_ids.add(track_id)

                if is_new_car:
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
                for cls, count in self._raw_counts.items() if count
            }

            return {
                "frame_count": self.frame_count,
                "total_detections": sum(self.by_class.values()),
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
            self.by_class.clear()
            self._seen_track_ids.clear()
            self._raw_counts.clear()
            self.confidence_sums.clear()
            self.car_models.clear()
            self.car_colors.clear()
            self._seen_car_track_ids.clear()
            self._inference_times.clear()
            self._frame_timestamps.clear()
            self._log_rows.clear()
            self._start_time = time.time()

    def export_csv(self):
        with self._lock:
            rows = list(self._log_rows)
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=LOG_FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)
        return buf.getvalue()

    def export_json(self):
        with self._lock:
            rows = list(self._log_rows)
        return json.dumps({"snapshot": self.snapshot(), "log": rows}, indent=2)

    def append_to_log_file(self):
        """Write buffered rows to the CSV log file and clear the buffer.
        If an existing log file has a different column schema (e.g. from
        before track_id was added), it's archived by timestamp rather than
        appended to — mismatched columns under the old header would
        silently corrupt the file."""
        with self._lock:
            rows = list(self._log_rows)
        if not rows:
            return
        os.makedirs(config.LOG_DIR, exist_ok=True)
        path = os.path.join(config.LOG_DIR, "detections.csv")

        if os.path.exists(path):
            with open(path, newline="") as f:
                existing_header = next(csv.reader(f), None)
            if existing_header is not None and existing_header != LOG_FIELDNAMES:
                archive_path = os.path.join(
                    config.LOG_DIR, f"detections.{int(time.time())}.csv"
                )
                os.rename(path, archive_path)

        write_header = not os.path.exists(path)
        with open(path, "a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=LOG_FIELDNAMES)
            if write_header:
                writer.writeheader()
            writer.writerows(rows)
