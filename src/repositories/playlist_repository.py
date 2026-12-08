from src.domain.models import Playlist
from src.repositories import Repository


class PlaylistRepository(Repository[Playlist]):
    def __init__(self, lock):
        super().__init__(Playlist, lock)
