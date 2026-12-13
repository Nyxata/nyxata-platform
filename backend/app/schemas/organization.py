import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    slug: str = Field(min_length=2, max_length=255)


class OrganizationUpdate(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=255)
    ai_provider: str | None = None
    master_api_key: str | None = None
    opt_in_share_threat_intel: bool | None = None
    opt_in_consume_threat_intel: bool | None = None


class AIProviderConfigUpdate(BaseModel):
    """Admin configuration for tenant's AI provider and credentials."""
    ai_provider: str = Field(default="gemini", description="openai, gemini, or groq")
    api_key: str | None = Field(default=None, description="API key to configure or rotate")
    master_api_key: str | None = Field(default=None, description="Alias for api_key")
    validate_connection: bool = Field(default=True, description="Immediately test key with provider before persisting")

    @model_validator(mode="after")
    def resolve_key(self) -> "AIProviderConfigUpdate":
        key = (self.api_key or self.master_api_key or "").strip()
        if not key or len(key) < 6:
            raise ValueError("An API key with at least 6 characters is required.")
        self.api_key = key
        return self


class AIProviderValidationResponse(BaseModel):
    valid: bool
    provider: str
    message: str
    masked_key: str | None = None


class CredentialRotationRequest(BaseModel):
    """Secure rotation of organization master API key."""
    new_api_key: str | None = Field(default=None)
    master_api_key: str | None = Field(default=None)
    api_key: str | None = Field(default=None)
    ai_provider: str | None = None
    validate_before_rotation: bool = True

    @model_validator(mode="after")
    def resolve_key(self) -> "CredentialRotationRequest":
        key = (self.new_api_key or self.master_api_key or self.api_key or "").strip()
        if not key or len(key) < 6:
            raise ValueError("A replacement API key with at least 6 characters is required.")
        self.new_api_key = key
        return self


class OrganizationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    is_active: bool
    ai_provider: str | None = "openai"
    has_master_api_key: bool = False
    masked_api_key: str | None = None
    opt_in_share_threat_intel: bool = False
    opt_in_consume_threat_intel: bool = True
    created_at: datetime
