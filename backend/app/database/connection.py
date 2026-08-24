import os

from dotenv import load_dotenv
from sqlalchemy import create_engine

# Load variables from .env
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(
    DATABASE_URL,
    echo=False
)