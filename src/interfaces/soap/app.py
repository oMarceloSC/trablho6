from spyne import Application, Array, Boolean, ComplexModel, Fault, Integer, ServiceBase, Unicode, rpc
from spyne.protocol.soap import Soap11
from spyne.server.wsgi import WsgiApplication

from src.domain.exceptions import DomainError
from src.interfaces import operations
from src.services import Catalog

NAMESPACE = "urn:music-catalog"
RequiredInteger = Integer.customize(min_occurs=1, nillable=False)
RequiredText = Unicode.customize(min_occurs=1, nillable=False)
MusicIds = Array(RequiredInteger, min_occurs=1, nillable=False)


class User(ComplexModel):
    __namespace__ = NAMESPACE
    id = RequiredInteger
    name = RequiredText
    age = RequiredInteger


class Music(ComplexModel):
    __namespace__ = NAMESPACE
    id = RequiredInteger
    name = RequiredText
    artist = RequiredText


class Playlist(ComplexModel):
    __namespace__ = NAMESPACE
    id = RequiredInteger
    name = RequiredText
    owner_id = RequiredInteger
    music_ids = MusicIds


def create_app(catalog: Catalog) -> WsgiApplication:
    def invoke(operation, *args):
        try:
            return operation(catalog, *args)
        except DomainError as error:
            raise Fault(faultcode=f"Client.{type(error).__name__}", faultstring=str(error)) from error

    class MusicCatalog(ServiceBase):
        @rpc(_returns=Boolean)
        def Health(ctx):
            return invoke(operations.health)

        @rpc(RequiredText, RequiredInteger, _returns=User)
        def CreateUser(ctx, name, age):
            return invoke(operations.create_user, name, age)

        @rpc(RequiredInteger, _returns=User)
        def GetUser(ctx, entity_id):
            return invoke(operations.get_user, entity_id)

        @rpc(_returns=Array(User))
        def ListUser(ctx):
            return invoke(operations.list_user)

        @rpc(RequiredInteger, RequiredText, RequiredInteger, _returns=User)
        def UpdateUser(ctx, entity_id, name, age):
            return invoke(operations.update_user, entity_id, name, age)

        @rpc(RequiredInteger, _returns=Boolean)
        def DeleteUser(ctx, entity_id):
            return invoke(operations.delete_user, entity_id)

        @rpc(RequiredText, RequiredText, _returns=Music)
        def CreateMusic(ctx, name, artist):
            return invoke(operations.create_music, name, artist)

        @rpc(RequiredInteger, _returns=Music)
        def GetMusic(ctx, entity_id):
            return invoke(operations.get_music, entity_id)

        @rpc(_returns=Array(Music))
        def ListMusic(ctx):
            return invoke(operations.list_music)

        @rpc(RequiredInteger, RequiredText, RequiredText, _returns=Music)
        def UpdateMusic(ctx, entity_id, name, artist):
            return invoke(operations.update_music, entity_id, name, artist)

        @rpc(RequiredInteger, _returns=Boolean)
        def DeleteMusic(ctx, entity_id):
            return invoke(operations.delete_music, entity_id)

        @rpc(RequiredText, RequiredInteger, MusicIds, _returns=Playlist)
        def CreatePlaylist(ctx, name, owner_id, music_ids):
            return invoke(operations.create_playlist, name, owner_id, music_ids)

        @rpc(RequiredInteger, _returns=Playlist)
        def GetPlaylist(ctx, entity_id):
            return invoke(operations.get_playlist, entity_id)

        @rpc(_returns=Array(Playlist))
        def ListPlaylist(ctx):
            return invoke(operations.list_playlist)

        @rpc(RequiredInteger, RequiredText, RequiredInteger, MusicIds, _returns=Playlist)
        def UpdatePlaylist(ctx, entity_id, name, owner_id, music_ids):
            return invoke(operations.update_playlist, entity_id, name, owner_id, music_ids)

        @rpc(RequiredInteger, _returns=Boolean)
        def DeletePlaylist(ctx, entity_id):
            return invoke(operations.delete_playlist, entity_id)

        @rpc(RequiredInteger, _returns=Array(Playlist))
        def ListUserPlaylists(ctx, entity_id):
            return invoke(operations.list_user_playlists, entity_id)

        @rpc(RequiredInteger, _returns=Array(Music))
        def ListPlaylistMusic(ctx, entity_id):
            return invoke(operations.list_playlist_music, entity_id)

        @rpc(RequiredInteger, _returns=Array(Playlist))
        def ListMusicPlaylists(ctx, entity_id):
            return invoke(operations.list_music_playlists, entity_id)

        @rpc(RequiredInteger, RequiredInteger, _returns=Playlist)
        def AddPlaylistMusic(ctx, entity_id, music_id):
            return invoke(operations.add_playlist_music, entity_id, music_id)

        @rpc(RequiredInteger, RequiredInteger, _returns=Playlist)
        def RemovePlaylistMusic(ctx, entity_id, music_id):
            return invoke(operations.remove_playlist_music, entity_id, music_id)

    return WsgiApplication(Application([MusicCatalog], tns=NAMESPACE,
                                       in_protocol=Soap11(validator="lxml"), out_protocol=Soap11()))
