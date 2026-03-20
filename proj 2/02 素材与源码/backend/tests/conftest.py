from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from app.api.deps import CurrentUser, get_current_user
from app.db.mysql import get_db
from app.main import app
from app.models.user import UserRole


class FakeDB:
    def execute(self, _query):
        return 1

    def close(self):
        return None


def override_get_db() -> Generator[FakeDB, None, None]:
    yield FakeDB()


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def client_caregiver() -> Generator[TestClient, None, None]:
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: CurrentUser(
        id=2, username="caregiver_demo", role=UserRole.CAREGIVER
    )
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def client_patient() -> Generator[TestClient, None, None]:
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: CurrentUser(
        id=1, username="patient_demo", role=UserRole.PATIENT
    )
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
