from threading import RLock

from src.repositories.playlist_repository import PlaylistRepository
from src.services.music_service import MusicService
from src.services.playlist_service import PlaylistService
from src.services.user_service import UserService


class Catalog:
    def __init__(self):
        self.lock = RLock()
        playlists = PlaylistRepository(self.lock)
        self.users = UserService(self.lock, playlists)
        self.music = MusicService(self.lock, playlists)
        self.playlists = PlaylistService(self.users, self.music, playlists)

    def clear(self) -> None:
        with self.lock:
            self.playlists.clear()
            self.music.clear()
            self.users.clear()
