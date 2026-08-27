"""Pydantic schemas (API input/output)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


# --- Auth ---
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# --- Users ---
class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    is_admin: bool
    source: str


class UserCreate(BaseModel):
    username: str
    email: str = ""
    password: str = ""
    is_admin: bool = False
    source: str = "local"  # local | ldap


class UserUpdate(BaseModel):
    email: str | None = None
    password: str | None = None
    is_admin: bool | None = None


class UserGroupsUpdate(BaseModel):
    group_ids: list[int]


# --- Groups ---
class GroupOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    members: list[UserOut] = []


class GroupCreate(BaseModel):
    name: str
    description: str = ""


class GroupMembersUpdate(BaseModel):
    member_ids: list[int]


# --- Repos ---
class RepoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    url: str
    username: str
    last_synced_at: datetime | None


class RepoCreate(BaseModel):
    name: str
    url: str
    username: str = ""
    credential: str = ""


# --- Documents ---
class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    source_type: str
    repo_id: int | None
    source_path: str | None
    group_id: int | None
    deadline: datetime | None
    debate_closed: bool
    created_at: datetime


class DocumentDetail(DocumentOut):
    content: str


class DocumentFromRepo(BaseModel):
    repo_id: int
    source_path: str
    title: str | None = None


class DocumentAssign(BaseModel):
    group_id: int | None = None
    deadline: datetime | None = None


# --- Comments ---
class CommentCreate(BaseModel):
    body: str
    link_start: int | None = None
    link_end: int | None = None
    link_text: str | None = None


class CommentReply(BaseModel):
    body: str


class CommentOut(BaseModel):
    id: int
    document_id: int
    author_id: int
    author_username: str
    parent_id: int | None
    link_start: int | None
    link_end: int | None
    link_text: str | None
    body: str
    created_at: datetime
