"""Entry point: wires camera + detector + stats + Flask API together."""
import logging
import threading
import time

from camera import Camera
from detector import Detector
from stats import StatsAggregator
from app import AppState, create_app
import utils
import config

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("main")


def capture_loop(state: AppState, camera: Camera, detector: Detector, stats: StatsAggregator,
                  stop_event: threading.Event):
    log.info("Capture loop starting")
    last_log_flush = time.time()

    while not stop_event.is_set():
        frame = camera.capture_frame()
        if frame is None:
            log.warning("Empty frame from camera, retrying")
            time.sleep(0.1)
            continue

        cfg = state.config_snapshot()
        result = detector.detect(frame, classes=cfg["classes"], confidence=cfg["confidence_threshold"])

        # Car analysis is wired in a later phase; empty for now.
        car_details = []
        car_lookup = {}

        annotated = utils.draw_detections(frame.copy(), result["detections"], car_lookup)
        jpeg_bytes = utils.encode_jpeg(annotated)

        state.publish_frame(jpeg_bytes, result["detections"], car_details)
        stats.record_frame(result, car_details)

        if time.time() - last_log_flush > 5.0:
            stats.append_to_log_file()
            last_log_flush = time.time()

        target_interval = 1.0 / max(cfg["fps"], 1)
        elapsed = result["inference_time_ms"] / 1000.0
        sleep_for = max(0.0, target_interval - elapsed)
        if sleep_for > 0:
            time.sleep(sleep_for)

    log.info("Capture loop stopped")


def main():
    stats = StatsAggregator()
    state = AppState(stats)

    log.info("Loading YOLO model...")
    detector = Detector()
    state.yolo_loaded = True

    log.info("Opening camera...")
    camera = Camera()
    camera.initialize()
    state.camera_ready = True

    flask_app = create_app(state)
    flask_thread = threading.Thread(
        target=lambda: flask_app.run(host=config.FLASK_HOST, port=config.FLASK_PORT,
                                      debug=config.FLASK_DEBUG, use_reloader=False),
        daemon=True,
    )
    flask_thread.start()
    log.info(f"Flask API running on http://{config.FLASK_HOST}:{config.FLASK_PORT}")

    stop_event = threading.Event()
    try:
        capture_loop(state, camera, detector, stats, stop_event)
    except KeyboardInterrupt:
        log.info("Shutting down (Ctrl+C)...")
    finally:
        stop_event.set()
        stats.append_to_log_file()
        camera.release()
        log.info("Camera released, exiting")


if __name__ == "__main__":
    main()
