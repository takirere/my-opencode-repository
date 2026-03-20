from sqlalchemy.orm import Session

from app.models.user import User, UserRole


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_username(self, username: str) -> User | None:
        return self.db.query(User).filter(User.username == username).first()

    def get_by_id(self, user_id: int) -> User | None:
        return self.db.query(User).filter(User.id == user_id).first()

    def list_linked_patients(self, caregiver_user_id: int) -> list[User]:
        return (
            self.db.query(User)
            .filter(User.role == UserRole.PATIENT)
            .filter(User.patient_user_id == caregiver_user_id)
            .order_by(User.id.asc())
            .all()
        )
