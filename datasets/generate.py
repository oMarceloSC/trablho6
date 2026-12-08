from random import Random

from src.config import MUSIC_COUNT, PLAYLIST_COUNT, SEED, USER_COUNT
from src.services import Catalog


def populate(catalog: Catalog, users: int = USER_COUNT, music: int = MUSIC_COUNT,
             playlists: int = PLAYLIST_COUNT, seed: int = SEED,
             min_songs: int = 5, max_songs: int = 20) -> None:
    if min(users, music, playlists) < 0 or not 1 <= min_songs <= max_songs:
        raise ValueError("Invalid dataset dimensions")
    if playlists and (users < 1 or music < min_songs):
        raise ValueError("Insufficient users or music for playlists")
    rng = Random(seed)
    with catalog.lock:
        catalog.clear()
        for i in range(1, users + 1):
            catalog.users.create(name=f"User {i}", age=rng.randint(18, 85))
        for i in range(1, music + 1):
            catalog.music.create(name=f"Song {i}", artist=f"Artist {(i - 1) % 250 + 1}")
        for i in range(1, playlists + 1):
            count = rng.randint(min_songs, min(max_songs, music))
            catalog.playlists.create(name=f"Playlist {i}", owner_id=rng.randint(1, users),
                                     music_ids=rng.sample(range(1, music + 1), count))
