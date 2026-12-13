import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class AdminRegisterRequest(BaseModel):
    """Admin registration with automatic organization provisioning."""
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str = Field(min_length=2)
    organization_name: str = Field(min_length=2)
    master_api_key: str | None = None
    ai_provider: str | None = "openai"


class EmployeeApiKeyLoginRequest(BaseModel):
    """Employee authentication via work email and admin-matching API key."""
    email: EmailStr
    api_key: str = Field(min_length=5, description="OpenAI, Google Gemini, or Enterprise API Key")


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    email: str
    full_name: str | None = None
    organization_id: str
    organization_name: str


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str | None = None
    role: str = "member"
    organization_name: str | None = None


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str | None = None
    role: str
    is_active: bool
    is_superuser: bool
    organization_id: uuid.UUID | None = None
    supabase_uid: str | None = None
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: str | None = None
    exp: int | None = None
    email: str | None = None
    role: str | None = None


class EmployeeImportRowResult(BaseModel):
    row_number: int
    name: str | None = None
    email: str | None = None
    status: str  # "provisioned", "already_member", "reassigned", "invalid", "rejected_plaintext_password"
    reason: str | None = None
    invitation_token: str | None = None


class EmployeeImportSummary(BaseModel):
    filename: str
    total_rows: int
    provisioned_count: int
    existing_count: int
    invalid_count: int
    plaintext_password_detected: bool
    security_notice: str
    results: list[EmployeeImportRowResult]


class EmployeeListItem(BaseModel):
    id: uuid.UUID
    email: EmailStr
    full_name: str | None = None
    role: str
    is_active: bool
    created_at: datetime
    organization_id: uuid.UUID | None = None
