"""认证相关 schema。"""
from pydantic import BaseModel, Field, model_validator


class RegisterReq(BaseModel):
    """注册请求。"""
    username: str = Field(..., min_length=3, max_length=32)
    password: str = Field(..., min_length=8, max_length=64)
    confirm_password: str = Field(..., min_length=8, max_length=64)

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm_password:
            raise ValueError("两次密码不一致")
        return self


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
