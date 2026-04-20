import os

DB_USER=os.getenv("INV_DB_USER")
DB_PASSWORD=os.getenv("INV_DB_PASSWORD")
DB_NAME=os.getenv("INV_DB_NAME")
DB_HOST=os.getenv("INV_DB_HOST")

POSTGRES_URI=f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:5432/{DB_NAME}"

class Config:
    SQLALCHEMY_DATABASE_URI = POSTGRES_URI
    SQLALCHEMY_TRACK_MODIFICATIONS = False


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False


config_by_env = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
}


def get_config():
    env = os.getenv("FLASK_ENV", "development")
    return config_by_env.get(env, DevelopmentConfig)
