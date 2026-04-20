from dotenv import load_dotenv
load_dotenv()

from app.consume_queue import consume_and_store_order
from app.orders import Base

from sqlalchemy import create_engine

import os


if __name__ == "__main__":

    DB_USER=os.getenv("BILL_DB_USER")
    DB_PASSWORD=os.getenv("BILL_DB_PASSWORD")
    DB_NAME=os.getenv("BILL_DB_NAME")
    DB_HOST=os.getenv("BILL_DB_HOST")

    DB_URI=f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:5432/{DB_NAME}"
    
    engine = create_engine(DB_URI)
    Base.metadata.create_all(engine)

    consume_and_store_order(engine)
