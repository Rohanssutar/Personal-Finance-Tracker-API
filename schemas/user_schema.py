from enum import Enum
from typing import Annotated
from pydantic import BaseModel, ConfigDict, EmailStr, StringConstraints


class UserRole(str, Enum):
    viewer = "viewer"
    analyst = "analyst"
    admin = "admin"

class UserRegistration(BaseModel):
    username: Annotated[str, StringConstraints(min_length=3, max_length=50)]
    email: EmailStr
    password: Annotated[str, StringConstraints(min_length=8, max_length=128)]

    model_config = ConfigDict(extra="forbid")

class UserResponse(BaseModel):
    id: int
    username: str
    email: EmailStr
    role: UserRole

    model_config = ConfigDict(from_attributes=True)

class UserProfileUpdate(BaseModel):
    username: Annotated[str, StringConstraints(min_length=3, max_length=50)]
    email: EmailStr
    password: Annotated[str, StringConstraints(min_length=8, max_length=128)]

    model_config = ConfigDict(extra="forbid")

class UserRoleUpdate(BaseModel):
    role: UserRole


# class UserUpdate(BaseModel):
#     username: Annotated[str, StringConstraints(min_length=3, max_length=50)]
#     email: EmailStr
#     password: Annotated[str, StringConstraints(min_length=8, max_length=128)]
#     role: UserRole

#     model_config = ConfigDict(extra="forbid")


class LoginRequest(BaseModel):
    username: Annotated[str, StringConstraints(min_length=1, max_length=50)]
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]

    model_config = ConfigDict(extra="forbid")

class LoginResponse(BaseModel):
    user_id: int
    username: str
    role: UserRole


class RefreshRequest(BaseModel):
    refresh_token: str

    model_config = ConfigDict(extra="forbid")
