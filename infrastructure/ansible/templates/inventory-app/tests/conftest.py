import pytest
from app import create_app
from app.extensions import db as _db


@pytest.fixture(scope="session")
def app():
    """Create a test app with an in-memory SQLite DB."""
    test_config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
    }

    app = create_app(test_config=test_config)

    with app.app_context():
        _db.create_all()
        yield app
        _db.drop_all()


@pytest.fixture(scope="function")
def client(app):
    """Flask test client, resets DB between tests."""
    with app.app_context():
        _db.session.remove()
        # Clear all tables between tests
        for table in reversed(_db.metadata.sorted_tables):
            _db.session.execute(table.delete())
        _db.session.commit()

    return app.test_client()


@pytest.fixture(scope="function")
def sample_movies(client):
    """Seed two movies and return their response dicts."""
    movies = []
    for title, desc in [
        ("Inception", "A thief who enters dreams"),
        ("Interstellar", "A journey through space and time"),
    ]:
        r = client.post("/api/movies", json={"title": title, "description": desc})
        movies.append(r.get_json())
    return movies
