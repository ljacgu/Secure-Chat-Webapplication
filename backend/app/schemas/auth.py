from datetime import datetime

from pydantic import BaseModel

class UserResponse(BaseModel):
    id: int
    oidc_sub: str
    email: str | None
    created_at: datetime

    model_config = {'from_attributes': True}