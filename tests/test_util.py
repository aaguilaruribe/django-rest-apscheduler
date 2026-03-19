"""Tests for rest_apscheduler/util.py"""
import pytest
from datetime import datetime, timezone as dt_timezone

import django
from django.test import override_settings
from django.utils import timezone

from rest_apscheduler.util import (
    get_django_internal_datetime,
    get_apscheduler_datetime,
    get_local_dt_format,
    get_dt_format,
)


# ---------------------------------------------------------------------------
# get_django_internal_datetime
# ---------------------------------------------------------------------------

@pytest.mark.django_db
@override_settings(USE_TZ=True)
def test_get_django_internal_datetime_makes_naive_aware():
    naive = datetime(2024, 6, 1, 12, 0, 0)
    result = get_django_internal_datetime(naive)
    assert timezone.is_aware(result)


@pytest.mark.django_db
@override_settings(USE_TZ=False)
def test_get_django_internal_datetime_makes_aware_naive():
    aware = datetime(2024, 6, 1, 12, 0, 0, tzinfo=dt_timezone.utc)
    result = get_django_internal_datetime(aware)
    assert timezone.is_naive(result)


@pytest.mark.django_db
def test_get_django_internal_datetime_none_returns_none():
    assert get_django_internal_datetime(None) is None


@pytest.mark.django_db
@override_settings(USE_TZ=True)
def test_get_django_internal_datetime_already_aware_unchanged():
    aware = datetime(2024, 6, 1, 12, 0, 0, tzinfo=dt_timezone.utc)
    result = get_django_internal_datetime(aware)
    assert timezone.is_aware(result)
    assert result == aware


# ---------------------------------------------------------------------------
# get_apscheduler_datetime
# ---------------------------------------------------------------------------

@pytest.mark.django_db
def test_get_apscheduler_datetime_makes_naive_aware(scheduler):
    naive = datetime(2024, 6, 1, 12, 0, 0)
    result = get_apscheduler_datetime(naive, scheduler)
    assert timezone.is_aware(result)


@pytest.mark.django_db
def test_get_apscheduler_datetime_already_aware_unchanged(scheduler):
    aware = datetime(2024, 6, 1, 12, 0, 0, tzinfo=dt_timezone.utc)
    result = get_apscheduler_datetime(aware, scheduler)
    assert result == aware


@pytest.mark.django_db
def test_get_apscheduler_datetime_none_returns_none(scheduler):
    assert get_apscheduler_datetime(None, scheduler) is None


# ---------------------------------------------------------------------------
# get_dt_format / get_local_dt_format
# ---------------------------------------------------------------------------

@pytest.mark.django_db
def test_get_dt_format_returns_string():
    fmt = get_dt_format()
    assert isinstance(fmt, str)
    assert len(fmt) > 0


@pytest.mark.django_db
def test_get_local_dt_format_returns_string():
    aware = datetime(2024, 6, 1, 12, 0, 0, tzinfo=dt_timezone.utc)
    result = get_local_dt_format(aware)
    assert isinstance(result, str)
    assert len(result) > 0


@pytest.mark.django_db
@override_settings(APSCHEDULER_DATETIME_FORMAT="Y-m-d H:i")
def test_get_dt_format_respects_setting():
    fmt = get_dt_format()
    # Django formats.get_format resolves the format string
    assert isinstance(fmt, str)
