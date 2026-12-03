import threading
import time
import queue


class PlaybackWorker:
    def __init__(self, interval: float = 1.0) -> None:
        self._interval = interval
        self._stop_event = threading.Event()
        self._pending = queue.Queue()
        self._current_track = None
        self._current_progress = 0
        self._total_listened = 0

        self._thread = threading.Thread(
            target=self._run_loop, name="playback-worker"
        )

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                track = self._pending.get(timeout=0.1)
            except queue.Empty:
                continue

            self._current_track = track
            self._current_progress = 0
            while self._current_progress < track.duration_seconds:
                if self._stop_event.wait(timeout=self._interval):
                    break

                self._current_progress += 1
                self._total_listened += 1

            self._current_track = None

    def add_track(self, track) -> None:
        self._pending.put(track)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        self._thread.join(timeout=1.0)



