from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, StrictInt

from src.domain.exceptions import DomainError, Duplicate, InvalidRelationship, NotFound, RuleViolation
from src.domain.models import Music, Playlist, User
from src.interfaces import operations
from src.services import Catalog


class UserInput(BaseModel):
    name: str
    age: StrictInt


class MusicInput(BaseModel):
    name: str
    artist: str


class PlaylistInput(BaseModel):
    name: str
    owner_id: StrictInt
    music_ids: list[StrictInt]


class MembershipInput(BaseModel):
    music_id: StrictInt


def create_app(catalog: Catalog) -> FastAPI:
    app = FastAPI(title="Music Catalog")

    @app.exception_handler(DomainError)
    async def domain_error(request: Request, error: DomainError) -> JSONResponse:
        status = {NotFound: 404, Duplicate: 409, RuleViolation: 409, InvalidRelationship: 422}
        return JSONResponse(status_code=status.get(type(error), 422),
                            content={"code": type(error).__name__, "message": str(error)})

    @app.get("/health")
    def health() -> bool:
        return operations.health(catalog)

    @app.post("/users", status_code=201)
    def create_user(body: UserInput) -> User:
        return operations.create_user(catalog, body.name, body.age)

    @app.get("/users/{entity_id}")
    def get_user(entity_id: int) -> User:
        return operations.get_user(catalog, entity_id)

    @app.get("/users")
    def list_user() -> list[User]:
        return operations.list_user(catalog)

    @app.put("/users/{entity_id}")
    def update_user(entity_id: int, body: UserInput) -> User:
        return operations.update_user(catalog, entity_id, body.name, body.age)

    @app.delete("/users/{entity_id}")
    def delete_user(entity_id: int) -> bool:
        return operations.delete_user(catalog, entity_id)

    @app.post("/music", status_code=201)
    def create_music(body: MusicInput) -> Music:
        return operations.create_music(catalog, body.name, body.artist)

    @app.get("/music/{entity_id}")
    def get_music(entity_id: int) -> Music:
        return operations.get_music(catalog, entity_id)

    @app.get("/music")
    def list_music() -> list[Music]:
        return operations.list_music(catalog)

    @app.put("/music/{entity_id}")
    def update_music(entity_id: int, body: MusicInput) -> Music:
        return operations.update_music(catalog, entity_id, body.name, body.artist)

    @app.delete("/music/{entity_id}")
    def delete_music(entity_id: int) -> bool:
        return operations.delete_music(catalog, entity_id)

    @app.post("/playlists", status_code=201)
    def create_playlist(body: PlaylistInput) -> Playlist:
        return operations.create_playlist(catalog, body.name, body.owner_id, body.music_ids)

    @app.get("/playlists/{entity_id}")
    def get_playlist(entity_id: int) -> Playlist:
        return operations.get_playlist(catalog, entity_id)

    @app.get("/playlists")
    def list_playlist() -> list[Playlist]:
        return operations.list_playlist(catalog)

    @app.put("/playlists/{entity_id}")
    def update_playlist(entity_id: int, body: PlaylistInput) -> Playlist:
        return operations.update_playlist(catalog, entity_id, body.name, body.owner_id, body.music_ids)

    @app.delete("/playlists/{entity_id}")
    def delete_playlist(entity_id: int) -> bool:
        return operations.delete_playlist(catalog, entity_id)

    @app.get("/users/{entity_id}/playlists")
    def list_user_playlists(entity_id: int) -> list[Playlist]:
        return operations.list_user_playlists(catalog, entity_id)

    @app.get("/playlists/{entity_id}/music")
    def list_playlist_music(entity_id: int) -> list[Music]:
        return operations.list_playlist_music(catalog, entity_id)

    @app.get("/music/{entity_id}/playlists")
    def list_music_playlists(entity_id: int) -> list[Playlist]:
        return operations.list_music_playlists(catalog, entity_id)

    @app.post("/playlists/{entity_id}/music")
    def add_playlist_music(entity_id: int, body: MembershipInput) -> Playlist:
        return operations.add_playlist_music(catalog, entity_id, body.music_id)

    @app.delete("/playlists/{entity_id}/music/{music_id}")
    def remove_playlist_music(entity_id: int, music_id: int) -> Playlist:
        return operations.remove_playlist_music(catalog, entity_id, music_id)

    return app
