import grpc

from src.interfaces.grpc import catalog_pb2 as pb, catalog_pb2_grpc as rpc

REQUESTS = {
    "Health": pb.Empty,
    "CreateUser": pb.CreateUserRequest,
    "GetUser": pb.Id,
    "ListUser": pb.Empty,
    "UpdateUser": pb.UpdateUserRequest,
    "DeleteUser": pb.Id,
    "CreateMusic": pb.CreateMusicRequest,
    "GetMusic": pb.Id,
    "ListMusic": pb.Empty,
    "UpdateMusic": pb.UpdateMusicRequest,
    "DeleteMusic": pb.Id,
    "CreatePlaylist": pb.CreatePlaylistRequest,
    "GetPlaylist": pb.Id,
    "ListPlaylist": pb.Empty,
    "UpdatePlaylist": pb.UpdatePlaylistRequest,
    "DeletePlaylist": pb.Id,
    "ListUserPlaylists": pb.Id,
    "ListPlaylistMusic": pb.Id,
    "ListMusicPlaylists": pb.Id,
    "AddPlaylistMusic": pb.Membership,
    "RemovePlaylistMusic": pb.Membership,
}


def serialize(message):
    if isinstance(message, pb.Ack):
        return message.ok
    if isinstance(message, (pb.UserList, pb.MusicList, pb.PlaylistList)):
        return [serialize(item) for item in message.items]
    result = {"id": message.id, "name": message.name}
    if isinstance(message, pb.User):
        result["age"] = message.age
    elif isinstance(message, pb.Music):
        result["artist"] = message.artist
    else:
        result.update(owner_id=message.owner_id, music_ids=list(message.music_ids))
    return result


class GrpcClient:
    def __init__(self, address: str):
        self.channel = grpc.insecure_channel(address)
        self.stub = rpc.MusicCatalogStub(self.channel)
        self.response_size = 0

    def call(self, operation: str, **values):
        self.response_size = 0
        response = getattr(self.stub, operation)(REQUESTS[operation](**values), timeout=30)
        self.response_size = response.ByteSize()
        return serialize(response)

    def close(self):
        self.channel.close()
