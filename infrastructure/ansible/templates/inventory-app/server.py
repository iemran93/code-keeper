import os

from dotenv import load_dotenv

load_dotenv()

from app import create_app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("INVENTORY_PORT", 8080))
    app.run(host="0.0.0.0", port=port)
