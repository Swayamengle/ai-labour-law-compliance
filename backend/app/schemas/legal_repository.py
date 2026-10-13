from typing import Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict, field_validator
import urllib.parse


class LegalRepositoryBase(BaseModel):
    name: str
    base_url: str
    organization: str
    jurisdiction: str
    jurisdiction_region: Optional[str] = None
    source_category: str
    description: Optional[str] = None
    is_enabled: bool = True

    @field_validator('base_url')
    @classmethod
    def validate_url(cls, v: str) -> str:
        v = v.strip()
        parsed = urllib.parse.urlparse(v)
        if parsed.scheme not in ('http', 'https'):
            raise ValueError("URL must begin with http:// or https://")
        if not parsed.netloc:
            raise ValueError("URL must have a valid host domain")
        
        # Prevent SSRF to localhost or private IPs
        host = parsed.netloc.split(':')[0].lower()
        if host in ('localhost', '127.0.0.1', '0.0.0.0', '::1'):
            raise ValueError("Localhost and loopback addresses are not permitted")
        if host.startswith('10.') or host.startswith('192.168.') or host.startswith('169.254.'):
            raise ValueError("Private network IP addresses are not permitted")
        return v


class LegalRepositoryCreate(LegalRepositoryBase):
    pass


class LegalRepositoryUpdate(BaseModel):
    name: Optional[str] = None
    base_url: Optional[str] = None
    organization: Optional[str] = None
    jurisdiction: Optional[str] = None
    jurisdiction_region: Optional[str] = None
    source_category: Optional[str] = None
    description: Optional[str] = None
    is_enabled: Optional[bool] = None

    @field_validator('base_url')
    @classmethod
    def validate_url(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        v = v.strip()
        parsed = urllib.parse.urlparse(v)
        if parsed.scheme not in ('http', 'https'):
            raise ValueError("URL must begin with http:// or https://")
        if not parsed.netloc:
            raise ValueError("URL must have a valid host domain")
        host = parsed.netloc.split(':')[0].lower()
        if host in ('localhost', '127.0.0.1', '0.0.0.0', '::1') or host.startswith('10.') or host.startswith('192.168.'):
            raise ValueError("Private or loopback addresses are not permitted")
        return v


class LegalRepositoryResponse(LegalRepositoryBase):
    id: int
    repo_key: str
    verification_status: str
    last_verified_at: Optional[datetime] = None
    is_archived: bool
    document_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RepositoryStatusToggle(BaseModel):
    is_enabled: bool
