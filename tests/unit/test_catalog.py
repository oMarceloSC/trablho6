from concurrent.futures import ThreadPoolExecutor

import pytest
from pydantic import ValidationError

from datasets.generate import populate
from src.domain.exceptions import Duplicate, InvalidData, InvalidRelationship, NotFound, RuleViolation
from src.domain.models import Music, Playlist, User
from src.services import Catalog


@pytest.mark.parametrize(("model", "data"), [
    (User, {"id": 0, "name": "X", "age": 1}),
    (User, {"id": 1, "name": " ", "age": 1}),
    (User, {"id": 1, "name": "X", "age": -1}),
    (Music, {"id": 1, "name": "X", "artist": " "}),
    (Playlist, {"id": 1, "name": "X", "owner_id": 1, "music_ids": []}),
    (Playlist, {"id": 1, "name": "X", "owner_id": 1, "music_ids": [1, 1]}),
    (Playlist, {"id": 1, "name": "X", "owner_id": 1, "music_ids": [0]}),
    (Playlist, {"id": 1, "name": "X", "owner_id": 0, "music_ids": [1]}),
])
def test_validation(model, data):
    with pytest.raises(ValidationError):
        model(**data)


def test_crud_and_isolation():
    catalog = Catalog()
    user = catalog.users.create(name=" A ", age=0)
    assert user.name == "A"
    user.name = "Modified"
    assert catalog.users.get(user.id).name == "A"
    with pytest.raises(InvalidData):
        catalog.users.update(user.id, name="", age=20)
    assert catalog.users.get(user.id).age == 0
    assert catalog.users.update(user.id, name="B", age=20).age == 20
    assert catalog.users.list()[0].name == "B"
    assert catalog.users.delete(user.id)
    with pytest.raises(NotFound):
        catalog.users.get(user.id)
    assert catalog.users.create(name="C", age=1).id == 2
    catalog.clear()
    assert catalog.users.create(name="D", age=1).id == 1


def test_relationships_and_atomic_deletion():
    catalog = Catalog()
    user = catalog.users.create(name="U", age=1)
    first = catalog.music.create(name="First", artist="A")
    second = catalog.music.create(name="Second", artist="A")
    with pytest.raises(InvalidRelationship):
        catalog.playlists.create(name="P", owner_id=2, music_ids=[first.id])
    with pytest.raises(InvalidRelationship):
        catalog.playlists.create(name="P", owner_id=user.id, music_ids=[99])
    playlist = catalog.playlists.create(name="P", owner_id=user.id, music_ids=[1, 2])
    singleton = catalog.playlists.create(name="Q", owner_id=user.id, music_ids=[1])
    assert [p.id for p in catalog.playlists.by_music(1)] == [playlist.id, singleton.id]
    assert len(catalog.playlists.by_user(user.id)) == 2
    with pytest.raises(RuleViolation):
        catalog.music.delete(first.id)
    assert catalog.playlists.get(playlist.id).music_ids == (1, 2)
    with pytest.raises(Duplicate):
        catalog.playlists.add_music(playlist.id, second.id)
    with pytest.raises(RuleViolation):
        catalog.playlists.remove_music(singleton.id, first.id)
    catalog.music.delete(second.id)
    assert catalog.playlists.list_music(playlist.id) == [first]
    catalog.users.delete(user.id)
    assert catalog.playlists.list() == []


def test_dataset_is_reproducible_and_valid():
    catalog = Catalog()
    populate(catalog, 12, 25, 30)
    expected = catalog.playlists.list()
    assert len(catalog.users.list()) == 12
    assert len(catalog.music.list()) == 25
    assert len(expected) == 30
    for playlist in expected:
        assert 5 <= len(playlist.music_ids) <= 20
        assert catalog.users.get(playlist.owner_id)
        assert len(catalog.playlists.list_music(playlist.id)) == len(playlist.music_ids)
    populate(catalog, 12, 25, 30)
    assert catalog.playlists.list() == expected


def test_concurrent_creates():
    catalog = Catalog()
    with ThreadPoolExecutor(8) as executor:
        users = list(executor.map(lambda i: catalog.users.create(name=f"User {i}", age=i), range(100)))
    assert sorted(user.id for user in users) == list(range(1, 101))
