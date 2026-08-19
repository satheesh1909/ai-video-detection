"""Camera capture manager built on OpenCV."""
import cv2

import config


def list_cameras(max_probe=6):
    """List available cameras as [{"id": int, "name": str}, ...], in the
    same order OpenCV's DSHOW backend will index them. Uses pygrabber for
    real device names (e.g. "Logi C270 HD WebCam") when available; falls
    back to probing indices with cv2 and generic names otherwise."""
    try:
        from pygrabber.dshow_graph import FilterGraph
        names = FilterGraph().get_input_devices()
        return [{"id": i, "name": name} for i, name in enumerate(names)]
    except Exception:
        pass

    cameras = []
    for i in range(max_probe):
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
        if cap.isOpened():
            cameras.append({"id": i, "name": f"Camera {i}"})
        cap.release()
    return cameras


class Camera:
    def __init__(self, camera_id=config.CAMERA_ID, width=config.CAMERA_WIDTH,
                 height=config.CAMERA_HEIGHT, fps=config.TARGET_FPS):
        self.camera_id = camera_id
        self.width = width
        self.height = height
        self.fps = fps
        self.cap = None

    def initialize(self):
        self.cap = cv2.VideoCapture(self.camera_id, cv2.CAP_DSHOW)
        if not self.cap.isOpened():
            raise RuntimeError(f"Could not open camera {self.camera_id}")
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self.cap.set(cv2.CAP_PROP_FPS, self.fps)
        return self.cap

    def switch_to(self, camera_id):
        """Release the current device and open a different one, keeping
        the same resolution/fps settings. Raises if the new device can't
        be opened — caller should keep the old camera running on failure
        rather than leave the app with no camera at all."""
        old_id, old_cap = self.camera_id, self.cap
        self.camera_id = camera_id
        self.cap = None
        try:
            self.initialize()
        except Exception:
            self.camera_id = old_id
            self.cap = old_cap
            raise
        else:
            if old_cap is not None:
                old_cap.release()

    def capture_frame(self):
        if self.cap is None or not self.cap.isOpened():
            raise RuntimeError("Camera not initialized")
        ok, frame = self.cap.read()
        if not ok:
            return None
        return frame

    def release(self):
        if self.cap is not None:
            self.cap.release()
            self.cap = None

    def __enter__(self):
        self.initialize()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.release()


if __name__ == "__main__":
    print("Available cameras:", list_cameras())
    with Camera() as cam:
        frame = cam.capture_frame()
        if frame is None:
            print("FAIL: no frame captured")
        else:
            print(f"OK: captured frame shape={frame.shape} dtype={frame.dtype}")
            cv2.imwrite("logs/test_frame.jpg", frame)
            print("Saved logs/test_frame.jpg")
