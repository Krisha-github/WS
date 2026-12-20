import os
import sys
from pathlib import Path

# Ensure LOCAL_DEV=1 is set BEFORE importing handler
os.environ.setdefault("LOCAL_DEV", "1")

# Optional: load backend/.env (or backend/.env.txt fallback) if python-dotenv is installed
try:
    from dotenv import load_dotenv
    _env_file = Path(__file__).resolve().parent / ".env"
    if not _env_file.exists():
        _env_file = Path(__file__).resolve().parent / ".env.txt"
    if _env_file.exists():
        load_dotenv(_env_file)
except ImportError:
    pass

# Ensure backend/ is on sys.path when run from repo root or backend/
BACKEND_DIR = str(Path(__file__).resolve().parent)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from handler import lambda_handler

app = FastAPI(title="Warm Share Local Dev Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("ALLOWED_ORIGIN", "*")],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.api_route(
    "/{full_path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
)
async def proxy_to_lambda(full_path: str, request: Request) -> Response:
    raw_body = await request.body()
    body_str = raw_body.decode("utf-8") if raw_body else None

    event = {
        "httpMethod": request.method,
        "path": f"/{full_path}" if full_path else "/",
        "headers": dict(request.headers),
        "queryStringParameters": dict(request.query_params) or None,
        "body": body_str,
    }

    result = lambda_handler(event, None)

    status_code = int(result.get("statusCode", 200))
    headers = {
        k: v
        for k, v in (result.get("headers") or {}).items()
        if not k.lower().startswith("access-control-")
    }
    body = result.get("body", "")

    return Response(content=body, status_code=status_code, headers=headers)


if __name__ == "__main__":
    uvicorn.run(
        "local_server:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        reload=True,
        reload_excludes=["*.json", "*.tmp"],
    )
