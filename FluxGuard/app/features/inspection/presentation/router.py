from fastapi import APIRouter, Depends, Header, Response, status
from app.core.domain.value_objects import IpAddress
from app.features.inspection.application import (
    InspectRequestCommand,
    InspectRequestUseCase,
)
from app.features.inspection.domain import InspectDecision
from app.features.inspection.presentation.dependencies import (
    get_inspect_request_use_case,
)

router = APIRouter()

_DECISION_STATUS_MAP = {
    InspectDecision.ALLOW: status.HTTP_200_OK,
    InspectDecision.BLOCK: status.HTTP_403_FORBIDDEN,
    InspectDecision.RATE_LIMIT: status.HTTP_429_TOO_MANY_REQUESTS,
}


@router.get("/inspect")
async def inspect_request(
    x_fluxguard_key: str = Header(..., alias="X-FluxGuard-Key"),
    x_real_ip: str = Header(..., alias="X-Real-IP"),
    x_original_uri: str = Header("/", alias="X-Original-URI"),
    x_original_method: str = Header("GET", alias="X-Original-Method"),
    use_case: InspectRequestUseCase = Depends(get_inspect_request_use_case),
) -> Response:
    client_ip = IpAddress(x_real_ip)
    result = await use_case.execute(
        InspectRequestCommand(
            api_key=x_fluxguard_key,
            client_ip=client_ip.value,
            path=x_original_uri,
            method=x_original_method,
        )
    )

    headers: dict[str, str] = {"X-FluxGuard-Decision": result.decision.value}
    if result.remaining is not None:
        headers["X-RateLimit-Remaining"] = str(result.remaining)
    if result.retry_after_seconds is not None and result.retry_after_seconds > 0:
        headers["Retry-After"] = str(result.retry_after_seconds)

    return Response(
        status_code=_DECISION_STATUS_MAP[result.decision],
        headers=headers,
    )
