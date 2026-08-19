"""Entry point: wires camera + detector + stats + Flask API together."""
import logging
import queue
import threading
import time

from camera import Camera, list_cameras
from car_analyzer import CarAnalyzer
from detector import Detector
from stats import StatsAggregator
from app import AppState, create_app
import utils
import config

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("main")

CAR_CLASSES = {"car", "truck", "bus"}


class CarAnalysisWorker:
    """Runs car crops through Ollama on a background thread so the video
    loop never blocks on it. Results land in the CarAnalyzer's own cache;
    the capture loop reads them back via analyzer.peek()."""

    def __init__(self, analyzer: CarAnalyzer, maxsize=config.ANALYZE_TOP_N_CARS * 2):
        self.analyzer = analyzer
        self.queue = queue.Queue(maxsize=maxsize)
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self._thread.start()

    def stop(self):
        self._stop.set()

    def submit(self, frame, detection):
        try:
            self.queue.put_nowait((frame, detection))
        except queue.Full:
            pass  # drop; a fresher frame will be along shortly

    def _run(self):
        while not self._stop.is_set():
            try:
                frame, detection = self.queue.get(timeout=0.5)
            except queue.Empty:
                continue
            try:
                result = self.analyzer.analyze(frame, detection)
                if result["cached"]:
                    log.debug(f"Car analysis cache hit: {result['model']} ({result['color']})")
                else:
                    log.info(
                        f"Ollama car analysis: {result['model']} ({result['color']}) "
                        f"in {result['analysis_time_ms']:.0f}ms [model={self.analyzer.model}]"
                    )
            except Exception:
                log.exception("Car analysis failed")


def capture_loop(state: AppState, camera: Camera, detector: Detector, stats: StatsAggregator,
                  car_worker: CarAnalysisWorker, analyzer: CarAnalyzer, stop_event: threading.Event):
    log.info("Capture loop starting")
    last_log_flush = time.time()

    while not stop_event.is_set():
        requested = state.take_requested_camera()
        if requested is not None and requested != camera.camera_id:
            log.info(f"Switching camera to id {requested}...")
            try:
                camera.switch_to(requested)
                state.camera_switched(requested)
                log.info(f"Camera switched to id {requested}")
            except Exception as e:
                state.camera_switched(camera.camera_id, error=str(e))
                log.exception(f"Failed to switch to camera {requested}, staying on {camera.camera_id}")

        frame = camera.capture_frame()
        if frame is None:
            log.warning("Empty frame from camera, retrying")
            time.sleep(0.1)
            continue

        cfg = state.config_snapshot()
        result = detector.detect(frame, classes=cfg["classes"], confidence=cfg["confidence_threshold"])

        car_lookup = {}
        car_details = []
        car_dets = [d for d in result["detections"] if d["class"] in CAR_CLASSES]

        if cfg["analyze_cars"] and car_dets:
            car_dets.sort(key=lambda d: d["confidence"], reverse=True)
            top_cars = [d for d in car_dets if d["confidence"] >= config.CAR_CONFIDENCE_MIN][:config.ANALYZE_TOP_N_CARS]
            for det in top_cars:
                car_worker.submit(frame.copy(), det)

            for det in car_dets:
                cached = analyzer.peek(det)
                if cached is not None:
                    car_lookup[det["id"]] = cached
                    car_details.append({**cached, "car_id": det["id"], "track_id": det.get("track_id")})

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
    state.set_available_classes(detector.class_names)
    state.yolo_loaded = True
    log.info(f"YOLO recognizes {len(detector.class_names)} classes")

    analyzer = CarAnalyzer()
    log.info(f"Car analysis will use Ollama model '{analyzer.model}' at {analyzer.base_url}")
    car_worker = CarAnalysisWorker(analyzer)
    car_worker.start()

    log.info("Opening camera...")
    camera = Camera()
    camera.initialize()
    state.camera_ready = True
    state.set_available_cameras(list_cameras(), camera.camera_id)
    log.info(f"Available cameras: {state.available_cameras}")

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
        capture_loop(state, camera, detector, stats, car_worker, analyzer, stop_event)
    except KeyboardInterrupt:
        log.info("Shutting down (Ctrl+C)...")
    finally:
        stop_event.set()
        car_worker.stop()
        stats.append_to_log_file()
        camera.release()
        log.info("Camera released, exiting")


if __name__ == "__main__":
    main()
