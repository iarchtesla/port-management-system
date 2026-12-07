from __future__ import annotations

from dataclasses import dataclass
from types import SimpleNamespace
from typing import Optional

from modules.ships_containers.permissions import (
    ADMIN_ROLE,
    USER_ROLE,
    RolePermissions,
)


@dataclass(frozen=True)
class User:
    """Authenticated user with a *project* role (admin or user)."""

    username: str
    role: str  # 'admin' or 'user'

    @property
    def is_admin(self) -> bool:
        return self.role == ADMIN_ROLE

    @property
    def is_user(self) -> bool:
        return self.role == USER_ROLE

    def permissions(self) -> RolePermissions:
        return RolePermissions.from_role(self.role)


class Session:
    """Process-wide authentication session (singleton)."""

    _instance: Optional["Session"] = None

    def __init__(self) -> None:
        if Session._instance is not None:
            raise RuntimeError("Session is a singleton; use Session.get()")
        self.user: Optional[User] = None
        self.access: Optional[RolePermissions] = None
        self.customs_db = None
        self.customs_service = None
        # UI preference: survives sign-out, is reset only with the session.
        self.theme_mode: str = "light"

    @classmethod
    def get(cls) -> "Session":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    # -- login --------------------------------------------------------- #
    def login(self, username: str, password: str) -> bool:
        """Authenticate against the customs user store or demo fallback."""
        if not isinstance(username, str) or not isinstance(password, str):
            return False
        username = username.strip()
        if not username or not password:
            return False

        account, db, service = self._authenticate_customs(username, password)
        if account is None:
            account = self._authenticate_fallback(username, password)
            if db is not None:
                db.close()
                db = service = None
        if account is None:
            return False

        if self.customs_db is not None and self.customs_db is not db:
            try:
                self.customs_db.close()
            except Exception:
                pass

        role = "admin" if account.role == "manager" else "user"
        self.user = User(account.username, role)
        self.access = self.user.permissions()
        self.customs_db = db
        self.customs_service = service
        return True

    def _authenticate_customs(self, username: str, password: str):
        """Try the customs module user store (officer / manager demo accounts)."""
        try:
            from modules.customs.database import Database, seed_demo
            from modules.customs.service import CustomsService
        except Exception:
            return None, None, None

        db = None
        try:
            db = Database()
            seed_demo(db)
            service = CustomsService(db)
            account = service.login(username, password)
        except Exception:
            if db is not None:
                db.close()
            return None, None, None

        return account, db, service

    @staticmethod
    def _authenticate_fallback(username: str, password: str):
        if (username, password) == ("admin", "admin123"):
            return SimpleNamespace(username="admin", role="manager")
        if (username, password) == ("user", "user123"):
            return SimpleNamespace(username="user", role="officer")
        return None

    # -- session control ----------------------------------------------- #
    def logout(self) -> None:
        if self.customs_db is not None:
            try:
                self.customs_db.close()
            except Exception:
                pass
        self.user = None
        self.access = None
        self.customs_db = None
        self.customs_service = None

    @classmethod
    def reset(cls) -> None:
        if cls._instance is not None:
            try:
                cls._instance.logout()
            except Exception:
                pass
        cls._instance = None
