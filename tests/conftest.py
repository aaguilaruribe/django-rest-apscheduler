import pytest
from apscheduler.schedulers.background import BackgroundScheduler


@pytest.fixture
def scheduler():
    """A running BackgroundScheduler using UTC timezone."""
    s = BackgroundScheduler(timezone="UTC")
    s.start()
    yield s
    if s.running:
        s.shutdown(wait=False)


def sample_job():
    """Dummy callable used as a job function in tests."""
    pass
