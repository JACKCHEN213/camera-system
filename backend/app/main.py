from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.app.api import routers
from backend.app.core.config import PROJECT_DIR, load_modules, load_settings
from backend.app.services.repository import InMemoryRepository
from backend.app.services.video import MotionDetectionService, StoragePolicyService, VideoStreamService


def create_app() -> FastAPI:
    settings = load_settings()
    app = FastAPI(title=settings.app_name, version="0.1.0", openapi_url="/api/openapi.json", docs_url="/api/docs")
    app.state.settings = settings
    app.state.modules = load_modules()
    app.state.repo = InMemoryRepository()
    app.state.video_service = VideoStreamService(settings)
    app.state.motion_service = MotionDetectionService()
    app.state.storage_policy = StoragePolicyService(settings)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    for router in routers:
        app.include_router(router, prefix="/api")

    frontend_dir = PROJECT_DIR / "frontend"
    assets_dir = frontend_dir / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    def frontend_file(filename: str):
        path = frontend_dir / filename
        if path.exists():
            return FileResponse(path)
        return {"message": settings.app_name}

    @app.get("/", include_in_schema=False)
    def root():
        return frontend_file("login.html")

    @app.get("/login", include_in_schema=False)
    def login_page():
        return frontend_file("login.html")

    @app.get("/app", include_in_schema=False)
    def app_page():
        return frontend_file("index.html")

    @app.get("/{path:path}", include_in_schema=False)
    def spa_fallback(path: str):
        candidate = frontend_dir / path
        if candidate.exists() and candidate.is_file():
            return FileResponse(candidate)
        login_path = frontend_dir / "login.html"
        return FileResponse(login_path) if login_path.exists() else {"message": "not found"}

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8000, reload=True)
