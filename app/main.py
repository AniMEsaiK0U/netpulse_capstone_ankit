from fastapi import FastAPI

from app.repositories.device_repository import InMemoryDeviceRepository
from app.routes.devices import router as devices_router
from app.services.device_service import DeviceService


def create_app(repository: InMemoryDeviceRepository | None = None) -> FastAPI:
    app = FastAPI(title="NetPulse Device API", version="1.0.0")
    shared_repository = repository or InMemoryDeviceRepository()
    app.state.device_service = DeviceService(shared_repository)
    app.include_router(devices_router)

    @app.get("/health", response_model=dict[str, str])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()