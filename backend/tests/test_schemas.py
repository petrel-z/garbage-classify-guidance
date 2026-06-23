"""Schema 强校验测试：尤其是 LLM 输出的 category_code 枚举。"""

import pytest


def test_recognize_text_req_too_long():
    from pydantic import ValidationError
    from app.schemas.recognition import RecognizeTextReq

    with pytest.raises(ValidationError):
        RecognizeTextReq(text="x" * 21, city_id=1)


def test_item_completion_output_accepts_legal_category():
    from app.schemas.llm_outputs import ItemCompletionOutput

    o = ItemCompletionOutput(
        category_code="wet",
        definition="水果食用后的果核残余",
        processing_method="沥干水分后投入湿垃圾桶",
    )
    assert o.category_code == "wet"


def test_item_completion_output_rejects_illegal_category():
    """category_code 不在 4 个合法值内 → 致命错（不重试）。"""
    from pydantic import ValidationError
    from app.schemas.llm_outputs import ItemCompletionOutput

    with pytest.raises(ValidationError):
        ItemCompletionOutput(
            category_code="unknown",
            definition="x" * 10,
            processing_method="x" * 10,
        )


def test_normalization_output_validates_each_length():
    from pydantic import ValidationError
    from app.schemas.llm_outputs import NormalizationOutput

    with pytest.raises(ValidationError):
        NormalizationOutput(canonical_names=["x" * 100])


def test_vl_output_confidence_out_of_range():
    from pydantic import ValidationError
    from app.schemas.llm_outputs import VLOutput

    with pytest.raises(ValidationError):
        VLOutput(items=[{"name": "x", "confidence": 1.5}])


def test_register_req_password_too_short():
    from pydantic import ValidationError
    from app.schemas.auth import RegisterReq

    with pytest.raises(ValidationError):
        RegisterReq(username="alice", password="short")


def test_token_resp_defaults():
    from app.schemas.auth import TokenResp

    t = TokenResp(access_token="a", refresh_token="b")
    assert t.token_type == "Bearer"
    assert t.expires_in == 3600


def test_history_list_resp_pagination_defaults():
    from app.schemas.history import HistoryListResp

    h = HistoryListResp(total=0)
    assert h.page == 1
    assert h.page_size == 20
    assert h.items == []
