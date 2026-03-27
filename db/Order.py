from sqlalchemy import UUID, Integer, ForeignKey, String, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import uuid
from .OrderStatus import OrderStatus
from .session_maker import Base


class Order(Base):
    __tablename__ = 'orders'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True,
                       default=uuid.uuid4, nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True),
                                            ForeignKey('users.id'), nullable=False)
    amount: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    description: Mapped[str] = mapped_column(String, default='')
    status: Mapped[OrderStatus] = mapped_column(Enum(OrderStatus),
                                                default=OrderStatus.NEW,
                                                nullable=False)

    user = relationship('User', back_populates='order')
    outbox = relationship('Outbox', back_populates='order')
