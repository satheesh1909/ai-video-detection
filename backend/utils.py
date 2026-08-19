"""Small helpers shared across the pipeline."""
import cv2

CLASS_COLORS = {
    "car": (0, 200, 0),
    "truck": (0, 150, 255),
    "bus": (0, 100, 255),
    "motorcycle": (255, 150, 0),
    "bicycle": (255, 200, 0),
    "person": (255, 0, 150),
    "dog": (200, 0, 255),
    "cat": (150, 0, 200),
    "bird": (0, 255, 255),
}
DEFAULT_COLOR = (200, 200, 200)


def draw_detections(frame, detections, car_lookup=None):
    """Draw bounding boxes + labels on frame in place.
    car_lookup: optional dict det_id -> {model, color} to append to label."""
    car_lookup = car_lookup or {}
    for det in detections:
        x1, y1, x2, y2 = det["bbox"]
        color = CLASS_COLORS.get(det["class"], DEFAULT_COLOR)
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
