from sqlalchemy import UUID, Boolean, ForeignKey, Text, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import uuid
from .OrderStatus import OrderStatus
import json
from .session_maker import Base


class Outbox(Base):
    __tablename__ = 'outbox'
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True,
                                          default=uuid.uuid4, nullable=False)
    order_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True),
                                                ForeignKey('orders.id'),
                                                nullable=False)
    status: Mapped[OrderStatus] = mapped_column(Enum(OrderStatus),
                                              nullable=False)
    event_data: Mapped[str] = mapped_column(Text, nullable=False)
    sent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    order = relationship('Order', back_populates='outbox')

    @property
    def data(self):
        return json.loads(str(self.event_data))

    @data.setter
    def data(self, value):
        serializable_value = {
            str(k) if isinstance(k, uuid.UUID) else k:
                str(v) if isinstance(v, uuid.UUID) else v
            for k, v in value.items()
        }
        self.event_data = json.dumps(serializable_value)
