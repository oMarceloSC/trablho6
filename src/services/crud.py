from typing import Generic

from src.repositories import Entity, Repository


class CrudService(Generic[Entity]):
    def __init__(self, repository: Repository[Entity]):
        self.repository = repository
        self.lock = repository.lock

    def create(self, **data: object) -> Entity:
        return self.repository.create(**data)

    def get(self, entity_id: int) -> Entity:
        return self.repository.get(entity_id)

    def list(self) -> list[Entity]:
        return self.repository.list()

    def update(self, entity_id: int, **data: object) -> Entity:
        return self.repository.update(entity_id, **data)

    def delete(self, entity_id: int) -> bool:
        return self.repository.delete(entity_id)

    def clear(self) -> None:
        self.repository.clear()
