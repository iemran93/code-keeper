"""Integration tests for /api/movies routes."""


class TestListMovies:
    def test_empty_returns_empty_list(self, client):
        r = client.get("/api/movies")
        assert r.status_code == 200
        assert r.get_json() == []

    def test_returns_all_movies(self, client, sample_movies):
        r = client.get("/api/movies")
        assert r.status_code == 200
        assert len(r.get_json()) == 2

    def test_filter_by_title(self, client, sample_movies):
        r = client.get("/api/movies?title=Inception")
        data = r.get_json()
        assert r.status_code == 200
        assert len(data) == 1
        assert data[0]["title"] == "Inception"

    def test_filter_by_nonexistent_title(self, client):
        r = client.get("/api/movies?title=Ghost")
        assert r.status_code == 200
        assert r.get_json() == []


class TestAddMovie:
    def test_create_movie(self, client):
        r = client.post(
            "/api/movies",
            json={"title": "The Matrix", "description": "Reality is a simulation"},
        )
        data = r.get_json()
        assert r.status_code == 201
        assert data["title"] == "The Matrix"
        assert "id" in data

    def test_missing_title_returns_400(self, client):
        r = client.post("/api/movies", json={"description": "No title here"})
        assert r.status_code == 400
        assert "error" in r.get_json()

    def test_missing_description_returns_400(self, client):
        r = client.post("/api/movies", json={"title": "No desc"})
        assert r.status_code == 400

    def test_empty_body_returns_400(self, client):
        r = client.post("/api/movies", json={})
        assert r.status_code == 400

    def test_whitespace_only_fields_returns_400(self, client):
        r = client.post("/api/movies", json={"title": "  ", "description": "  "})
        assert r.status_code == 400


class TestGetMovie:
    def test_get_existing_movie(self, client, sample_movies):
        movie_id = sample_movies[0]["id"]
        r = client.get(f"/api/movies/{movie_id}")
        assert r.status_code == 200
        assert r.get_json()["id"] == movie_id

    def test_get_nonexistent_movie_returns_404(self, client):
        r = client.get("/api/movies/9999")
        assert r.status_code == 404
        assert "error" in r.get_json()


class TestUpdateMovie:
    def test_update_movie(self, client, sample_movies):
        movie_id = sample_movies[0]["id"]
        r = client.put(
            f"/api/movies/{movie_id}",
            json={"title": "Inception Updated", "description": "New description"},
        )
        data = r.get_json()
        assert r.status_code == 200
        assert data["title"] == "Inception Updated"
        assert data["id"] == movie_id

    def test_update_nonexistent_movie_returns_404(self, client):
        r = client.put(
            "/api/movies/9999",
            json={"title": "Ghost", "description": "Doesn't exist"},
        )
        assert r.status_code == 404

    def test_update_with_missing_fields_returns_400(self, client, sample_movies):
        movie_id = sample_movies[0]["id"]
        r = client.put(f"/api/movies/{movie_id}", json={"title": "Only title"})
        assert r.status_code == 400


class TestDeleteMovie:
    def test_delete_existing_movie(self, client, sample_movies):
        movie_id = sample_movies[0]["id"]
        r = client.delete(f"/api/movies/{movie_id}")
        assert r.status_code == 204

        # Verify it's gone
        r = client.get(f"/api/movies/{movie_id}")
        assert r.status_code == 404

    def test_delete_nonexistent_movie_returns_404(self, client):
        r = client.delete("/api/movies/9999")
        assert r.status_code == 404


class TestDeleteAllMovies:
    def test_delete_all_movies(self, client, sample_movies):
        r = client.delete("/api/movies")
        assert r.status_code == 204

        r = client.get("/api/movies")
        assert r.get_json() == []

    def test_delete_all_when_empty(self, client):
        r = client.delete("/api/movies")
        assert r.status_code == 204
