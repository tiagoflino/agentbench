import collections
import threading


class WorkerPool:
    def __init__(self, workers=4):
        self.workers = workers
        self._q = collections.deque()
        self._cv = threading.Condition()
        self.count = 0
        self._error = None
        self._stop = False
        self.threads = []

    def start(self):
        for _ in range(self.workers):
            t = threading.Thread(target=self._loop, daemon=True)
            t.start()
            self.threads.append(t)

    def submit(self, items):
        with self._cv:
            self._q.extend(items)
            self._cv.notify_all()

    def _loop(self):
        while True:
            with self._cv:
                while not self._q and not self._stop:
                    self._cv.wait(timeout=0.1)
                if not self._q and self._stop:
                    return
                item = self._q.popleft()
            try:
                if item == "boom":
                    raise ValueError("boom")
            except Exception as exc:  # noqa
                with self._cv:
                    self._error = exc
            with self._cv:
                self.count += 1

    def raise_if_error(self):
        if self._error is not None:
            raise self._error
        return None

    def stop(self):
        with self._cv:
            self._stop = True
            self._cv.notify_all()
        for t in self.threads:
            t.join(timeout=1.0)
