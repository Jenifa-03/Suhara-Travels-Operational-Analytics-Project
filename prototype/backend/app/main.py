import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from .api.routes import router
from .config import settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
app = FastAPI(title="Suhara Decision Intelligence API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=settings.CORS_ORIGINS, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])
app.include_router(router)

@app.exception_handler(Exception)
async def unhandled(_: Request, exc: Exception):
    logging.getLogger("suhara").error("Unhandled %s", type(exc).__name__)  # never log payloads
    return JSONResponse({"detail": "Internal error while preparing analytics."}, status_code=500)
