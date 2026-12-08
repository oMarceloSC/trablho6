from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.config import MAX_INT32

PositiveId = Annotated[int, Field(gt=0, le=MAX_INT32, strict=True)]


class Playlist(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, validate_assignment=True)

    id: PositiveId
    name: str = Field(min_length=1)
    owner_id: PositiveId
    music_ids: tuple[PositiveId, ...] = Field(min_length=1)

    @field_validator("music_ids")
    @classmethod
    def unique_music(cls, music_ids: tuple[int, ...]) -> tuple[int, ...]:
        if len(music_ids) != len(set(music_ids)):
            raise ValueError("Music IDs must be unique")
        return music_ids
