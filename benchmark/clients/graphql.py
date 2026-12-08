import httpx

OPERATIONS = {
    "Health": ("health", "query { health }", []),
    "CreateUser": ("create_user", "mutation($data: UserInput!) { create_user(data: $data) { id name age } }", ["name","age"]),
    "GetUser": ("get_user", "query($entity_id: Int!) { get_user(entity_id: $entity_id) { id name age } }", []),
    "ListUser": ("list_user", "query { list_user { id name age } }", []),
    "UpdateUser": ("update_user", "mutation($entity_id: Int!, $data: UserInput!) { update_user(entity_id: $entity_id, data: $data) { id name age } }", ["name","age"]),
    "DeleteUser": ("delete_user", "mutation($entity_id: Int!) { delete_user(entity_id: $entity_id) }", []),
    "CreateMusic": ("create_music", "mutation($data: MusicInput!) { create_music(data: $data) { id name artist } }", ["name","artist"]),
    "GetMusic": ("get_music", "query($entity_id: Int!) { get_music(entity_id: $entity_id) { id name artist } }", []),
    "ListMusic": ("list_music", "query { list_music { id name artist } }", []),
    "UpdateMusic": ("update_music", "mutation($entity_id: Int!, $data: MusicInput!) { update_music(entity_id: $entity_id, data: $data) { id name artist } }", ["name","artist"]),
    "DeleteMusic": ("delete_music", "mutation($entity_id: Int!) { delete_music(entity_id: $entity_id) }", []),
    "CreatePlaylist": ("create_playlist", "mutation($data: PlaylistInput!) { create_playlist(data: $data) { id name owner_id music_ids } }", ["name","owner_id","music_ids"]),
    "GetPlaylist": ("get_playlist", "query($entity_id: Int!) { get_playlist(entity_id: $entity_id) { id name owner_id music_ids } }", []),
    "ListPlaylist": ("list_playlist", "query { list_playlist { id name owner_id music_ids } }", []),
    "UpdatePlaylist": ("update_playlist", "mutation($entity_id: Int!, $data: PlaylistInput!) { update_playlist(entity_id: $entity_id, data: $data) { id name owner_id music_ids } }", ["name","owner_id","music_ids"]),
    "DeletePlaylist": ("delete_playlist", "mutation($entity_id: Int!) { delete_playlist(entity_id: $entity_id) }", []),
    "ListUserPlaylists": ("list_user_playlists", "query($entity_id: Int!) { list_user_playlists(entity_id: $entity_id) { id name owner_id music_ids } }", []),
    "ListPlaylistMusic": ("list_playlist_music", "query($entity_id: Int!) { list_playlist_music(entity_id: $entity_id) { id name artist } }", []),
    "ListMusicPlaylists": ("list_music_playlists", "query($entity_id: Int!) { list_music_playlists(entity_id: $entity_id) { id name owner_id music_ids } }", []),
    "AddPlaylistMusic": ("add_playlist_music", "mutation($entity_id: Int!, $music_id: Int!) { add_playlist_music(entity_id: $entity_id, music_id: $music_id) { id name owner_id music_ids } }", []),
    "RemovePlaylistMusic": ("remove_playlist_music", "mutation($entity_id: Int!, $music_id: Int!) { remove_playlist_music(entity_id: $entity_id, music_id: $music_id) { id name owner_id music_ids } }", []),
}


class GraphQLError(Exception):
    pass


class GraphQLClient:
    def __init__(self, address: str):
        self.http = httpx.Client(base_url=f"http://{address}", timeout=30, trust_env=False)
        self.response_size = 0

    def call(self, operation: str, **values):
        field, query, input_fields = OPERATIONS[operation]
        if input_fields:
            values["data"] = {key: values.pop(key) for key in input_fields}
        self.response_size = 0
        response = self.http.post("/graphql", json={"query": query, "variables": values})
        self.response_size = len(response.content)
        response.raise_for_status()
        payload = response.json()
        if payload.get("errors"):
            raise GraphQLError(payload["errors"])
        return payload["data"][field]

    def close(self):
        self.http.close()
