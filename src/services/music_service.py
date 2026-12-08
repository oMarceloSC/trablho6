from src.domain.models import Music
from src.services.crud import CrudService
from src.domain.exceptions import RuleViolation
from src.repositories.music_repository import MusicRepository


class MusicService(CrudService[Music]):
    def __init__(self, lock, playlists):
        super().__init__(MusicRepository(lock))
        self.playlists = playlists

    def delete(self, entity_id: int) -> bool:
        with self.lock:
            self.get(entity_id)
            related = [p for p in self.playlists.list() if entity_id in p.music_ids]
            if any(len(p.music_ids) == 1 for p in related):
                raise RuleViolation("Deleting this music would leave a playlist empty")
            for playlist in related:
                self.playlists.update(playlist.id, name=playlist.name, owner_id=playlist.owner_id,
                                      music_ids=tuple(i for i in playlist.music_ids if i != entity_id))
            return super().delete(entity_id)
