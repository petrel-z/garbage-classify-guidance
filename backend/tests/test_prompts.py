"""Prompt 模板常量：结构与硬约束测试。

设计文档 §6.2 + CLAUDE.md §4 错误码 / 类别码约束。
"""


def test_prompts_module_exposes_three_constants():
    from app.services.ai import prompts

    assert hasattr(prompts, "VL_PROMPT")
    assert hasattr(prompts, "NORMALIZE_PROMPT")
    assert hasattr(prompts, "COMPLETE_PROMPT")


def test_vl_prompt_requires_json_array_shape():
    """VL prompt 必须显式给出 JSON 数组示例，否则 LLM 会输出 prose。"""
    from app.services.ai.prompts import VL_PROMPT
    assert "JSON" in VL_PROMPT
    assert "confidence" in VL_PROMPT
    assert "name" in VL_PROMPT


def test_normalize_prompt_requires_ordered_mapping():
    """规范化 prompt 必须强调 '按顺序对应'，否则映射会乱。"""
    from app.services.ai.prompts import NORMALIZE_PROMPT
    assert "canonical_names" in NORMALIZE_PROMPT
    assert "顺序" in NORMALIZE_PROMPT or "按顺序" in NORMALIZE_PROMPT


def test_complete_prompt_enforces_4_category_codes():
    """补全 prompt 必须显式列出 4 个合法 category_code。"""
    from app.services.ai.prompts import COMPLETE_PROMPT
    for code in ("recyclable", "hazardous", "wet", "dry"):
        assert code in COMPLETE_PROMPT, f"缺枚举值: {code}"
    assert "category_code" in COMPLETE_PROMPT