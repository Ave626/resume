from app.core.application.interfaces.unit_of_work import IUnitOfWork
from app.features.projects.application.interfaces import ProjectRepository
from app.features.rule.application.interfaces.rule_repository import RuleRepository


class IRuleUnitOfWork(IUnitOfWork):
    rules: RuleRepository
    projects: ProjectRepository
