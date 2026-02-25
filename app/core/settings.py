from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parents[2]  # app/core/settings.py -> project root


def get_env(name: str, default: str | None = None) -> str:
    val = os.getenv(name, default)
    if val is None:
        raise RuntimeError(f"Missing required env var: {name}")
    return val


DB_PATH = Path(get_env("DB_PATH", str(PROJECT_ROOT / "data" / "db.sqlite")))

JWT_SECRET = get_env("JWT_SECRET")
JWT_EXPIRES_SECONDS = int(get_env("JWT_EXPIRES_SECONDS", "7200"))
JWT_ISSUER = get_env("JWT_ISSUER", "ApolloBackendService")
SERVICE_TOKEN = get_env("SERVICE_TOKEN")
CRED_ENC_KEY = get_env("CRED_ENC_KEY")