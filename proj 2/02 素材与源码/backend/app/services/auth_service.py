from sqlalchemy.orm import Session

from app.core.security import create_access_token, verify_password
from app.repositories.user_repository import UserRepository


class AuthService:
    def __init__(self, db: Session) -> None:
        self.user_repo = UserRepository(db)

    def login(self, username: str, password: str) -> tuple[str, int, str] | None:
        user = self.user_repo.get_by_username(username)
        if user is None:
            return None
        if not verify_password(password, user.password_hash):
            return None
        token = create_access_token(subject=str(user.id), extra_claims={"role": user.role.value})
        return token, user.id, user.role.value
