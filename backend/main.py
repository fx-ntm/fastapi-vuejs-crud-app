import os

from auth.auth import router as auth_router
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from routers.elements import elements_router

app = FastAPI()


@app.middleware("http")
async def check_origin(request: Request, call_next):
    if request.url.path.startswith("/api/") and request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        allowed = os.environ.get(
            "AUTH_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if request.headers.get("origin") not in {origin.strip() for origin in allowed}:
            return JSONResponse(status_code=403, content={"detail": "Invalid request origin"})
    response = await call_next(request)
    if request.url.path.startswith("/api/auth/"):
        response.headers["Cache-Control"] = "no-store"
    return response


app.include_router(auth_router)
app.include_router(elements_router)


@app.get("/")
def read_root():
    return {"Hello": "World"}