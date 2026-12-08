import httpx

ROUTES = {
    "Health": ("GET", "/health", []),
    "CreateUser": ("POST", "/users", ["name","age"]),
    "GetUser": ("GET", "/users/{entity_id}", []),
    "ListUser": ("GET", "/users", []),
    "UpdateUser": ("PUT", "/users/{entity_id}", ["name","age"]),
    "DeleteUser": ("DELETE", "/users/{entity_id}", []),
    "CreateMusic": ("POST", "/music", ["name","artist"]),
    "GetMusic": ("GET", "/music/{entity_id}", []),
    "ListMusic": ("GET", "/music", []),
    "UpdateMusic": ("PUT", "/music/{entity_id}", ["name","artist"]),
    "DeleteMusic": ("DELETE", "/music/{entity_id}", []),
    "CreatePlaylist": ("POST", "/playlists", ["name","owner_id","music_ids"]),
    "GetPlaylist": ("GET", "/playlists/{entity_id}", []),
    "ListPlaylist": ("GET", "/playlists", []),
    "UpdatePlaylist": ("PUT", "/playlists/{entity_id}", ["name","owner_id","music_ids"]),
    "DeletePlaylist": ("DELETE", "/playlists/{entity_id}", []),
    "ListUserPlaylists": ("GET", "/users/{entity_id}/playlists", []),
    "ListPlaylistMusic": ("GET", "/playlists/{entity_id}/music", []),
    "ListMusicPlaylists": ("GET", "/music/{entity_id}/playlists", []),
    "AddPlaylistMusic": ("POST", "/playlists/{entity_id}/music", ["music_id"]),
    "RemovePlaylistMusic": ("DELETE", "/playlists/{entity_id}/music/{music_id}", []),
}


class RestClient:
    def __init__(self, address: str):
        self.http = httpx.Client(base_url=f"http://{address}", timeout=30, trust_env=False)
        self.response_size = 0

    def call(self, operation: str, **values):
        method, path, body_fields = ROUTES[operation]
        body = {key: values[key] for key in body_fields}
        self.response_size = 0
        response = self.http.request(method, path.format(**values), json=body or None)
        self.response_size = len(response.content)
        response.raise_for_status()
        return response.json()

    def close(self):
        self.http.close()
