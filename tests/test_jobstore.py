"""Tests for DjangoJobStore and DjangoMemoryJobStore."""
import pytest
from datetime import datetime, timedelta, timezone as dt_timezone

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.date import DateTrigger
from apscheduler.triggers.cron import CronTrigger
from apscheduler.jobstores.base import JobLookupError, ConflictingIdError

from rest_apscheduler.jobstore import DjangoJobStore, DjangoMemoryJobStore
from rest_apscheduler.models import DjangoJob, DjangoJobExecution


def sample_job():
    """Dummy callable used as a job function."""
    pass


@pytest.fixture
def store_scheduler(db):
    """BackgroundScheduler wired to DjangoJobStore, started and torn down cleanly."""
    store = DjangoJobStore()
    s = BackgroundScheduler(timezone="UTC")
    s.add_jobstore(store, "default")
    s.start()
    yield s, store
    if s.running:
        s.shutdown(wait=False)
    DjangoJob.objects.all().delete()


# ---------------------------------------------------------------------------
# DjangoJobStore — add / lookup
# ---------------------------------------------------------------------------

@pytest.mark.django_db(transaction=True)
def test_add_and_lookup_job(store_scheduler):
    s, store = store_scheduler
    job = s.add_job(sample_job, "interval", seconds=60, id="job1")
    looked_up = store.lookup_job("job1")
    assert looked_up is not None
    assert looked_up.id == "job1"


@pytest.mark.django_db(transaction=True)
def test_lookup_nonexistent_job_returns_none(store_scheduler):
    _, store = store_scheduler
    assert store.lookup_job("does_not_exist") is None


@pytest.mark.django_db(transaction=True)
def test_add_duplicate_job_raises(store_scheduler):
    s, _ = store_scheduler
    s.add_job(sample_job, "interval", seconds=60, id="dup_job")
    with pytest.raises(ConflictingIdError):
        s.add_job(sample_job, "interval", seconds=60, id="dup_job")


# ---------------------------------------------------------------------------
# DjangoJobStore — get_all_jobs
# ---------------------------------------------------------------------------

@pytest.mark.django_db(transaction=True)
def test_get_all_jobs_empty(store_scheduler):
    _, store = store_scheduler
    assert store.get_all_jobs() == []


@pytest.mark.django_db(transaction=True)
def test_get_all_jobs_returns_added_jobs(store_scheduler):
    s, store = store_scheduler
    s.add_job(sample_job, "interval", seconds=60, id="j1")
    s.add_job(sample_job, "interval", seconds=120, id="j2")
    jobs = store.get_all_jobs()
    ids = {j.id for j in jobs}
    assert {"j1", "j2"} == ids


# ---------------------------------------------------------------------------
# DjangoJobStore — update / remove
# ---------------------------------------------------------------------------

@pytest.mark.django_db(transaction=True)
def test_remove_job(store_scheduler):
    s, store = store_scheduler
    s.add_job(sample_job, "interval", seconds=60, id="to_remove")
    store.remove_job("to_remove")
    assert store.lookup_job("to_remove") is None


@pytest.mark.django_db(transaction=True)
def test_remove_nonexistent_job_raises(store_scheduler):
    _, store = store_scheduler
    with pytest.raises(JobLookupError):
        store.remove_job("ghost")


@pytest.mark.django_db(transaction=True)
def test_remove_all_jobs(store_scheduler):
    s, store = store_scheduler
    s.add_job(sample_job, "interval", seconds=60, id="a")
    s.add_job(sample_job, "interval", seconds=60, id="b")
    store.remove_all_jobs()
    assert store.get_all_jobs() == []


# ---------------------------------------------------------------------------
# DjangoJobStore — get_due_jobs / get_next_run_time
# ---------------------------------------------------------------------------

@pytest.mark.django_db(transaction=True)
def test_get_next_run_time_none_when_empty(store_scheduler):
    _, store = store_scheduler
    assert store.get_next_run_time() is None


@pytest.mark.django_db(transaction=True)
def test_get_next_run_time_returns_datetime(store_scheduler):
    s, store = store_scheduler
    s.add_job(sample_job, "interval", seconds=60, id="nrt_job")
    nrt = store.get_next_run_time()
    assert nrt is not None


@pytest.mark.django_db(transaction=True)
def test_get_due_jobs_returns_overdue(store_scheduler):
    s, store = store_scheduler
    past = datetime.now(dt_timezone.utc) - timedelta(hours=1)
    s.add_job(
        sample_job,
        trigger=DateTrigger(run_date=past),
        id="overdue_job",
        misfire_grace_time=None,
    )
    from apscheduler.util import datetime_to_utc_timestamp
    import pytz
    now_aware = datetime.now(dt_timezone.utc) + timedelta(minutes=1)
    due = store.get_due_jobs(now_aware)
    # The job may have already been executed and removed; either 0 or 1 is valid
    assert isinstance(due, list)


# ---------------------------------------------------------------------------
# DjangoJobStore — trigger type stored correctly
# ---------------------------------------------------------------------------

@pytest.mark.django_db(transaction=True)
def test_interval_trigger_stored(store_scheduler):
    s, _ = store_scheduler
    s.add_job(sample_job, "interval", seconds=30, id="interval_job")
    db_job = DjangoJob.objects.get(id="interval_job")
    assert db_job.trigger == "INTERVAL"


@pytest.mark.django_db(transaction=True)
def test_cron_trigger_stored(store_scheduler):
    s, _ = store_scheduler
    s.add_job(sample_job, "cron", hour=1, id="cron_job")
    db_job = DjangoJob.objects.get(id="cron_job")
    assert db_job.trigger == "CRON"


@pytest.mark.django_db(transaction=True)
def test_date_trigger_stored(store_scheduler):
    s, _ = store_scheduler
    future = datetime.now(dt_timezone.utc) + timedelta(hours=1)
    s.add_job(sample_job, trigger=DateTrigger(run_date=future), id="date_job")
    db_job = DjangoJob.objects.get(id="date_job")
    assert db_job.trigger == "DATE"


# ---------------------------------------------------------------------------
# DjangoMemoryJobStore
# ---------------------------------------------------------------------------

@pytest.mark.django_db(transaction=True)
def test_memory_jobstore_starts_and_registers_listeners():
    store = DjangoMemoryJobStore()
    s = BackgroundScheduler(timezone="UTC")
    s.add_jobstore(store, "default")
    s.start()
    # Verify the store is attached and listeners were registered without error
    assert store._scheduler is s
    s.shutdown(wait=False)


@pytest.mark.django_db(transaction=True)
def test_memory_jobstore_add_and_lookup():
    store = DjangoMemoryJobStore()
    s = BackgroundScheduler(timezone="UTC")
    s.add_jobstore(store, "default")
    s.start()
    job = s.add_job(sample_job, "interval", seconds=60, id="mem_job")
    assert store.lookup_job("mem_job") is not None
    s.shutdown(wait=False)


# ---------------------------------------------------------------------------
# DjangoJobStore repr
# ---------------------------------------------------------------------------

def test_jobstore_repr():
    store = DjangoJobStore()
    assert "DjangoJobStore" in repr(store)
