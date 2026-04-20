from flask import Blueprint, jsonify, request

from app.movies import service

movies_bp = Blueprint("movies", __name__, url_prefix="/api/movies")


@movies_bp.get("")
def list_movies():
    title = request.args.get("title")
    movies = service.get_movies_by_title(title) if title else service.get_all_movies()
    return jsonify(movies), 200


@movies_bp.post("")
def add_movie():
    data = request.get_json(silent=True) or {}
    title = data.get("title", "").strip()
    description = data.get("description", "").strip()

    if not title or not description:
        return jsonify({"error": "Title and description are required"}), 400

    movie = service.create_movie(title, description)
    return jsonify(movie), 201


@movies_bp.delete("")
def remove_all_movies():
    service.delete_all_movies()
    return "", 204


@movies_bp.get("/<int:movie_id>")
def get_movie(movie_id):
    movie = service.get_movie_by_id(movie_id)
    if movie is None:
        return jsonify({"error": "Movie not found"}), 404
    return jsonify(movie), 200


@movies_bp.put("/<int:movie_id>")
def edit_movie(movie_id):
    data = request.get_json(silent=True) or {}
    title = data.get("title", "").strip()
    description = data.get("description", "").strip()

    if not title or not description:
        return jsonify({"error": "Title and description are required"}), 400

    movie = service.update_movie(movie_id, title, description)
    if movie is None:
        return jsonify({"error": "Movie not found"}), 404
    return jsonify(movie), 200


@movies_bp.delete("/<int:movie_id>")
def remove_movie(movie_id):
    deleted = service.delete_movie(movie_id)
    if not deleted:
        return jsonify({"error": "Movie not found"}), 404
    return "", 204
