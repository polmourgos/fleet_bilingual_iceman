"""Tkinter-friendly change polling without background threads.

The callback should refresh data lists only; it must not replace active form
contents or unsaved edits.
"""


class SyncMonitor:
    def __init__(self, root, api_client, on_change, interval_ms: int = 4000, on_error=None):
        if interval_ms < 1000:
            raise ValueError("Polling interval must be at least 1000 ms")
        self.root = root
        self.api_client = api_client
        self.on_change = on_change
        self.on_error = on_error
        self.interval_ms = interval_ms
        self._version = None
        self._after_id = None
        self._running = False

    @property
    def running(self):
        return self._running

    def start(self):
        if self._running:
            return
        self._running = True
        try:
            self._version = self.api_client.sync_version()
        except Exception as exc:
            # An already-expired/disabled session must not start a polling loop.
            if getattr(exc, "status_code", None) == 401:
                self.stop()
            if self.on_error:
                self.on_error(exc)
        self._schedule()

    def _schedule(self):
        if self._running and self._after_id is None:
            self._after_id = self.root.after(self.interval_ms, self._poll)

    def _poll(self):
        self._after_id = None
        if not self._running:
            return
        try:
            current = self.api_client.sync_version()
            if self._version is None:
                self._version = current
            elif current != self._version:
                previous = self._version
                self._version = current
                self.on_change(previous, current)
        except Exception as exc:
            # Authentication loss is terminal for this monitor. Re-polling every
            # few seconds with an expired token would only create repeated errors.
            if getattr(exc, "status_code", None) == 401:
                self.stop()
            if self.on_error:
                self.on_error(exc)
        finally:
            self._schedule()

    def stop(self):
        self._running = False
        if self._after_id is not None:
            try:
                self.root.after_cancel(self._after_id)
            finally:
                self._after_id = None
