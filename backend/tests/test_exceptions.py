"""自定义异常与错误码测试。"""


def test_biz_error_attributes():
    """BizError 默认 code=2000 / http=200；message/detail 可覆盖。"""
    from app.core.exceptions import BizError

    e = BizError("默认业务错误", detail={"x": 1})
    assert e.code == 2000
    assert e.message == "默认业务错误"
    assert e.http_status == 200
    assert e.detail == {"x": 1}


def test_biz_error_subclass_overrides_code():
    """子类通过类属性覆盖 code/http_status（这是我们的设计）。"""
    from app.core.exceptions import NotFoundError

    e = NotFoundError("用户不存在")
    assert e.code == 4040
    assert e.http_status == 404
    assert e.message == "用户不存在"


def test_biz_error_to_response_shape():
    """to_response() 返回 {code, message, request_id, detail}。"""
    from app.core.exceptions import BizError

    e = BizError("资源不存在")
    d = e.to_response(request_id="req-abc-123")
    assert d == {
        "code": 2000,
        "message": "资源不存在",
        "request_id": "req-abc-123",
        "detail": {},
    }


def test_param_error_subclass():
    """ParamError 默认 code=4000 / http=400。"""
    from app.core.exceptions import ParamError

    e = ParamError("name 不能为空")
    assert e.code == 4000
    assert e.http_status == 400
    assert e.message == "name 不能为空"


def test_auth_error_subclass():
    """AuthError 默认 code=4010 / http=401。"""
    from app.core.exceptions import AuthError

    e = AuthError()
    assert e.code == 4010
    assert e.http_status == 401


def test_forbidden_error_subclass():
    from app.core.exceptions import ForbiddenError

    assert ForbiddenError().code == 4030
    assert ForbiddenError().http_status == 403


def test_notfound_error_subclass():
    from app.core.exceptions import NotFoundError

    assert NotFoundError().code == 4040
    assert NotFoundError().http_status == 404


def test_conflict_error_subclass():
    from app.core.exceptions import ConflictError

    assert ConflictError().code == 4090
    assert ConflictError().http_status == 409


def test_rate_limit_error_subclass():
    from app.core.exceptions import RateLimitError

    assert RateLimitError().code == 4290
    assert RateLimitError().http_status == 429


def test_upstream_error_subclass():
    """5030 = 上游不可用（通义 / OSS）。"""
    from app.core.exceptions import UpstreamError

    assert UpstreamError().code == 5030
    assert UpstreamError().http_status == 503


def test_all_nine_codes_unique():
    """9 个业务码必须唯一，不能有重复。"""
    from app.core.exceptions import (
        BizError, ParamError, AuthError, ForbiddenError,
        NotFoundError, ConflictError, RateLimitError, UpstreamError,
    )

    subclasses = [ParamError, AuthError, ForbiddenError, NotFoundError,
                 ConflictError, RateLimitError, UpstreamError]
    codes = {c().code for c in subclasses}
    assert len(codes) == 7
    # 加上 BizError(2000) 成功位 = 8 个；5000 留给未捕获异常（未在此处定义为子类）
    assert 2000 not in codes
    assert 5000 not in codes
