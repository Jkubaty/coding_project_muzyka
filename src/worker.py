import queue
import threading


class PlaybackWorker:
    def __init__(self, interval: float = 1.0) -> None:
        self._interval = interval
        self._stop_event = threading.Event()
        self._skip_event = threading.Event()
        self._events = queue.Queue()
        self._pending = queue.Queue()
        self._alerts = queue.Queue()
        self._current_track = None
        self._current_progress = 0
        self._lock = threading.Lock()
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
            with self._lock:
                self._current_track = track
                self._current_progress = 0

            self._alerts.put(f"Odtwarzanie: {track.title}")

            while True:
                with self._lock:
                    if self._current_progress >= track.duration_seconds:
                        break
                if self._stop_event.wait(timeout=self._interval):
                    break
                if self._skip_event.is_set():
                    self._skip_event.clear()
                    break
                with self._lock:
                    self._current_progress += 1
                    self._total_listened += 1

            with self._lock:
                listened = self._current_progress

            self._events.put({
                "track_id": track.track_id,
                "listened_seconds": listened
            })

    def add_track(self, track) -> None:
        self._pending.put(track)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        self._thread.join(timeout=1.0)
    def skip(self) -> None:
        self._skip_event.set()

    def show_notifications(self) -> None:
        while not self._alerts.empty():
            print(self._alerts.get())


    class ThreadSafeCounter:
        def __init__(self) -> None:
            self._value = 0
            self._lock = threading.Lock()

    def increment(self) -> None:
        with self._lock:
            self._value += 1

        def snapshot(self) -> int:
            with self._lock:
                return self._value
