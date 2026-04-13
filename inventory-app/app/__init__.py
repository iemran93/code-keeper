from flask import Flask

from app.config import get_config
from app.extensions import db
from app.movies import movies_bp

SEED_DATA = [
    {"title": "Inception", "description": "A thief who enters dreams"},
    {"title": "Interstellar", "description": "A journey through space and time"},
    {
        "title": "The Matrix",
        "description": "A hacker discovers reality is a simulation",
    },
]


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(get_config())

    if test_config:
        app.config.update(test_config)

    # Initialize extensions
    db.init_app(app)

    # Register blueprints
    app.register_blueprint(movies_bp)

    # Create tables and seed
    with app.app_context():
        # db.drop_all() # apply seed data when app run
        db.create_all()
        if not test_config:
            _seed_database()

    return app


def _seed_database():
    from app.movies.model import Movie

    if not Movie.query.first():
        db.session.bulk_insert_mappings(Movie, SEED_DATA)
        db.session.commit()
        print("Database seeded successfully.")
