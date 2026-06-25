"""AI Pipeline 单元测试：mock 外部依赖，验证 6 步流程分支。"""
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from app.core.exceptions import ParamError, UpstreamError
from app.services.ai.pipeline import _download_image, run_recognition_pipeline

# ---------- fixtures ----------

def _fake_normalized(*names: str):
    """构造 normalize_names 返回值。"""
    mappings = [SimpleNamespace(standard_name=n, order=i) for i, n in enumerate(names)]
    return SimpleNamespace(ordered_mapping=mappings)


def _fake_vl_result():
    return [{"name": "塑料瓶", "category": "可回收物", "confidence": 0.9}]


def _fake_item(item_id=1, name="塑料瓶", category_id=1, verified=True):
    return SimpleNamespace(
        id=item_id, canonical_name=name, category_id=category_id,
        city_id=1, definition="容器", processing_method="清洗后投放",
        disposal_notes=None, source="manual", verified=verified,
    )


def _fake_category(cat_id=1, code="recyclable", name="可回收物"):
    return SimpleNamespace(id=cat_id, code=code, name=name, city_id=1)


def _fake_alias(alias_name="塑料瓶", item_id=1):
    return SimpleNamespace(alias_name=alias_name, item_id=item_id)


# ---------- _download_image ----------

class TestDownloadImage:
    @patch("app.services.ai.pipeline.httpx.get")
    def test_success(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.content = b"\x89PNG\r\n" + b"\x00" * 100
        mock_resp.headers = {"content-type": "image/png"}
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp

        data, mime = _download_image("https://example.com/img.png")
        assert mime == "image/png"
        assert len(data) > 0

    @patch("app.services.ai.pipeline.httpx.get")
    def test_too_large(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.content = b"\x00" * (11 * 1024 * 1024)
        mock_resp.headers = {"content-type": "image/jpeg"}
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp

        with pytest.raises(ParamError, match="超过限制"):
            _download_image("https://example.com/big.jpg")

    @patch("app.services.ai.pipeline.httpx.get")
    def test_bad_mime(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.content = b"<html></html>"
        mock_resp.headers = {"content-type": "text/html"}
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp

        with pytest.raises(ParamError, match="不支持的图片格式"):
            _download_image("https://example.com/page.html")

    @patch("app.services.ai.pipeline.httpx.get")
    def test_download_error(self, mock_get):
        import httpx
        mock_get.side_effect = httpx.ConnectError("timeout")

        with pytest.raises(UpstreamError, match="图片下载失败"):
            _download_image("https://example.com/img.png")


# ---------- run_recognition_pipeline ----------

class TestRunRecognitionPipeline:
    """核心 6 步流程测试。"""

    @patch("app.services.ai.pipeline.get_session_factory")
    @patch("app.services.ai.pipeline.history_repo")
    @patch("app.services.ai.pipeline.item_alias_repo")
    @patch("app.services.ai.pipeline.category_repo")
    @patch("app.services.ai.pipeline.item_repo")
    @patch("app.services.ai.pipeline.qwen_llm")
    @patch("app.services.ai.pipeline.qwen_vl")
    @patch("app.services.ai.pipeline._download_image")
    def test_alias_hit_skips_complete(
        self, mock_dl, mock_vl, mock_llm, mock_item_repo,
        mock_cat_repo, mock_alias_repo, mock_hist_repo, mock_session,
    ):
        """别名命中 → 不调 complete_item，直接返回。"""
        mock_dl.return_value = (b"fake", "image/jpeg")
        mock_vl.recognize_image.return_value = _fake_vl_result()
        mock_llm.normalize_names.return_value = _fake_normalized("塑料瓶")
        mock_alias_repo.get_by_alias.return_value = _fake_alias("塑料瓶", item_id=1)
        mock_item_repo.get_by_id.return_value = _fake_item(item_id=1)
        mock_cat_repo.get_by_id.return_value = _fake_category()

        result = run_recognition_pipeline(
            image_url="https://example.com/img.jpg", user_id=1, city_id=1,
        )

        assert result["item_id"] == 1
        assert result["category_code"] == "recyclable"
        mock_llm.complete_item.assert_not_called()
        mock_hist_repo.create.assert_called_once()

    @patch("app.services.ai.pipeline.get_session_factory")
    @patch("app.services.ai.pipeline.history_repo")
    @patch("app.services.ai.pipeline.item_alias_repo")
    @patch("app.services.ai.pipeline.category_repo")
    @patch("app.services.ai.pipeline.item_repo")
    @patch("app.services.ai.pipeline.qwen_llm")
    @patch("app.services.ai.pipeline.qwen_vl")
    @patch("app.services.ai.pipeline._download_image")
    def test_miss_triggers_complete_and_create(
        self, mock_dl, mock_vl, mock_llm, mock_item_repo,
        mock_cat_repo, mock_alias_repo, mock_hist_repo, mock_session,
    ):
        """DB 全未命中 → 调 complete_item → 写入新 item（verified=False）。"""
        mock_dl.return_value = (b"fake", "image/jpeg")
        mock_vl.recognize_image.return_value = _fake_vl_result()
        mock_llm.normalize_names.return_value = _fake_normalized("旧电池")
        mock_llm.complete_item.return_value = SimpleNamespace(
            name="旧电池", category_code="hazardous",
            description="有害垃圾", tips="投放至红色垃圾桶",
        )
        mock_alias_repo.get_by_alias.return_value = None
        mock_item_repo.get_by_name.return_value = None
        mock_cat_repo.get_by_city_and_code.return_value = _fake_category(cat_id=2, code="hazardous", name="有害垃圾")
        mock_item_repo.create.return_value = _fake_item(item_id=99, name="旧电池", category_id=2, verified=False)

        result = run_recognition_pipeline(
            image_url="https://example.com/battery.jpg", user_id=1, city_id=1,
        )

        assert result["item_id"] == 99
        assert result["verified"] is False
        mock_llm.complete_item.assert_called_once_with("旧电池")
        mock_item_repo.create.assert_called_once()

    @patch("app.services.ai.pipeline._download_image")
    @patch("app.services.ai.pipeline.qwen_vl")
    def test_vl_empty_raises(self, mock_vl, mock_dl):
        """VL 返回空 → ParamError。"""
        mock_dl.return_value = (b"fake", "image/jpeg")
        mock_vl.recognize_image.return_value = []

        with pytest.raises(ParamError, match="无法识别"):
            run_recognition_pipeline(
                image_url="https://example.com/blank.jpg", user_id=1, city_id=1,
            )

    @patch("app.services.ai.pipeline.get_session_factory")
    @patch("app.services.ai.pipeline.item_alias_repo")
    @patch("app.services.ai.pipeline.category_repo")
    @patch("app.services.ai.pipeline.item_repo")
    @patch("app.services.ai.pipeline.qwen_llm")
    @patch("app.services.ai.pipeline.qwen_vl")
    @patch("app.services.ai.pipeline._download_image")
    def test_invalid_category_code_fast_fail(
        self, mock_dl, mock_vl, mock_llm, mock_item_repo,
        mock_cat_repo, mock_alias_repo, mock_session,
    ):
        """LLM 返回非法 category_code → fast-fail。"""
        mock_dl.return_value = (b"fake", "image/jpeg")
        mock_vl.recognize_image.return_value = _fake_vl_result()
        mock_llm.normalize_names.return_value = _fake_normalized("未知物")
        mock_llm.complete_item.return_value = SimpleNamespace(
            name="未知物", category_code="invalid_code",
            description="", tips="",
        )
        mock_alias_repo.get_by_alias.return_value = None
        mock_item_repo.get_by_name.return_value = None

        with pytest.raises(ParamError, match="非法 category_code"):
            run_recognition_pipeline(
                image_url="https://example.com/unknown.jpg", user_id=1, city_id=1,
            )
