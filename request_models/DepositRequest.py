from pydantic import BaseModel
import uuid

class DepositRequest(BaseModel):
    user_id: uuid.UUID
    amount: int