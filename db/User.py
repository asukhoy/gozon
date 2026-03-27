from sqlalchemy import UUID, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.ext.declarative import declarative_base
import uuid
from .session_maker import Base



class User(Base):
    __tablename__ = 'users'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True,
                       default=uuid.uuid4)
    amount: Mapped[int] = mapped_column(Integer, default=0)

    order = relationship('Order', back_populates='user')