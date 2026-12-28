from pydantic import BaseModel, ConfigDict, Field, SecretStr


class Registration(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=3, max_length=32, pattern=r"^[\p{L}0-9_-]+$")
    password: SecretStr = Field(min_length=8, max_length=128)


class Profile(BaseModel):
    id: int
    username: str
    role: str
