"""Pytest configuration and SQLite test database fixtures."""

import os
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Force SQLite before importing database/main so .env's Postgres URL is not used
os.environ["DATABASE_URL"] = "sqlite:///./test_bootstrap.db"

import recipe_mgmt.database as db_module
import recipe_mgmt.main as main_module
from recipe_mgmt.database import Base, get_db
from recipe_mgmt.main import app


@pytest.fixture(scope="function")
def test_db(tmp_path: Path, monkeypatch):
    """Create a fresh SQLite database file per test and yield a SQLAlchemy session."""
    db_file = tmp_path / "test_recipes.db"
    sqlite_url = f"sqlite:///{db_file}"

    engine = create_engine(
        sqlite_url,
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    # Ensure module-level engine / session references use the test SQLite DB
    monkeypatch.setattr(db_module, "engine", engine)
    monkeypatch.setattr(db_module, "SESSION_LOCAL", TestingSessionLocal)
    monkeypatch.setattr(main_module, "engine", engine)

    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture(scope="function")
def client(test_db, tmp_path: Path, monkeypatch):
    """Return a FastAPI TestClient using the SQLite test database session."""
    static_dir = tmp_path / "static"
    static_dir.mkdir(parents=True, exist_ok=True)
    (static_dir / "index.html").write_text(
        "<html><body>Recipe UI</body></html>", encoding="utf-8"
    )
    (static_dir / "favicon.ico").write_bytes(b"")

    monkeypatch.setattr(main_module, "STATIC_DIR", static_dir)
    for route in app.routes:
        if getattr(route, "name", None) == "static":
            route.app.directory = static_dir

    def _get_test_db():
        try:
            yield test_db
        finally:
            pass

    app.dependency_overrides[get_db] = _get_test_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def sample_recipe_payload() -> dict:
    """Sample payload matching RecipeCreateSchema."""
    return {
        "name": "Gluten-Free Pancakes",
        "recipe_ingredients": [
            {
                "ingredient": {
                    "name": "unbleached all-purpose flour",
                    "dietary_tags": ["GLUTEN_FREE", "NUT_FREE"],
                },
                "quantity": 1.5,
                "unit": "cups",
            }
        ],
        "instructions": [
            {
                "description": "Mix ingredients until smooth.",
                "equipment": ["bowl", "whisk"],
                "prep_time": 10,
                "include_in_prep_time": True,
            }
        ],
    }
