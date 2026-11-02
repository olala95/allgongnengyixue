"""Safe probes: live is process-only, ready never claims unbuilt dependencies are usable."""
from fastapi import APIRouter, Request
from nutrition_agent.errors import AppError
router = APIRouter(tags=["m00-system"])

@router.get("/health/live", summary="Process liveness only")
def live(request: Request) -> dict[str, str]:
    s = request.app.state.settings
    return {"status": "alive", "service": s.service_name, "build": s.build_version}

@router.get("/health/ready", summary="Fail-closed readiness until auth/worker are implemented")
def ready(request: Request) -> None:
    # DEV-03 only wires local DB; complete service also needs M01 auth and M00 Worker.
    # Even a healthy database must NOT let this incomplete app pass full readiness.
    raise AppError(code="DEPENDENCY_NOT_WIRED", status_code=503,
                   public_message="工程底座尚未完成就绪验收", retryable=False)

@router.get("/meta/build", summary="Non-secret build metadata")
def build(request: Request) -> dict[str, str]:
    s = request.app.state.settings
    return {"service": s.service_name, "build": s.build_version,
            "environment": s.environment, "implementation": "M00-DEV-03"}
