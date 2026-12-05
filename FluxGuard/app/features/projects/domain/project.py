from dataclasses import dataclass
from uuid import UUID
from app.core.domain.value_objects import ProjectId,UserId
from app.core.domain.base import Entity
from app.core.domain.exceptions import InvalidValueObjectError
from datetime import datetime,UTC

@dataclass(slots=True,kw_only=True)
class Project(Entity[ProjectId]):
    id : ProjectId
    user_id : UserId
    name : str
    api_key : str
    is_active : bool
    created_at : datetime
    updated_at : datetime

    def __post_init__(self) -> None:
        self._validate()
    
    def _validate(self)  -> None:
        if not self.name.strip():
            raise InvalidValueObjectError("Name is None")
        if len(self.name.strip()) > 100:
            raise InvalidValueObjectError("Must length name")
        if not self.api_key.strip() or not self.api_key.startswith("fg_live"):
            raise InvalidValueObjectError("Api Key is None")
        
    def update(self,name : str) -> None:
        self.name = name
        self.updated_at = datetime.now(tz=UTC)
        self._validate()
    
    def rotate_api_key(self,new_api_key : str) -> None:
        self.api_key = new_api_key
        self.updated_at = datetime.now(tz=UTC)
        self._validate()
    
    def activate(self):
        self.is_active = True
    
    def deactive(self):
        self.is_active = False




