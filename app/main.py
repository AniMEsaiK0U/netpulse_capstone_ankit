from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.db.database import Base, engine
from app.db import models as _orm_models
from app.repositories.contracts import DeviceRepository
from app.routes.devices import router as devices_router
from app.dependencies import get_device_service
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(bind=engine)
    yield


def create_app(repository: DeviceRepository | None = None) -> FastAPI:
    app = FastAPI(
        title="NetPulse Device API", version="1.0.0", lifespan=lifespan
    )
    if repository is not None:
        app.dependency_overrides[get_device_service] = lambda: DeviceService(
            repository
        )
    app.include_router(devices_router)

    @app.exception_handler(DeviceAlreadyExistsError)
    async def device_already_exists_handler(
        request: Request, error: DeviceAlreadyExistsError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=409,
            content={"detail": f"Device '{error.args[0]}' already exists."},
        )

    @app.exception_handler(DeviceNotFoundError)
    async def device_not_found_handler(
        request: Request, error: DeviceNotFoundError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content={"detail": f"Device '{error.args[0]}' not found."},
        )

    @app.get("/health", response_model=dict[str, str])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()