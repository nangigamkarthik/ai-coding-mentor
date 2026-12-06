import os
import sys
from pathlib import Path
import httpx
import pytest

# Ensure SQLAlchemy runs in pure-Python mode if C-extension DLLs are blocked by policy
os.environ.setdefault("DISABLE_SQLALCHEMY_CEXT", "1")

# Add project root to sys.path
root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from apps.api.app.main import app  # noqa: E402


@pytest.fixture
async def api_client():
    """In-process async ASGI test client (avoids socketpair issues in sandboxes)."""
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
