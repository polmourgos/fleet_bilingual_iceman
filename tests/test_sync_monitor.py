from client.sync import SyncMonitor


class FakeRoot:
    def __init__(self):
        self.callbacks = {}
        self.next_id = 1
    def after(self, delay, callback):
        key = self.next_id
        self.next_id += 1
        self.callbacks[key] = callback
        return key
    def after_cancel(self, key):
        self.callbacks.pop(key, None)
    def run_next(self):
        key, callback = next(iter(self.callbacks.items()))
        self.callbacks.pop(key)
        callback()


class FakeApi:
    def __init__(self):
        self.version = 1
        self.error = None
    def sync_version(self):
        if self.error:
            raise self.error
        return self.version


def test_sync_monitor_notifies_only_when_version_changes():
    root = FakeRoot()
    api = FakeApi()
    changes = []
    monitor = SyncMonitor(root, api, lambda old, new: changes.append((old, new)))
    monitor.start()
    root.run_next()
    assert changes == []
    api.version = 2
    root.run_next()
    assert changes == [(1, 2)]
    monitor.stop()
    assert not root.callbacks


def test_sync_monitor_rejects_too_fast_polling():
    import pytest
    with pytest.raises(ValueError):
        SyncMonitor(FakeRoot(), FakeApi(), lambda *_: None, interval_ms=500)


def test_sync_monitor_stops_after_unauthorized_session_error():
    from client.api_client import ApiError
    root = FakeRoot()
    errors = []
    api = FakeApi()
    monitor = SyncMonitor(root, api, lambda *_: None, interval_ms=4000, on_error=errors.append)
    monitor.start()
    api.error = ApiError(401, "Invalid or expired token")
    root.run_next()
    assert not monitor.running
    assert len(errors) == 1
    assert not root.callbacks


def test_sync_monitor_reports_offline_error_and_keeps_polling():
    from client.api_client import ApiError

    root = FakeRoot()
    errors = []
    api = FakeApi()
    monitor = SyncMonitor(root, api, lambda *_: None, on_error=errors.append)
    monitor.start()
    api.error = ApiError(0, "server offline")

    root.run_next()

    assert monitor.running
    assert len(errors) == 1
    assert len(root.callbacks) == 1


def test_sync_monitor_stop_cancels_pending_callback():
    root = FakeRoot()
    api = FakeApi()
    monitor = SyncMonitor(root, api, lambda *_: None)
    monitor.start()
    assert len(root.callbacks) == 1

    monitor.stop()

    assert not monitor.running
    assert not root.callbacks



def test_sync_monitor_does_not_schedule_when_initial_version_is_unauthorized():
    from client.api_client import ApiError

    root = FakeRoot()
    errors = []
    api = FakeApi()
    api.error = ApiError(401, "session expired")
    monitor = SyncMonitor(root, api, lambda *_: None, on_error=errors.append)

    monitor.start()

    assert not monitor.running
    assert len(errors) == 1
    assert not root.callbacks
