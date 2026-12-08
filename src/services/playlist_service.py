from src.domain.exceptions import Duplicate, InvalidRelationship, NotFound, RuleViolation
from src.domain.models import Music, Playlist
from src.repositories.playlist_repository import PlaylistRepository
from src.services.crud import CrudService
from src.services.music_service import MusicService
from src.services.user_service import UserService


class PlaylistService(CrudService[Playlist]):
    def __init__(self, users: UserService, music: MusicService, repository: PlaylistRepository):
        super().__init__(repository)
        self.users = users
        self.music = music

    def _validate_relationships(self, data: dict[str, object]) -> None:
        playlist = self.repository.validate(1, **data)
        try:
            self.users.get(playlist.owner_id)
            for music_id in playlist.music_ids:
                self.music.get(music_id)
        except NotFound as error:
            raise InvalidRelationship(str(error)) from error

    def create(self, **data: object) -> Playlist:
        with self.lock:
            self._validate_relationships(data)
            return super().create(**data)

    def update(self, entity_id: int, **data: object) -> Playlist:
        with self.lock:
            self.get(entity_id)
            self._validate_relationships(data)
            return super().update(entity_id, **data)

    def by_user(self, entity_id: int) -> list[Playlist]:
        with self.lock:
            self.users.get(entity_id)
            return [p for p in self.list() if p.owner_id == entity_id]

    def by_music(self, entity_id: int) -> list[Playlist]:
        with self.lock:
            self.music.get(entity_id)
            return [p for p in self.list() if entity_id in p.music_ids]

    def list_music(self, entity_id: int) -> list[Music]:
        with self.lock:
            return [self.music.get(i) for i in self.get(entity_id).music_ids]

    def add_music(self, entity_id: int, music_id: int) -> Playlist:
        with self.lock:
            playlist = self.get(entity_id)
            if music_id in playlist.music_ids:
                raise Duplicate("Music already belongs to this playlist")
            return self.update(entity_id, name=playlist.name, owner_id=playlist.owner_id,
                               music_ids=(*playlist.music_ids, music_id))

    def remove_music(self, entity_id: int, music_id: int) -> Playlist:
        with self.lock:
            playlist = self.get(entity_id)
            if music_id not in playlist.music_ids:
                raise InvalidRelationship("Music does not belong to this playlist")
            if len(playlist.music_ids) == 1:
                raise RuleViolation("A playlist must have at least one song")
            return self.update(entity_id, name=playlist.name, owner_id=playlist.owner_id,
                               music_ids=tuple(i for i in playlist.music_ids if i != music_id))
