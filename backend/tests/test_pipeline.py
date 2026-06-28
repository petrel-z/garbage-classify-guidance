"""AI Pipeline 单元测试：mock 外部依赖，验证流程分支。"""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.exceptions import ParamError, UpstreamError
from app.schemas.llm_outputs import NormalizationOutput, VLOutput, VLItem
from app.services.ai.pipeline import _bytes_to_data_url, run_recognition_pipeline, run_text_query_pipeline


# ---------- fixtures ----------

def _fake_vl_output(*names):
    """构造 VL 识别返回值。"""
    return VLOutput(items=[VLItem(name=n, confidence=0.9) for n in names] or [VLItem(name="塑料瓶", confidence=0.9)])


def _fake_normalized(*names: str):
    """构造 normalize_names 返回值。"""
    return NormalizationOutput(canonical_names=list(names))


def _fake_item(item_id=1, name="塑料瓶", category_id=1, verified=True):
    return SimpleNamespace(
        id=item_id, canonical_name=name, category_id=category_id,
        city_id=1, definition="容器", processing_method="清洗后投放",
        disposal_notes=None, source="manual", verified=verified,
    )


def _fake_category(cat_id=1, code="recyclable", name="可回收物"):
    return SimpleNamespace(id=cat_id, code=code, name=name, color="#2D6A4F", city_id=1)


def _run(coro):
    """同步跑 async 函数（测试用）。"""
    return asyncio.get_event_loop().run_until_complete(coro)


# ---------- _bytes_to_data_url ----------

class TestBytesToDataUrl:
    def test_png(self):
        data = b"\x89PNG\r\n" + b"\x00" * 10
        url = _bytes_to_data_url(data, "image/png")
        assert url.startswith("data:image/png;base64,")

    def test_jpeg(self):
        data = b"\xff\xd8\xff" + b"\x00" * 10
        url = _bytes_to_data_url(data, "image/jpeg")
        assert url.startswith("data:image/jpeg;base64,")


# ---------- run_recognition_pipeline ----------

class TestRunRecognitionPipeline:
    """图片识别流程测试（返回列表）。"""

    @patch("app.services.ai.pipeline.history_repo")
    @patch("app.services.ai.pipeline.item_alias_repo")
    @patch("app.services.ai.pipeline.category_repo")
    @patch("app.services.ai.pipeline.item_repo")
    @patch("app.services.ai.pipeline.qwen_llm")
    @patch("app.services.ai.pipeline.qwen_vl")
    def test_alias_hit_returns_list(
        self, mock_vl, mock_llm, mock_item_repo,
        mock_cat_repo, mock_alias_repo, mock_hist_repo,
    ):
        """DB 命中 → 返回列表。"""
        mock_vl.recognize_image = AsyncMock(return_value=_fake_vl_output("塑料瓶"))
        mock_llm.normalize_names = AsyncMock(return_value=_fake_normalized("塑料瓶"))
        mock_item_repo.search_by_canonical.return_value = _fake_item(item_id=1)
        mock_cat_repo.get_by_id.return_value = _fake_category()

        result = _run(run_recognition_pipeline(
            image_bytes=b"\x89PNG\r\n" + b"\x00" * 100,
            mime="image/png",
            user_id=1, city_id=1,
        ))

        assert isinstance(result, list)
        assert len(result) == 1
        assert result[0]["item_id"] == 1
        assert result[0]["category_code"] == "recyclable"

    @patch("app.services.ai.pipeline.history_repo")
    @patch("app.services.ai.pipeline.item_alias_repo")
    @patch("app.services.ai.pipeline.category_repo")
    @patch("app.services.ai.pipeline.item_repo")
    @patch("app.services.ai.pipeline.qwen_llm")
    @patch("app.services.ai.pipeline.qwen_vl")
    def test_multi_object(
        self, mock_vl, mock_llm, mock_item_repo,
        mock_cat_repo, mock_alias_repo, mock_hist_repo,
    ):
        """多个物体 → 返回多个结果。"""
        mock_vl.recognize_image = AsyncMock(return_value=_fake_vl_output("塑料瓶", "苹果核"))
        mock_llm.normalize_names = AsyncMock(return_value=_fake_normalized("塑料瓶", "苹果核"))

        # 塑料瓶命中 DB，苹果核未命中
        def search_canonical(db, name, city_id):
            if name == "塑料瓶":
                return _fake_item(item_id=1, name="塑料瓶", category_id=1)
            return None
        mock_item_repo.search_by_canonical.side_effect = search_canonical

        def search_alias(db, name, city_id):
            return None
        mock_item_repo.search_by_alias.side_effect = search_alias

        # get_by_id 根据 id 返回不同分类
        def get_cat_by_id(db, cat_id):
            cats = {
                1: _fake_category(cat_id=1, code="recyclable", name="可回收物"),
                3: _fake_category(cat_id=3, code="wet", name="湿垃圾"),
            }
            return cats.get(cat_id, _fake_category())
        mock_cat_repo.get_by_id.side_effect = get_cat_by_id

        # 苹果核 → LLM 补全
        mock_llm.complete_item = AsyncMock(return_value=SimpleNamespace(
            name="苹果核", category_code="wet",
            definition="厨余垃圾", processing_method="投入厨余垃圾桶",
            disposal_notes="",
        ))
        mock_cat_repo.get_by_city_and_code.return_value = _fake_category(cat_id=3, code="wet", name="湿垃圾")

        def create_item(db, *, canonical_name, city_id, category_id, **kwargs):
            return _fake_item(item_id=2, name=canonical_name, category_id=category_id, verified=False)
        mock_item_repo.create.side_effect = create_item
        mock_alias_repo.add_alias.return_value = SimpleNamespace(id=1)

        result = _run(run_recognition_pipeline(
            image_bytes=b"\x89PNG\r\n" + b"\x00" * 100,
            mime="image/png",
            user_id=1, city_id=1,
        ))

        assert len(result) == 2
        assert result[0]["category_code"] == "recyclable"
        assert result[1]["category_code"] == "wet"

    @patch("app.services.ai.pipeline.qwen_vl")
    def test_vl_empty_raises(self, mock_vl):
        """VL 返回空 → ParamError。"""
        mock_vl.recognize_image = AsyncMock(
            return_value=VLOutput(items=[])
        )

        with pytest.raises(ParamError, match="无法识别"):
            _run(run_recognition_pipeline(
                image_bytes=b"\x89PNG\r\n" + b"\x00" * 100,
                mime="image/png",
                user_id=1, city_id=1,
            ))

    @patch("app.services.ai.pipeline.item_alias_repo")
    @patch("app.services.ai.pipeline.category_repo")
    @patch("app.services.ai.pipeline.item_repo")
    @patch("app.services.ai.pipeline.qwen_llm")
    @patch("app.services.ai.pipeline.qwen_vl")
    def test_invalid_category_code_skips_item(
        self, mock_vl, mock_llm, mock_item_repo,
        mock_cat_repo, mock_alias_repo,
    ):
        """LLM 返回非法 category_code → 该物体被跳过。"""
        mock_vl.recognize_image = AsyncMock(return_value=_fake_vl_output("未知物"))
        mock_llm.normalize_names = AsyncMock(return_value=_fake_normalized("未知物"))
        mock_llm.complete_item = AsyncMock(return_value=SimpleNamespace(
            name="未知物", category_code="invalid_code",
            definition="xxx", processing_method="xxx",
            disposal_notes="",
        ))
        mock_item_repo.search_by_canonical.return_value = None
        mock_item_repo.search_by_alias.return_value = None

        with pytest.raises(ParamError, match="未能识别出任何物品"):
            _run(run_recognition_pipeline(
                image_bytes=b"\x89PNG\r\n" + b"\x00" * 100,
                mime="image/png",
                user_id=1, city_id=1,
            ))

    def test_no_image_raises(self):
        """既没 image_bytes 也没 image_url → ParamError。"""
        with pytest.raises(ParamError, match="必须提供"):
            _run(run_recognition_pipeline(user_id=1, city_id=1))

    def test_bad_mime_raises(self):
        """不支持的 mime → ParamError。"""
        with pytest.raises(ParamError, match="不支持的图片格式"):
            _run(run_recognition_pipeline(
                image_bytes=b"fake", mime="image/gif", user_id=1, city_id=1,
            ))


