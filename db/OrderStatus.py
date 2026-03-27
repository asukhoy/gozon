from enum import Enum


class OrderStatus(str, Enum):
    NEW = 'new'
    FINISHED = 'finished'
    CANCELLED = 'cancelled'