import pytest
from django.conf import settings


@pytest.fixture(autouse=True)
def enable_db_access(db):
    settings.DATABASES["default"] = settings.DATABASES["default"]
    yield
