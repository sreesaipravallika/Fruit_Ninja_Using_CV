import threading
import time

import cv2

from settings import CAM_W, CAM_H, CAM_FPS, CAM_EXPOSURE


def open_camera():
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)   # DirectShow is faster on Windows
    if not cap.isOpened():
        cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAM_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_H)
    cap.set(cv2.CAP_PROP_FPS, CAM_FPS)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    if CAM_EXPOSURE is not None:
        cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)    # 0.25 = manual exposure (DirectShow)
        cap.set(cv2.CAP_PROP_EXPOSURE, CAM_EXPOSURE)
    print(f"Camera: {int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))}x"
          f"{int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))}, "
          f"{cap.get(cv2.CAP_PROP_FPS):.0f} fps reported")
    return cap


class ThreadedCamera:
    """Reads the webcam in a background thread, so the game always gets the newest frame."""

    def __init__(self):
        self.cap = open_camera()
        self._lock = threading.Lock()
        self._frame = None
        self._stamp = 0.0
        self._count = 0
        self.failed = False
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _loop(self):
        last_ok = time.time()
        while self._running:
            ok, frame = self.cap.read()
            now = time.time()
            if ok:
                last_ok = now
                with self._lock:
                    self._frame, self._stamp = frame, now
                    self._count += 1
            else:
                if now - last_ok > 5.0:
                    self.failed = True
                    return
                time.sleep(0.01)

    def read(self):
        """Returns (newest frame, time it arrived, frame counter)."""
        with self._lock:
            return self._frame, self._stamp, self._count

    def release(self):
        self._running = False
        self._thread.join(timeout=1.0)
        self.cap.release()