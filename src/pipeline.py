import sqlite3
import threading
import queue

_STOP = object()


class ScrobbleRecorder:
    def __init__(self, db_path="music.db", workers=2, batch_size=10):
        self._db_path = db_path
        self._batch_size = batch_size
        self._inbox = queue.Queue(maxsize=20)
        self._writer = BatchDbWriter(db_path, batch_size)
        self._alerts = queue.Queue()
        self._workers = []
        self._errors = 0

        for i in range(workers):
            thread = threading.Thread(
                target=self._run,
                name=f"scrobble-recorder-{i}"
            )
            self._workers.append(thread)

    def start(self):
        for worker in self._workers:
            worker.start()

    def submit(self, event):
        try:
            self._inbox.put(event, timeout=0.5)
            return True
        except queue.Full:
            self._alerts.put("Kolejka jest pełna")
            return False

    def _run(self):
        conn = sqlite3.connect(self._db_path, timeout=5.0)
        batch = []

        try:
            while True:
                try:
                    item = self._inbox.get(timeout=1.0)
                except queue.Empty:
                    item = None

                try:
                    if item is _STOP:
                        break

                    if item is not None:
                        track_id = item["track_id"]
                        listened = item["listened_seconds"]

                        if track_id <= 0 or listened < 0:
                            raise ValueError("Niepoprawne dane odsłuchu")

                        batch.append((track_id, listened))

                    if batch and (
                        len(batch) >= self._batch_size or item is None
                    ):
                        self._flush(conn, batch)

                except Exception as exc:
                    self._errors += 1
                    self._alerts.put(f"Błąd: {exc}")

                finally:
                    if item is not None:
                        self._inbox.task_done()

            self._flush(conn, batch)

        finally:
            conn.close()

    def _flush(self, conn, batch):
        if not batch:
            return

        with conn:
            conn.executemany(
                """
                INSERT INTO play_history (track_id, listened_seconds)
                VALUES (?, ?);
                """,
                batch
            )

        batch.clear()

    def stop(self):
        for _ in self._workers:
            self._inbox.put(_STOP)

        for worker in self._workers:
            worker.join()

    def shutdown(self) -> None:
        for _ in self._workers:
            self._inbox.put(_STOP)
        for t in self._workers:
            t.join(timeout=2.0)
        self._writer.stop()

class BatchDbWriter:
    def _run(self) -> None:
        conn = sqlite3.connect(self._db_path, timeout=5.0)
        batch: list[tuple[int, str]] = []
        try:
            while True:
                try:
                    item = self._inbox.get(timeout=self._flush_every)
                except queue.Empty:
                    item = None

                if item is _STOP:
                    break

                if item is not None:
                    batch.append(item)

                full = len(batch) >= self._batch_size
                if batch and (item is None or full):
                    self._flush(conn, batch)

            self._flush(conn, batch)
        finally:
            conn.close()