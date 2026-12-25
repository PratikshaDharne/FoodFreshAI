import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

DATABASE_URL = os.getenv("DATABASE_URL", "mysql+pymysql://foodfresh:foodfresh@127.0.0.1:3306/foodfresh")
# Without JWT_SECRET a random key is used and sign-ins end when the API restarts.
JWT_SECRET = os.getenv("JWT_SECRET") or secrets.token_hex(32)
TOKEN_HOURS = int(os.getenv("TOKEN_HOURS", "72"))
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
MAX_UPLOAD_BYTES = 8 * 1024 * 1024
