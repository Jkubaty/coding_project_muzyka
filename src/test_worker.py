from worker import PlaybackWorker
import time
from models import Track
import threading
import unittest

class TestPlaybackWorker(unittest.TestCase):
    def test_start(self):
        worker = PlaybackWorker()
        worker.start()
        self.assertTrue(worker._thread.is_alive())
        worker.stop()

    def test_add_track(self):
        worker = PlaybackWorker(interval=0.1)
        track = Track(1, "Test", "Test", 10, 5)
        worker.start()
        worker.add_track(track)
        alert = worker._alerts.get(timeout=1)
        self.assertEqual(alert, "Odtwarzanie: Test")
        worker.stop()

    def test_safe_tally(self):
        tally = SafeTally()
        threads = []
        for i in range(5):
            thread = threading.Thread(
                target=lambda: [tally.add_one() for _ in range(100)]
            )
            threads.append(thread)
            thread.start()

        for thread in threads:
            thread.join()
        self.assertEqual(tally.current(), 500)

    def test_stop(self):
        worker = PlaybackWorker(interval=5.0)
        worker.start()
        self.assertTrue(worker._thread.is_alive())
        start_time = time.time()
        worker.stop()
        end_time = time.time()
        self.assertFalse(worker._thread.is_alive())
        self.assertLess(end_time - start_time, 0.5)

class SafeTally:
    def __init__(self) -> None:
        self.total = 0
        self._lock = threading.Lock()
    def add_one(self):
        with self._lock:
            self.total += 1
    def current (self) -> int:
        with self._lock:
            return self.total


if __name__ == "__main__":
    unittest.main()
