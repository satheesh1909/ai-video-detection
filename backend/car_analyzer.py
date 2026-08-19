"""Car model + color classification via a local vision-capable Ollama model."""
import base64
import re
import time

import cv2
import requests

import config

PROMPT = (
    "Look at this car image. Identify its model and primary color. "
    "Respond in EXACTLY this format with no other text: "
    "Model: <make and model> | Color: <primary color>"
)

RESPONSE_RE = re.compile(r"Model:\s*(.+?)\s*\|\s*Color:\s*(.+)", re.IGNORECASE)


def _crop_and_encode(frame, bbox):
    x1, y1, x2, y2 = bbox
    h, w = frame.shape[:2]
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(w, x2), min(h, y2)
    if x2 <= x1 or y2 <= y1:
        return None
    crop = frame[y1:y2, x1:x2]
    ok, buf = cv2.imencode(".jpg", crop, [cv2.IMWRITE_JPEG_QUALITY, 90])
    if not ok:
        return None
    return base64.b64encode(buf.tobytes()).decode("ascii")


def _parse_response(text):
    match = RESPONSE_RE.search(text)
    if not match:
        return "Unknown", "Unknown"
    model = match.group(1).strip().strip(".")
    color = match.group(2).strip().strip(".")
    return model or "Unknown", color or "Unknown"


class CarAnalyzer:
    """Analyzes cropped car images via Ollama. Caches results by the
    detector's track_id so the same physical car isn't re-analyzed every
    frame while it stays in view. Falls back to a bbox center/area
    proximity match for the rare case a detection has no track_id yet
    (e.g. the first frame or two of a brand-new track, before ByteTrack
    confirms it)."""

    def __init__(self, base_url=config.OLLAMA_BASE_URL, model=config.OLLAMA_MODEL,
                 timeout=config.OLLAMA_TIMEOUT_SECONDS, center_tolerance_px=60,
                 area_change_tolerance=0.2, cache_ttl_seconds=10):
        self.base_url = base_url
        self.model = model
        self.timeout = timeout
        self.center_tolerance_px = center_tolerance_px
        self.area_change_tolerance = area_change_tolerance
        self.cache_ttl_seconds = cache_ttl_seconds
        self._cache_by_track = {}  # track_id -> {result, last_seen}
        self._cache_fallback = []  # [{center, area, result, last_seen}, ...] for untracked detections

    def peek(self, detection):
        """Non-triggering cache lookup for use on the hot path (drawing
        labels). Returns a cached result dict or None; never calls Ollama."""
        return self._find_cached(detection)

    def _find_cached(self, detection):
        now = time.time()
        track_id = detection.get("track_id")

        if track_id is not None:
            entry = self._cache_by_track.get(track_id)
            if entry and now - entry["last_seen"] < self.cache_ttl_seconds:
                entry["last_seen"] = now
                return entry["result"]
            return None

        center, area = tuple(detection["center"]), detection["area"]
        self._cache_fallback = [c for c in self._cache_fallback if now - c["last_seen"] < self.cache_ttl_seconds]
        for entry in self._cache_fallback:
            dx = center[0] - entry["center"][0]
            dy = center[1] - entry["center"][1]
            dist = (dx * dx + dy * dy) ** 0.5
            area_change = abs(area - entry["area"]) / max(entry["area"], 1)
            if dist < self.center_tolerance_px and area_change < self.area_change_tolerance:
                entry["last_seen"] = now
                entry["center"] = center
                entry["area"] = area
                return entry["result"]
        return None

    def _cache_result(self, detection, result):
        now = time.time()
        track_id = detection.get("track_id")
        if track_id is not None:
            self._cache_by_track[track_id] = {"result": result, "last_seen": now}
        else:
            self._cache_fallback.append({
                "center": tuple(detection["center"]), "area": detection["area"],
                "result": result, "last_seen": now,
            })

    def analyze(self, frame, detection):
        """detection: one item from Detector.detect()['detections'] with
        class == 'car'/'truck'/'bus'. Returns
        {car_id, track_id, model, color, confidence, analysis_time_ms}."""
        start = time.perf_counter()

        cached = self._find_cached(detection)
        if cached is not None:
            return {
                **cached,
                "car_id": detection["id"],
                "track_id": detection.get("track_id"),
                "analysis_time_ms": round((time.perf_counter() - start) * 1000, 2),
                "cached": True,
            }

        image_b64 = _crop_and_encode(frame, detection["bbox"])
        if image_b64 is None:
            return self._unknown(detection, start)

        try:
            resp = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": PROMPT,
                    "images": [image_b64],
                    "stream": False,
                },
                timeout=self.timeout,
            )
            resp.raise_for_status()
            text = resp.json().get("response", "")
            model_name, color = _parse_response(text)
        except (requests.RequestException, ValueError):
            return self._unknown(detection, start)

        result = {"model": model_name, "color": color, "confidence": detection["confidence"]}
        self._cache_result(detection, result)

        return {
            **result,
            "car_id": detection["id"],
            "track_id": detection.get("track_id"),
            "analysis_time_ms": round((time.perf_counter() - start) * 1000, 2),
            "cached": False,
        }

    def _unknown(self, detection, start):
        return {
            "car_id": detection["id"],
            "track_id": detection.get("track_id"),
            "model": "Unknown",
            "color": "Unknown",
            "confidence": detection["confidence"],
            "analysis_time_ms": round((time.perf_counter() - start) * 1000, 2),
            "cached": False,
        }


if __name__ == "__main__":
    from camera import Camera
    from detector import Detector

    detector = Detector()
    analyzer = CarAnalyzer()
    with Camera() as cam:
        frame = cam.capture_frame()
        result = detector.detect(frame, classes=["car", "truck", "bus"], confidence=0.3)
        print(f"{len(result['detections'])} car-class detections")
        for det in result["detections"]:
            analysis = analyzer.analyze(frame, det)
            print(analysis)
        if not result["detections"]:
            print("No car detected in test frame — point camera at a car/car photo to test analysis.")
