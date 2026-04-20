from app.extensions import db


class Movie(db.Model):
    __tablename__ = "movies"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False, unique=True)
    description = db.Column(db.String(500), nullable=False)

    def __repr__(self):
        return f"<Movie {self.title!r}>"

    def to_dict(self):
        return {"id": self.id, "title": self.title, "description": self.description}
