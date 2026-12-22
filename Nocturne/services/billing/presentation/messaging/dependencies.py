from services.billing.application.use_cases.charge_wallet import ChargeWalletUseCase
from services.billing.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork
from services.billing.infrastructure.db.session import session_factory
from services.billing.application.unit_of_work import UnitOfWork
from services.billing.application.use_cases.top_up_wallet import TopUpWalletCommand,TopUpWalletUseCase
from faststream import Depends

def get_uow() -> UnitOfWork:
    return SqlAlchemyUnitOfWork(session_factory)

def get_charge_wallet_use_case(
    uow: UnitOfWork = Depends(get_uow,cast=False),
) -> ChargeWalletUseCase:
    return ChargeWalletUseCase(uow)

def get_top_up_wallet_use_case(uow : UnitOfWork = Depends(get_uow, cast=False)) -> TopUpWalletUseCase:
    return TopUpWalletUseCase(uow)