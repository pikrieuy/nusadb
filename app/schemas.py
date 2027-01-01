from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str = Field(min_length=1, max_length=255)


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = ""
    is_public: bool = False


class ProjectUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    is_public: bool | None = None


class ProjectOut(BaseModel):
    id: int
    name: str
    slug: str
    description: str
    is_public: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class RecordCreate(BaseModel):
    key: str = Field(min_length=1, max_length=200)
    value: str = ""


class RecordOut(BaseModel):
    id: int
    project_id: int
    key: str
    value: str
    created_at: datetime

    model_config = {"from_attributes": True}


class HealthOut(BaseModel):
    status: str
    database: str
    redis: str
