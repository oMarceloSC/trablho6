from src.domain.models import User
from src.services.crud import CrudService
from src.repositories.user_repository import UserRepository


class UserService(CrudService[User]):
    def __init__(self, lock, playlists):
        super().__init__(UserRepository(lock))
        self.playlists = playlists

    def delete(self, entity_id: int) -> bool:
        with self.lock:
            self.get(entity_id)
            for playlist in self.playlists.list():
                if playlist.owner_id == entity_id:
                    self.playlists.delete(playlist.id)
            return super().delete(entity_id)
