from pydantic import BaseModel, ConfigDict, Field

from src.config import MAX_INT32


class Music(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, validate_assignment=True)

    id: int = Field(gt=0, le=MAX_INT32, strict=True)
    name: str = Field(min_length=1)
    artist: str = Field(min_length=1)
