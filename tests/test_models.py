"""Tests for rest_apscheduler/models.py"""
import pytest
from datetime import datetime, timezone as dt_timezone

from rest_apscheduler.models import DjangoJob, DjangoJobExecution


@pytest.mark.django_db
def test_djangojob_str_with_next_run_time():
    job = DjangoJob.objects.create(
        id="my_job",
        next_run_time=datetime(2024, 6, 1, 12, 0, 0, tzinfo=dt_timezone.utc),
        trigger="INTERVAL",
        job_state=b"",
    )
    result = str(job)
    assert "my_job" in result
    assert "paused" not in result


@pytest.mark.django_db
def test_djangojob_str_paused_when_no_next_run_time():
    job = DjangoJob.objects.create(
        id="paused_job",
        next_run_time=None,
        trigger="CRON",
        job_state=b"",
    )
    assert "paused" in str(job)


@pytest.mark.django_db
def test_djangojob_ordering():
    DjangoJob.objects.create(
        id="job_b",
        next_run_time=datetime(2024, 6, 2, 0, 0, 0, tzinfo=dt_timezone.utc),
        trigger="DATE",
        job_state=b"",
    )
    DjangoJob.objects.create(
        id="job_a",
        next_run_time=datetime(2024, 6, 1, 0, 0, 0, tzinfo=dt_timezone.utc),
        trigger="DATE",
        job_state=b"",
    )
    jobs = list(DjangoJob.objects.all())
    assert jobs[0].id == "job_a"
    assert jobs[1].id == "job_b"


@pytest.mark.django_db
def test_djangojobexecution_status_constants():
    assert DjangoJobExecution.START == "Job Added"
    assert DjangoJobExecution.SUCCESS == "Executed"
    assert DjangoJobExecution.ERROR == "Error!"
    assert DjangoJobExecution.MISSED == "Missed!"


@pytest.mark.django_db
def test_djangojobexecution_create():
    now = datetime(2024, 6, 1, 12, 0, 0, tzinfo=dt_timezone.utc)
    execution = DjangoJobExecution.objects.create(
        job="my_job",
        status=DjangoJobExecution.START,
        run_time=now,
        type="INTERVAL",
    )
    assert execution.pk is not None
    assert execution.status == DjangoJobExecution.START
    assert execution.exception is None
    assert execution.traceback is None
    assert execution.finished is None
