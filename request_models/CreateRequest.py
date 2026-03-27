from pydantic import BaseModel
import uuid

class CreateRequest(BaseModel):
    user_id: uuid.UUID
    amount: int
    description: str