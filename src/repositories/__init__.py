from threading import RLock
from typing import Generic, TypeVar

from pydantic import ValidationError

from src.config import MAX_INT32
from src.domain.exceptions import InvalidData, NotFound
from src.domain.models import Music, Playlist, User

Entity = TypeVar("Entity", Music, Playlist, User)


class Repository(Generic[Entity]):
    def __init__(self, model: type[Entity], lock: RLock):
        self.model = model
        self.lock = lock
        self._items: dict[int, Entity] = {}
        self._next_id = 1

    def validate(self, entity_id: int, **data: object) -> Entity:
        try:
            return self.model(id=entity_id, **data)
        except ValidationError as error:
            raise InvalidData(str(error)) from error

    def create(self, **data: object) -> Entity:
        with self.lock:
            entity = self.validate(self._next_id, **data)
            self._items[entity.id] = entity
            self._next_id += 1
            return entity.model_copy()

    def get(self, entity_id: int) -> Entity:
        if type(entity_id) is not int or not 1 <= entity_id <= MAX_INT32:
            raise InvalidData("ID must be a positive 32-bit integer")
        with self.lock:
            try:
                return self._items[entity_id].model_copy()
            except KeyError as error:
                raise NotFound(f"{self.model.__name__} {entity_id} not found") from error

    def list(self) -> list[Entity]:
        with self.lock:
            return [item.model_copy() for item in self._items.values()]

    def update(self, entity_id: int, **data: object) -> Entity:
        with self.lock:
            self.get(entity_id)
            entity = self.validate(entity_id, **data)
            self._items[entity_id] = entity
            return entity.model_copy()

    def delete(self, entity_id: int) -> bool:
        with self.lock:
            self.get(entity_id)
            del self._items[entity_id]
            return True

    def clear(self) -> None:
        with self.lock:
            self._items.clear()
            self._next_id = 1
