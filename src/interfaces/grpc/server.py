from concurrent.futures import ThreadPoolExecutor

import grpc

from src.config import THREADS
from src.domain.exceptions import DomainError, Duplicate, InvalidRelationship, NotFound, RuleViolation
from src.interfaces import operations
from src.interfaces.grpc import catalog_pb2 as pb, catalog_pb2_grpc as rpc
from src.services import Catalog

STATUS = {
    NotFound: grpc.StatusCode.NOT_FOUND,
    Duplicate: grpc.StatusCode.ALREADY_EXISTS,
    RuleViolation: grpc.StatusCode.FAILED_PRECONDITION,
    InvalidRelationship: grpc.StatusCode.INVALID_ARGUMENT,
}


def required(request, field):
    return getattr(request, field) if request.HasField(field) else None


class MusicCatalog(rpc.MusicCatalogServicer):
    def __init__(self, catalog: Catalog):
        self.catalog = catalog

    def invoke(self, context, operation, *args):
        try:
            return operation(self.catalog, *args)
        except DomainError as error:
            context.abort(STATUS.get(type(error), grpc.StatusCode.INVALID_ARGUMENT), str(error))

    def Health(self, request, context):
        result = self.invoke(context, operations.health)
        return pb.Ack(ok=result)

    def CreateUser(self, request, context):
        result = self.invoke(context, operations.create_user, request.name, required(request, "age"))
        return pb.User(**result.model_dump())

    def GetUser(self, request, context):
        result = self.invoke(context, operations.get_user, required(request, "entity_id"))
        return pb.User(**result.model_dump())

    def ListUser(self, request, context):
        result = self.invoke(context, operations.list_user)
        return pb.UserList(items=[pb.User(**item.model_dump()) for item in result])

    def UpdateUser(self, request, context):
        result = self.invoke(context, operations.update_user, required(request, "entity_id"), request.name, required(request, "age"))
        return pb.User(**result.model_dump())

    def DeleteUser(self, request, context):
        result = self.invoke(context, operations.delete_user, required(request, "entity_id"))
        return pb.Ack(ok=result)

    def CreateMusic(self, request, context):
        result = self.invoke(context, operations.create_music, request.name, request.artist)
        return pb.Music(**result.model_dump())

    def GetMusic(self, request, context):
        result = self.invoke(context, operations.get_music, required(request, "entity_id"))
        return pb.Music(**result.model_dump())

    def ListMusic(self, request, context):
        result = self.invoke(context, operations.list_music)
        return pb.MusicList(items=[pb.Music(**item.model_dump()) for item in result])

    def UpdateMusic(self, request, context):
        result = self.invoke(context, operations.update_music, required(request, "entity_id"), request.name, request.artist)
        return pb.Music(**result.model_dump())

    def DeleteMusic(self, request, context):
        result = self.invoke(context, operations.delete_music, required(request, "entity_id"))
        return pb.Ack(ok=result)

    def CreatePlaylist(self, request, context):
        result = self.invoke(context, operations.create_playlist, request.name, required(request, "owner_id"), list(request.music_ids))
        return pb.Playlist(**result.model_dump())

    def GetPlaylist(self, request, context):
        result = self.invoke(context, operations.get_playlist, required(request, "entity_id"))
        return pb.Playlist(**result.model_dump())

    def ListPlaylist(self, request, context):
        result = self.invoke(context, operations.list_playlist)
        return pb.PlaylistList(items=[pb.Playlist(**item.model_dump()) for item in result])

    def UpdatePlaylist(self, request, context):
        result = self.invoke(context, operations.update_playlist, required(request, "entity_id"), request.name, required(request, "owner_id"), list(request.music_ids))
        return pb.Playlist(**result.model_dump())

    def DeletePlaylist(self, request, context):
        result = self.invoke(context, operations.delete_playlist, required(request, "entity_id"))
        return pb.Ack(ok=result)

    def ListUserPlaylists(self, request, context):
        result = self.invoke(context, operations.list_user_playlists, required(request, "entity_id"))
        return pb.PlaylistList(items=[pb.Playlist(**item.model_dump()) for item in result])

    def ListPlaylistMusic(self, request, context):
        result = self.invoke(context, operations.list_playlist_music, required(request, "entity_id"))
        return pb.MusicList(items=[pb.Music(**item.model_dump()) for item in result])

    def ListMusicPlaylists(self, request, context):
        result = self.invoke(context, operations.list_music_playlists, required(request, "entity_id"))
        return pb.PlaylistList(items=[pb.Playlist(**item.model_dump()) for item in result])

    def AddPlaylistMusic(self, request, context):
        result = self.invoke(context, operations.add_playlist_music, required(request, "entity_id"), required(request, "music_id"))
        return pb.Playlist(**result.model_dump())

    def RemovePlaylistMusic(self, request, context):
        result = self.invoke(context, operations.remove_playlist_music, required(request, "entity_id"), required(request, "music_id"))
        return pb.Playlist(**result.model_dump())


def create_server(catalog: Catalog, address: str) -> grpc.Server:
    server = grpc.server(ThreadPoolExecutor(max_workers=THREADS))
    rpc.add_MusicCatalogServicer_to_server(MusicCatalog(catalog), server)
    if not server.add_insecure_port(address):
        raise RuntimeError(f"Cannot bind {address}")
    return server
