"""Single-process entry point for the free Render web service."""

import os
from threading import Thread

import uvicorn
from alembic import command
from alembic.config import Config
from sqlalchemy.engine import make_url


def main() -> None:
    # Standalone deployments use PostgreSQL jobs and bundled mentor passages.
    os.environ.setdefault("REDIS_URL", "")
    os.environ.setdefault("QDRANT_URL", "")
    url = make_url(os.environ["DATABASE_URL"])
    os.environ["DATABASE_URL"] = url.set(drivername="postgresql+psycopg").render_as_string(
        hide_password=False
    )
    from apps.api.app.main import create_app
    from apps.api.app.worker import main as run_worker

    command.upgrade(Config("alembic.ini"), "head")
    app = create_app(serve_dashboard=True)
    Thread(target=run_worker, daemon=True, name="review-worker").start()
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "10000")))


if __name__ == "__main__":
    main()
