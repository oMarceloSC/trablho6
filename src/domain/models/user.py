from pydantic import BaseModel, ConfigDict, Field

from src.config import MAX_INT32


class User(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )

    id: int = Field(gt=0, le=MAX_INT32, strict=True)
    name: str = Field(min_length=1)
    age: int = Field(ge=0, le=MAX_INT32, strict=True)
