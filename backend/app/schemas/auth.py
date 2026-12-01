"""Authentication request/response schemas."""


from pydantic import BaseModel, EmailStr, field_validator


class LoginRequest(BaseModel):
    email: str
    password: str
    captcha_token: str | None = None
    remember_me: bool = False


class OTPRequest(BaseModel):
    email: str
    purpose: str = "login"  # "login" | "password_reset"
    captcha_token: str | None = None


class OTPVerifyRequest(BaseModel):
    email: str
    otp_code: str
    purpose: str = "login"
    remember_me: bool = False


class RegisterRequest(BaseModel):
    company_name: str
    email: EmailStr
    password: str
    terms_accepted: bool = False
    captcha_token: str | None = None

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class ForgotPasswordRequest(BaseModel):
    email: str
    captcha_token: str | None = None


class ResetPasswordRequest(BaseModel):
    email: str
    token: str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str | None = None
    token_type: str = "bearer"
    role: str = ""
    session_id: str | None = None


class RefreshRequest(BaseModel):
    refresh_token: str


class AlbusLoginRequest(BaseModel):
    email: EmailStr
    password: str
    captcha_token: str | None = None


class StudentLoginRequest(BaseModel):
    username: str
    password: str
    captcha_token: str | None = None
    remember_me: bool = False


class LoginHistoryResponse(BaseModel):
    email: str
    role: str
    success: bool
    ip_address: str
    device: str
    timestamp: str
    failure_reason: str


class SessionInfo(BaseModel):
    session_id: str
    device: str
    ip_address: str
    created_at: str
    last_active: str
    revoked: bool
