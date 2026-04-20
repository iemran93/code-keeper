from sqlalchemy.exc import NoResultFound

from app.extensions import db
from app.movies.model import Movie


def get_all_movies() -> list[dict]:
    return [movie.to_dict() for movie in Movie.query.all()]


def get_movies_by_title(title: str) -> list[dict]:
    return [movie.to_dict() for movie in Movie.query.filter_by(title=title).all()]


def get_movie_by_id(movie_id: int) -> dict | None:
    movie = Movie.query.get(movie_id)
    return movie.to_dict() if movie else None


def create_movie(title: str, description: str) -> dict:
    movie = Movie(title=title, description=description)
    db.session.add(movie)
    db.session.commit()
    return movie.to_dict()


def update_movie(movie_id: int, title: str, description: str) -> dict | None:
    movie = Movie.query.get(movie_id)
    if movie is None:
        return None
    movie.title = title
    movie.description = description
    db.session.commit()
    return movie.to_dict()


def delete_movie(movie_id: int) -> bool:
    movie = Movie.query.get(movie_id)
    if movie is None:
        return False
    db.session.delete(movie)
    db.session.commit()
    return True


def delete_all_movies() -> None:
    Movie.query.delete()
    db.session.commit()
