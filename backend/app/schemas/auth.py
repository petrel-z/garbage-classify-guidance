"""认证相关 schema。"""
from pydantic import BaseModel, Field


class RegisterReq(BaseModel):
    """注册请求。"""
    username: str = Field(..., min_length=3, max_length=32)
    password: str = Field(..., min_length=8, max_length=64)
    phone: str | None = Field(None, pattern=r"^1[3-9]\d{9}$")
    email: str | None = Field(None, pattern=r"^[^@]+@[^@]+\.[^@]+$")


class LoginReq(BaseModel):
    """登录请求。"""
    username: str = Field(..., min_length=3, max_length=32)
    password: str = Field(..., min_length=1, max_length=64)


class TokenResp(BaseModel):
    """登录/刷新响应。"""
    access_token: str
    refresh_token: str
    token_type: str = "Bearer"
    expires_in: int = 3600
