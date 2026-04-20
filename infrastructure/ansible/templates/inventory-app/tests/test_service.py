"""Unit tests for the service layer (direct function calls, no HTTP)."""

from app.movies import service


class TestGetAllMovies:
    def test_empty_db(self, client, app):
        with app.app_context():
            assert service.get_all_movies() == []

    def test_returns_all(self, client, app, sample_movies):
        with app.app_context():
            movies = service.get_all_movies()
            assert len(movies) == 2


class TestGetMoviesByTitle:
    def test_exact_title_match(self, client, app, sample_movies):
        with app.app_context():
            results = service.get_movies_by_title("Inception")
            assert len(results) == 1
            assert results[0]["title"] == "Inception"

    def test_no_match_returns_empty(self, client, app):
        with app.app_context():
            assert service.get_movies_by_title("NonExistent") == []


class TestGetMovieById:
    def test_existing_id(self, client, app, sample_movies):
        movie_id = sample_movies[0]["id"]
        with app.app_context():
            movie = service.get_movie_by_id(movie_id)
            assert movie is not None
            assert movie["id"] == movie_id

    def test_nonexistent_id_returns_none(self, client, app):
        with app.app_context():
            assert service.get_movie_by_id(9999) is None


class TestCreateMovie:
    def test_creates_and_returns_dict(self, client, app):
        with app.app_context():
            movie = service.create_movie("Dune", "A desert planet saga")
            assert movie["title"] == "Dune"
            assert movie["description"] == "A desert planet saga"
            assert "id" in movie


class TestUpdateMovie:
    def test_updates_fields(self, client, app, sample_movies):
        movie_id = sample_movies[0]["id"]
        with app.app_context():
            updated = service.update_movie(movie_id, "New Title", "New Desc")
            assert updated["title"] == "New Title"
            assert updated["description"] == "New Desc"

    def test_nonexistent_returns_none(self, client, app):
        with app.app_context():
            assert service.update_movie(9999, "X", "Y") is None


class TestDeleteMovie:
    def test_deletes_existing(self, client, app, sample_movies):
        movie_id = sample_movies[0]["id"]
        with app.app_context():
            assert service.delete_movie(movie_id) is True
            assert service.get_movie_by_id(movie_id) is None

    def test_nonexistent_returns_false(self, client, app):
        with app.app_context():
            assert service.delete_movie(9999) is False


class TestDeleteAllMovies:
    def test_clears_all(self, client, app, sample_movies):
        with app.app_context():
            service.delete_all_movies()
            assert service.get_all_movies() == []
