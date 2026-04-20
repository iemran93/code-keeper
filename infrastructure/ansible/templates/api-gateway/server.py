from dotenv import load_dotenv
load_dotenv()

from app import create_app
from waitress import serve

import os

APP_PORT = os.getenv("GATEWAY_PORT")

app = create_app()
serve(app, listen=f"*:{APP_PORT}")
