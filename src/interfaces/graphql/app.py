import strawberry
from graphql import GraphQLError
from strawberry.fastapi import GraphQLRouter
from strawberry.schema.config import StrawberryConfig
from fastapi import FastAPI

from src.domain.exceptions import DomainError
from src.interfaces import operations
from src.services import Catalog


@strawberry.type
class User:
    id: int
    name: str
    age: int


@strawberry.input
class UserInput:
    name: str
    age: int


@strawberry.type
class Music:
    id: int
    name: str
    artist: str


@strawberry.input
class MusicInput:
    name: str
    artist: str


@strawberry.type
class Playlist:
    id: int
    name: str
    owner_id: int
    music_ids: list[int]


@strawberry.input
class PlaylistInput:
    name: str
    owner_id: int
    music_ids: list[int]


def invoke(info: strawberry.Info, operation, *args):
    try:
        return operation(info.context["catalog"], *args)
    except DomainError as error:
        raise GraphQLError(str(error), extensions={"code": type(error).__name__}) from error


@strawberry.type
class Query:
    @strawberry.field
    def health(self, info: strawberry.Info) -> bool:
        return invoke(info, operations.health)

    @strawberry.field
    def get_user(self, info: strawberry.Info, entity_id: int) -> User:
        return User(**invoke(info, operations.get_user, entity_id).model_dump(mode="json"))

    @strawberry.field
    def list_user(self, info: strawberry.Info) -> list[User]:
        return [User(**item.model_dump(mode="json")) for item in invoke(info, operations.list_user)]

    @strawberry.field
    def get_music(self, info: strawberry.Info, entity_id: int) -> Music:
        return Music(**invoke(info, operations.get_music, entity_id).model_dump(mode="json"))

    @strawberry.field
    def list_music(self, info: strawberry.Info) -> list[Music]:
        return [Music(**item.model_dump(mode="json")) for item in invoke(info, operations.list_music)]

    @strawberry.field
    def get_playlist(self, info: strawberry.Info, entity_id: int) -> Playlist:
        return Playlist(**invoke(info, operations.get_playlist, entity_id).model_dump(mode="json"))

    @strawberry.field
    def list_playlist(self, info: strawberry.Info) -> list[Playlist]:
        return [Playlist(**item.model_dump(mode="json")) for item in invoke(info, operations.list_playlist)]

    @strawberry.field
    def list_user_playlists(self, info: strawberry.Info, entity_id: int) -> list[Playlist]:
        return [Playlist(**item.model_dump(mode="json")) for item in invoke(info, operations.list_user_playlists, entity_id)]

    @strawberry.field
    def list_playlist_music(self, info: strawberry.Info, entity_id: int) -> list[Music]:
        return [Music(**item.model_dump(mode="json")) for item in invoke(info, operations.list_playlist_music, entity_id)]

    @strawberry.field
    def list_music_playlists(self, info: strawberry.Info, entity_id: int) -> list[Playlist]:
        return [Playlist(**item.model_dump(mode="json")) for item in invoke(info, operations.list_music_playlists, entity_id)]


@strawberry.type
class Mutation:
    @strawberry.mutation
    def create_user(self, info: strawberry.Info, data: UserInput) -> User:
        return User(**invoke(info, operations.create_user, data.name, data.age).model_dump(mode="json"))

    @strawberry.mutation
    def update_user(self, info: strawberry.Info, entity_id: int, data: UserInput) -> User:
        return User(**invoke(info, operations.update_user, entity_id, data.name, data.age).model_dump(mode="json"))

    @strawberry.mutation
    def delete_user(self, info: strawberry.Info, entity_id: int) -> bool:
        return invoke(info, operations.delete_user, entity_id)

    @strawberry.mutation
    def create_music(self, info: strawberry.Info, data: MusicInput) -> Music:
        return Music(**invoke(info, operations.create_music, data.name, data.artist).model_dump(mode="json"))

    @strawberry.mutation
    def update_music(self, info: strawberry.Info, entity_id: int, data: MusicInput) -> Music:
        return Music(**invoke(info, operations.update_music, entity_id, data.name, data.artist).model_dump(mode="json"))

    @strawberry.mutation
    def delete_music(self, info: strawberry.Info, entity_id: int) -> bool:
        return invoke(info, operations.delete_music, entity_id)

    @strawberry.mutation
    def create_playlist(self, info: strawberry.Info, data: PlaylistInput) -> Playlist:
        return Playlist(**invoke(info, operations.create_playlist, data.name, data.owner_id, data.music_ids).model_dump(mode="json"))

    @strawberry.mutation
    def update_playlist(self, info: strawberry.Info, entity_id: int, data: PlaylistInput) -> Playlist:
        return Playlist(**invoke(info, operations.update_playlist, entity_id, data.name, data.owner_id, data.music_ids).model_dump(mode="json"))

    @strawberry.mutation
    def delete_playlist(self, info: strawberry.Info, entity_id: int) -> bool:
        return invoke(info, operations.delete_playlist, entity_id)

    @strawberry.mutation
    def add_playlist_music(self, info: strawberry.Info, entity_id: int, music_id: int) -> Playlist:
        return Playlist(**invoke(info, operations.add_playlist_music, entity_id, music_id).model_dump(mode="json"))

    @strawberry.mutation
    def remove_playlist_music(self, info: strawberry.Info, entity_id: int, music_id: int) -> Playlist:
        return Playlist(**invoke(info, operations.remove_playlist_music, entity_id, music_id).model_dump(mode="json"))


def create_app(catalog: Catalog) -> FastAPI:
    async def context():
        return {"catalog": catalog}

    app = FastAPI()
    schema = strawberry.Schema(query=Query, mutation=Mutation,
                               config=StrawberryConfig(auto_camel_case=False))
    app.include_router(GraphQLRouter(schema, context_getter=context), prefix="/graphql")
    return app
