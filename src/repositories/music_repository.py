from src.domain.models import Music
from src.repositories import Repository


class MusicRepository(Repository[Music]):
    def __init__(self, lock):
        super().__init__(Music, lock)