# ---------- run_text_query_pipeline ----------

class TestTextQueryPipeline:
    """文字查询流程测试（返回列表）。"""

    @patch("app.services.ai.pipeline.history_repo")
    @patch("app.services.ai.pipeline.item_alias_repo")
    @patch("app.services.ai.pipeline.category_repo")
    @patch("app.services.ai.pipeline.item_repo")
    @patch("app.services.ai.pipeline.qwen_llm")
    def test_canonical_hit(self, mock_llm, mock_item_repo,
                           mock_cat_repo, mock_alias_repo, mock_hist_repo):
        """规范化后 canonical_name 命中 → 返回列表。"""
        mock_llm.normalize_names = AsyncMock(return_value=_fake_normalized("塑料瓶"))
        mock_item_repo.search_by_canonical.return_value = _fake_item()
        mock_cat_repo.get_by_id.return_value = _fake_category()

        result = _run(run_text_query_pipeline(
            user_id=1, city_id=1, query_text="塑料瓶子",
        ))

        assert isinstance(result, list)
        assert len(result) == 1
        assert result[0]["item_id"] == 1
        assert result[0]["category_code"] == "recyclable"

    @patch("app.services.ai.pipeline.history_repo")
    @patch("app.services.ai.pipeline.item_alias_repo")
    @patch("app.services.ai.pipeline.category_repo")
    @patch("app.services.ai.pipeline.item_repo")
    @patch("app.services.ai.pipeline.qwen_llm")
    def test_miss_triggers_complete(self, mock_llm, mock_item_repo,
                                    mock_cat_repo, mock_alias_repo, mock_hist_repo):
        """DB 未命中 → LLM 补全。"""
        mock_llm.normalize_names = AsyncMock(return_value=_fake_normalized("旧电池"))
        mock_llm.complete_item = AsyncMock(return_value=SimpleNamespace(
            name="旧电池", category_code="hazardous",
            definition="有害垃圾", processing_method="投放至红色垃圾桶",
            disposal_notes="",
        ))
        mock_item_repo.search_by_canonical.return_value = None
        mock_item_repo.search_by_alias.return_value = None
        mock_cat_repo.get_by_city_and_code.return_value = _fake_category(cat_id=2, code="hazardous", name="有害垃圾")
        mock_item_repo.create.return_value = _fake_item(item_id=99, name="旧电池", category_id=2, verified=False)
        mock_alias_repo.add_alias.return_value = SimpleNamespace(id=1)

        result = _run(run_text_query_pipeline(
            user_id=1, city_id=1, query_text="旧电池",
        ))

        assert len(result) == 1
        assert result[0]["item_id"] == 99
        assert result[0]["verified"] is False
