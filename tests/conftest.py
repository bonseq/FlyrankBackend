import asyncio
import importlib.util
import os
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def client():
    """Cargar un módulo nuevo por prueba: memoria e identificadores aislados."""
    path = ROOT / os.environ.get("TASK_API_MODULE", "main.py")
    spec = importlib.util.spec_from_file_location("tested_app", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    def request(method, path, **kwargs):
        async def send():
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=module.app), base_url="http://test"
            ) as session:
                return await session.request(method, path, **kwargs)
        return asyncio.run(send())

    return request
