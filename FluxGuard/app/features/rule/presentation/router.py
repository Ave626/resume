from uuid import UUID
from fastapi import APIRouter, Depends, status
from app.core.domain.value_objects import ProjectId, RuleId, UserId
from app.features.auth.domain import User
from app.features.auth.presentation.dependencies import get_current_user
from app.features.rule.application.use_cases import (
    CreateRuleCommand,
    CreateRuleUseCase,
    DeleteRuleCommand,
    DeleteRuleUseCase,
    GetProjectRulesCommand,
    GetProjectRulesUseCase,
    UpdateRuleCommand,
    UpdateRuleUseCase,
)
from app.features.rule.presentation.dependencies import (
    get_create_rule_use_case,
    get_delete_rule_use_case,
    get_project_rules_use_case,
    get_update_rule_use_case,
)
from app.features.rule.presentation.schemas import RuleResponse, RuleUpsertRequest

router = APIRouter(prefix="/projects/{project_id}/rules")


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=RuleResponse,
)
async def create_rule(
    project_id: UUID,
    body: RuleUpsertRequest,
    current_user: User = Depends(get_current_user),
    use_case: CreateRuleUseCase = Depends(get_create_rule_use_case),
) -> RuleResponse:
    rule = await use_case.execute(
        CreateRuleCommand(
            project_id=ProjectId(project_id),
            user_id=UserId(current_user.id),
            path_pattern=body.path_pattern,
            method=body.method,
            action=body.action,
            limit=body.limit,
            window_seconds=body.window_seconds,
            priority=body.priority,
            is_active=body.is_active,
        )
    )
    return RuleResponse.model_validate(rule)


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=list[RuleResponse],
)
async def get_rules(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    use_case: GetProjectRulesUseCase = Depends(get_project_rules_use_case),
) -> list[RuleResponse]:
    rules = await use_case.execute(
        GetProjectRulesCommand(
            project_id=ProjectId(project_id),
            user_id=UserId(current_user.id),
        )
    )
    return [RuleResponse.model_validate(r) for r in rules]


@router.put(
    "/{rule_id}",
    status_code=status.HTTP_200_OK,
    response_model=RuleResponse,
)
async def update_rule(
    project_id: UUID,
    rule_id: UUID,
    body: RuleUpsertRequest,
    current_user: User = Depends(get_current_user),
    use_case: UpdateRuleUseCase = Depends(get_update_rule_use_case),
) -> RuleResponse:
    rule = await use_case.execute(
        UpdateRuleCommand(
            project_id=ProjectId(project_id),
            rule_id=RuleId(rule_id),
            user_id=UserId(current_user.id),
            path_pattern=body.path_pattern,
            method=body.method,
            action=body.action,
            limit=body.limit,
            window_seconds=body.window_seconds,
            priority=body.priority,
            is_active=body.is_active,
        )
    )
    return RuleResponse.model_validate(rule)


@router.delete(
    "/{rule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_rule(
    project_id: UUID,
    rule_id: UUID,
    current_user: User = Depends(get_current_user),
    use_case: DeleteRuleUseCase = Depends(get_delete_rule_use_case),
) -> None:
    await use_case.execute(
        DeleteRuleCommand(
            project_id=ProjectId(project_id),
            rule_id=RuleId(rule_id),
            user_id=UserId(current_user.id),
        )
    )
