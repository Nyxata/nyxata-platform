
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.schemas.auth import UserCreate


class AuthService:
    """Authentication and identity service skeleton."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def authenticate_user(self, email: str, password: str) -> User | None:
        """Authenticate user credentials. Implementation pending."""
        raise NotImplementedError("Feature not implemented yet.")

    async def register_user(self, user_in: UserCreate) -> User:
        """Register new tenant user. Implementation pending."""
        raise NotImplementedError("Feature not implemented yet.")

    async def get_by_email(self, email: str) -> User | None:
        """Retrieve user by email. Implementation pending."""
        raise NotImplementedError("Feature not implemented yet.")
