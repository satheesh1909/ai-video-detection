"""Camera capture manager built on OpenCV."""
import cv2

import config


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
    with Camera() as cam:
        frame = cam.capture_frame()
        if frame is None:
            print("FAIL: no frame captured")
        else:
            print(f"OK: captured frame shape={frame.shape} dtype={frame.dtype}")
            cv2.imwrite("logs/test_frame.jpg", frame)
            print("Saved logs/test_frame.jpg")
