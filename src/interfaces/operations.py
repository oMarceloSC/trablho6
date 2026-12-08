from src.domain.models import Music, Playlist, User
from src.services import Catalog


def health(catalog: Catalog) -> bool:
    return True


def create_user(catalog: Catalog, name: str, age: int) -> User:
    return catalog.users.create(name=name, age=age)


def get_user(catalog: Catalog, entity_id: int) -> User:
    return catalog.users.get(entity_id)


def list_user(catalog: Catalog) -> list[User]:
    return catalog.users.list()


def update_user(catalog: Catalog, entity_id: int, name: str, age: int) -> User:
    return catalog.users.update(entity_id=entity_id, name=name, age=age)


def delete_user(catalog: Catalog, entity_id: int) -> bool:
    return catalog.users.delete(entity_id)


def create_music(catalog: Catalog, name: str, artist: str) -> Music:
    return catalog.music.create(name=name, artist=artist)


def get_music(catalog: Catalog, entity_id: int) -> Music:
    return catalog.music.get(entity_id)


def list_music(catalog: Catalog) -> list[Music]:
    return catalog.music.list()


def update_music(catalog: Catalog, entity_id: int, name: str, artist: str) -> Music:
    return catalog.music.update(entity_id=entity_id, name=name, artist=artist)


def delete_music(catalog: Catalog, entity_id: int) -> bool:
    return catalog.music.delete(entity_id)


def create_playlist(catalog: Catalog, name: str, owner_id: int, music_ids: list[int]) -> Playlist:
    return catalog.playlists.create(name=name, owner_id=owner_id, music_ids=music_ids)


def get_playlist(catalog: Catalog, entity_id: int) -> Playlist:
    return catalog.playlists.get(entity_id)


def list_playlist(catalog: Catalog) -> list[Playlist]:
    return catalog.playlists.list()


def update_playlist(catalog: Catalog, entity_id: int, name: str, owner_id: int, music_ids: list[int]) -> Playlist:
    return catalog.playlists.update(entity_id=entity_id, name=name, owner_id=owner_id, music_ids=music_ids)


def delete_playlist(catalog: Catalog, entity_id: int) -> bool:
    return catalog.playlists.delete(entity_id)


def list_user_playlists(catalog: Catalog, entity_id: int) -> list[Playlist]:
    return catalog.playlists.by_user(entity_id)


def list_playlist_music(catalog: Catalog, entity_id: int) -> list[Music]:
    return catalog.playlists.list_music(entity_id)


def list_music_playlists(catalog: Catalog, entity_id: int) -> list[Playlist]:
    return catalog.playlists.by_music(entity_id)


def add_playlist_music(catalog: Catalog, entity_id: int, music_id: int) -> Playlist:
    return catalog.playlists.add_music(entity_id=entity_id, music_id=music_id)


def remove_playlist_music(catalog: Catalog, entity_id: int, music_id: int) -> Playlist:
    return catalog.playlists.remove_music(entity_id=entity_id, music_id=music_id)
