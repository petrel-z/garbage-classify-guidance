"""识别 API 集成测试：TestClient + mock pipeline。"""
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.core.deps import get_current_user
from app.db.session import get_db
from app.main import app

# ---------- fixtures ----------

_FAKE_USER = SimpleNamespace(id=1, current_city_id=1)
_FAKE_RESULT = [{
    "item_id": 1,
    "name": "塑料瓶",
    "alias_matched": "塑料瓶",
    "category_code": "recyclable",
    "category_name": "可回收物",
    "definition": "容器",
    "processing_method": "清洗后投放",
    "verified": True,
}]


def _override_auth():
    return _FAKE_USER


def _override_db():
    """返回一个 mock session（API 层不直接用 db，但依赖注入需要）。"""
    from unittest.mock import MagicMock
    return MagicMock()


app.dependency_overrides[get_current_user] = _override_auth
app.dependency_overrides[get_db] = _override_db

client = TestClient(app)


# ---------- tests ----------

class TestRecognitionAPI:
    @patch("app.api.recognition.run_recognition_pipeline", new_callable=AsyncMock)
    def test_recognize_success(self, mock_pipeline):
        mock_pipeline.return_value = _FAKE_RESULT

        resp = client.post(
            "/api/v1/recognition",
            files={"image": ("test.jpg", b"\xff\xd8\xff\xe0", "image/jpeg")},
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 2000
        assert len(body["data"]["items"]) == 1
        assert body["data"]["items"][0]["item_id"] == 1
        assert body["data"]["items"][0]["category_code"] == "recyclable"

    def test_recognize_no_auth(self):
        """未登录 → 401。"""
        app.dependency_overrides.pop(get_current_user, None)
        try:
            resp = client.post(
                "/api/v1/recognition",
                files={"image": ("test.jpg", b"\xff\xd8\xff", "image/jpeg")},
            )
            assert resp.status_code == 401
        finally:
            app.dependency_overrides[get_current_user] = _override_auth

    def test_recognize_bad_mime(self):
        """非法 mime → 400。"""
        resp = client.post(
            "/api/v1/recognition",
            files={"image": ("test.txt", b"hello", "text/plain")},
        )
        assert resp.status_code == 400
        assert resp.json()["code"] == 4000

    @patch("app.api.recognition.run_recognition_pipeline")
    def test_recognize_too_large(self, mock_pipeline):
        """超大文件 → 400。"""
        big_data = b"\xff\xd8\xff" + b"\x00" * (11 * 1024 * 1024)
        resp = client.post(
            "/api/v1/recognition",
            files={"image": ("big.jpg", big_data, "image/jpeg")},
        )
        assert resp.status_code == 400
        assert "超过限制" in resp.json()["message"]
