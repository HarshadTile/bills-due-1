#!/bin/sh
set -eu
 
# Preflight check when starting the web server so Cloud Run / Jenkins logs show
# one clear line instead of a long traceback if required settings are missing.
case "$*" in
  *uvicorn*)
    python - <<'PY'
import os
import sys
from pathlib import Path
 
from app.core.env_file import app_env, env_file_path, load_env_file
from app.core.security import get_secret_key
 
try:
    env_name = app_env()
    target_file = env_file_path()
    fallback_env = Path("/app/.env")
    if not target_file.exists() and fallback_env.exists() and env_name != "local":
        print(
            f"MPayVision startup notice: APP_ENV={env_name!r} expects {target_file.name}, "
            "but only .env is present in /app; unset APP_ENV or pass variables via Cloud Run.",
            file=sys.stderr,
        )
    load_env_file()
    get_secret_key()
except Exception as exc:
    print(f"MPayVision CANNOT START: {exc}", file=sys.stderr)
    sys.exit(1)
 
if not (os.getenv("DATABASE_URL") or "").strip():
    print(
        "MPayVision startup warning: DATABASE_URL is not set; falling back to local MySQL default.",
        file=sys.stderr,
    )
PY
    ;;
esac
 
exec "$@"