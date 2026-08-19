"""Small helpers shared across the pipeline."""
import colorsys
import zlib

import cv2

_color_cache = {}


def class_color(class_name):
    """Deterministic, visually distinct BGR color for any class name — no
    hardcoded palette needed since the model can report any of ~80
    COCO classes, not a fixed curated set."""
    if class_name not in _color_cache:
        hue = (zlib.crc32(class_name.encode()) % 360) / 360.0
        r, g, b = colorsys.hsv_to_rgb(hue, 0.65, 1.0)
        _color_cache[class_name] = (int(b * 255), int(g * 255), int(r * 255))
    return _color_cache[class_name]


def draw_detections(frame, detections, car_lookup=None):
    """Draw bounding boxes + labels on frame in place.
    car_lookup: optional dict det_id -> {model, color} to append to label."""
    car_lookup = car_lookup or {}
    for det in detections:
        x1, y1, x2, y2 = det["bbox"]
        color = class_color(det["class"])
        label = f"{det['class']} {det['confidence']:.2f}"

        car_info = car_lookup.get(det["id"])
        if car_info:
            label += f" [{car_info['model']} {car_info['color']}]"

        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        cv2.rectangle(frame, (x1, max(0, y1 - th - 8)), (x1 + tw + 4, y1), color, -1)
        cv2.putText(frame, label, (x1 + 2, max(12, y1 - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
    return frame


def encode_jpeg(frame, quality=80):
    ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        return None
    return buf.tobytes()
