from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_db
from app.main import app


class DummySession:
    def close(self) -> None:
        return None


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[DummySession, None, None]:
        yield DummySession()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
