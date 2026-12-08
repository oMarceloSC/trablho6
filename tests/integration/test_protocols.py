import socket
import subprocess
import sys
import time

import grpc
import httpx
import pytest
from zeep.exceptions import Fault

from benchmark.clients import make_client
from datasets.generate import populate
from benchmark.clients.graphql import GraphQLError
from src.config import HOST, PORTS
from src.services import Catalog


@pytest.fixture(params=PORTS)
def endpoint(request, tmp_path):
    technology = request.param
    with socket.socket() as probe:
        probe.bind((HOST, 0))
        port = probe.getsockname()[1]
    address = f"{HOST}:{port}"
    with (tmp_path / "server.log").open("w+", encoding="utf-8") as log:
        process = subprocess.Popen([sys.executable, "-B", "-m", "src.server", technology,
                                    "--port", str(port)], stdout=log, stderr=log)
        client = None
        try:
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline and process.poll() is None:
                try:
                    with socket.create_connection((HOST, port), timeout=0.2):
                        break
                except OSError:
                    time.sleep(0.1)
            else:
                log.seek(0)
                pytest.fail(log.read())
            client = make_client(technology, address)
            assert client.call("Health") is True
            yield technology, client
        finally:
            if client is not None:
                client.close()
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=10)


def test_crud_and_relationship_equivalence(endpoint):
    technology, client = endpoint
    call = client.call
    expected = Catalog()
    populate(expected)
    for operation, models in (
        ("ListUser", expected.users.list()),
        ("ListMusic", expected.music.list()),
        ("ListPlaylist", expected.playlists.list()),
    ):
        assert call(operation) == [model.model_dump(mode="json") for model in models]
    if technology == "rest":
        assert "/playlists/{entity_id}/music" in client.http.get("/openapi.json").json()["paths"]
    if technology == "graphql":
        response = client.http.post("/graphql", json={"query": "{ get_user(entity_id: 1) { name } }"})
        assert response.json() == {"data": {"get_user": {"name": "User 1"}}}
    if technology == "soap":
        assert "ListUserPlaylists" in dict(client.client.service)
    user = call("CreateUser", name="Ana", age=0)
    song = call("CreateMusic", name="CanÃ§Ã£o", artist="Artista")
    other = call("CreateMusic", name="Faixa", artist="Artista")
    assert user == {"id": 1001, "name": "Ana", "age": 0}
    assert song == {"id": 5001, "name": "CanÃ§Ã£o", "artist": "Artista"}
    playlist = call("CreatePlaylist", name="Minha", owner_id=user["id"], music_ids=[song["id"]])
    assert playlist == {"id": 2001, "name": "Minha", "owner_id": 1001, "music_ids": [5001]}
    assert call("GetUser", entity_id=1001) == user
    assert call("GetMusic", entity_id=5001) == song
    assert call("GetPlaylist", entity_id=2001) == playlist
    assert call("ListUserPlaylists", entity_id=1001) == [playlist]
    assert call("ListPlaylistMusic", entity_id=2001) == [song]
    assert call("ListMusicPlaylists", entity_id=5001) == [playlist]
    assert call("UpdateUser", entity_id=1001, name="Ana", age=20)["age"] == 20
    assert call("UpdateMusic", entity_id=5002, name="Faixa", artist="Outro")["artist"] == "Outro"
    assert call("UpdatePlaylist", entity_id=2001, name="Nova", owner_id=1001,
                music_ids=[5001])["name"] == "Nova"
    assert call("AddPlaylistMusic", entity_id=2001, music_id=other["id"])["music_ids"] == [5001, 5002]
    assert call("RemovePlaylistMusic", entity_id=2001, music_id=5002)["music_ids"] == [5001]
    error_type = {"rest": httpx.HTTPStatusError, "soap": Fault, "graphql": GraphQLError,
                  "grpc": grpc.RpcError}[technology]
    with pytest.raises(error_type) as failure:
        call("DeleteMusic", entity_id=5001)
    if technology == "rest":
        assert failure.value.response.status_code == 409
    elif technology == "soap":
        assert "RuleViolation" in failure.value.code
    elif technology == "grpc":
        assert failure.value.code() is grpc.StatusCode.FAILED_PRECONDITION
    else:
        assert failure.value.args[0][0]["extensions"]["code"] == "RuleViolation"
    assert call("GetMusic", entity_id=5001) == song
    assert call("DeletePlaylist", entity_id=2001)
    assert call("ListUserPlaylists", entity_id=1001) == []
    assert call("DeleteMusic", entity_id=5001)
    assert call("DeleteUser", entity_id=1001)
