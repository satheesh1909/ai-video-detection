"""YOLOv8 object detection wrapper."""
import time
from datetime import datetime, timezone

from ultralytics import YOLO

import config


class Detector:
    def __init__(self, model_path=config.YOLO_MODEL, device=config.DEVICE,
                 confidence=config.CONFIDENCE_THRESHOLD, iou=config.IOU_THRESHOLD):
        self.model = YOLO(model_path)
        self.device = device
        self.confidence = confidence
        self.iou = iou
        self._frame_counter = 0

    @property
    def class_names(self):
        """All object classes this model can recognize, in id order —
        queried from the model itself rather than a hardcoded list."""
        return [self.model.names[i] for i in sorted(self.model.names)]

    def detect(self, frame, classes=None, confidence=None):
        """Run tracked inference on a frame. `classes` is an optional list
        of class name strings to filter to (e.g. ["car", "person"]).
        `confidence` overrides the instance default threshold for this
        call. Uses YOLO's built-in ByteTrack (persist=True) so each
        physical object keeps a stable `track_id` across consecutive
        frames — that's what lets callers count "3 people" instead of
        "300 person detections" for one person standing in frame. An
        object that leaves and re-enters gets a new id; this is motion/
        position tracking, not identity recognition (no biometrics)."""
        start = time.perf_counter()

        class_ids = None
        if classes:
            name_to_id = {v: k for k, v in self.model.names.items()}
            class_ids = [name_to_id[c] for c in classes if c in name_to_id]

        results = self.model.track(
            frame,
            conf=confidence if confidence is not None else self.confidence,
            iou=self.iou,
            device=self.device,
            classes=class_ids,
            persist=True,
            tracker="bytetrack.yaml",
            verbose=False,
        )[0]

        inference_time_ms = (time.perf_counter() - start) * 1000
        self._frame_counter += 1

        detections = []
        track_ids = results.boxes.id
        for i, box in enumerate(results.boxes):
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            cls_id = int(box.cls[0].item())
            conf = float(box.conf[0].item())
            cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
            area = (x2 - x1) * (y2 - y1)
            detections.append({
                "id": f"det_{self._frame_counter:06d}_{i:03d}",
                "track_id": int(track_ids[i].item()) if track_ids is not None else None,
                "class": self.model.names[cls_id],
                "confidence": round(conf, 4),
                "bbox": [round(x1), round(y1), round(x2), round(y2)],
                "center": [round(cx), round(cy)],
                "area": round(area),
            })

        return {
            "detections": detections,
            "frame_id": self._frame_counter,
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "inference_time_ms": round(inference_time_ms, 2),
        }


if __name__ == "__main__":
    import cv2
    from camera import Camera

    detector = Detector()
    with Camera() as cam:
        frame = cam.capture_frame()
        if frame is None:
            print("FAIL: no frame captured")
        else:
            result = detector.detect(frame)  # no class filter: detect anything the model knows
            print(f"OK: {len(result['detections'])} detections in {result['inference_time_ms']}ms")
            for d in result["detections"]:
                print(f"  {d['class']} conf={d['confidence']} bbox={d['bbox']}")
                x1, y1, x2, y2 = d["bbox"]
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(frame, f"{d['class']} {d['confidence']:.2f}", (x1, y1 - 8),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            cv2.imwrite("logs/test_detection.jpg", frame)
            print("Saved logs/test_detection.jpg")
