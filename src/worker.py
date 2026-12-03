import threading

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
