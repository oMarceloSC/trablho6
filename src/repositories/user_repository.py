from src.domain.models import User
from src.repositories import Repository


class UserRepository(Repository[User]):
    def __init__(self, lock):
        super().__init__(User, lock)
