"""Módulo tests/conftest."""

from __future__ import annotations

from typing import Any

import pytest
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


@pytest.fixture
def api_client() -> Any:
    """Cliente API para testes (DRF APIClient)."""
    from django.contrib.auth.models import User

    client = APIClient()
    client.force_authenticate(user=User(username="testuser"))
    return client
