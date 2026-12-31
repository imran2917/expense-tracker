"""Thread-safe TTL store for pending chat-triggered expense deletions."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from threading import Lock
from typing import Any


@dataclass(frozen=True)
class PendingDeletion:
    expense_id: int
    title: str
    amount: float
    requested_at: datetime

    def to_dict(self) -> dict[str, Any]:
        return {
            "expense_id": self.expense_id,
            "title": self.title,
            "amount": self.amount,
        }


class PendingDeletionStore:
    """In-memory per-user confirmation store with expiration.

    NOTE: For multi-worker deployments, back this interface with Redis or Postgres.
    """

    def __init__(self, ttl_minutes: int = 5) -> None:
        self._ttl = timedelta(minutes=ttl_minutes)
        self._items: dict[int, PendingDeletion] = {}
        self._lock = Lock()

    def set(self, user_id: int, pending: PendingDeletion) -> None:
        with self._lock:
            self._items[user_id] = pending

    def get(self, user_id: int, now: datetime) -> PendingDeletion | None:
        with self._lock:
            pending = self._items.get(user_id)
            if not pending:
                return None
            if now - pending.requested_at > self._ttl:
                self._items.pop(user_id, None)
                return None
            return pending

    def pop(self, user_id: int, now: datetime) -> tuple[PendingDeletion | None, bool]:
        """Pop pending deletion; returns (item, expired)."""
        with self._lock:
            pending = self._items.pop(user_id, None)
            if not pending:
                return None, False
            if now - pending.requested_at > self._ttl:
                return None, True
            return pending, False
