"""后台管理 API 集成测试：TestClient + mock 依赖。"""
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.core.deps import get_current_admin, get_db
from app.main import app

# ---------- fixtures ----------

_FAKE_ADMIN = SimpleNamespace(id=1, username="admin", role="superadmin")


def _override_admin():
    return _FAKE_ADMIN


def _override_db():
    return MagicMock()


app.dependency_overrides[get_current_admin] = _override_admin
app.dependency_overrides[get_db] = _override_db

client = TestClient(app)


# ---------- Auth ----------

class TestAdminAuth:
    @patch("app.core.security.jwt.encode", return_value="fake_token")
    @patch("app.api.admin.admin_repo")
    @patch("app.api.admin.verify_password", return_value=True)
    def test_login_success(self, mock_verify, mock_repo, mock_jwt):
        mock_repo.get_by_username.return_value = SimpleNamespace(
            id=1, username="admin", password_hash="hashed", enabled=True,
        )

        resp = client.post(
            "/api/v1/admin/auth/login",
            json={"username": "admin", "password": "123"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["access_token"] == "fake_token"

    @patch("app.api.admin.admin_repo")
    @patch("app.api.admin.verify_password", return_value=False)
    def test_login_wrong_password(self, mock_verify, mock_repo):
        mock_repo.get_by_username.return_value = SimpleNamespace(
            id=1, password_hash="hashed", enabled=True,
        )

        resp = client.post(
            "/api/v1/admin/auth/login",
            json={"username": "admin", "password": "wrong"},
        )
        assert resp.status_code == 400
        assert resp.json()["code"] == 4000

    def test_me(self):
        resp = client.get("/api/v1/admin/auth/me")
        assert resp.status_code == 200
        assert resp.json()["data"]["username"] == "admin"


# ---------- Cities CRUD ----------

class TestCitiesCRUD:
    @patch("app.api.admin.city_repo")
    def test_list_cities(self, mock_repo):
        city = SimpleNamespace(id=1, name="上海", code="sh", enabled=True, sort_order=0)
        mock_repo.list_all.return_value = [city]

        resp = client.get("/api/v1/admin/cities")
        assert resp.status_code == 200
        assert len(resp.json()["data"]) == 1
        assert resp.json()["data"][0]["name"] == "上海"

    @patch("app.api.admin.audit_log_repo")
    @patch("app.api.admin.city_repo")
    def test_create_city_success(self, mock_repo, mock_audit):
        mock_repo.get_by_code.return_value = None
        mock_repo.create.return_value = SimpleNamespace(
            id=10, name="深圳", code="sz", enabled=True, sort_order=0,
        )

        resp = client.post(
            "/api/v1/admin/cities",
            json={"name": "深圳", "code": "sz"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["name"] == "深圳"

    @patch("app.api.admin.city_repo")
    def test_create_city_duplicate_code(self, mock_repo):
        mock_repo.get_by_code.return_value = SimpleNamespace(id=1, code="sz")

        resp = client.post(
            "/api/v1/admin/cities",
            json={"name": "深圳", "code": "sz"},
        )
        assert resp.status_code == 409

    @patch("app.api.admin.audit_log_repo")
    @patch("app.api.admin.city_repo")
    def test_update_city_success(self, mock_repo, mock_audit):
        mock_repo.get_by_id.return_value = SimpleNamespace(
            id=1, name="上海", code="sh", enabled=True, sort_order=0,
        )
        mock_repo.update.return_value = SimpleNamespace(
            id=1, name="上海2", code="sh2", enabled=True, sort_order=0,
        )

        resp = client.put(
            "/api/v1/admin/cities/1",
            json={"name": "上海2", "code": "sh2"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["name"] == "上海2"

    @patch("app.api.admin.city_repo")
    def test_update_city_not_found(self, mock_repo):
        mock_repo.get_by_id.return_value = None

        resp = client.put(
            "/api/v1/admin/cities/999",
            json={"name": "x", "code": "x"},
        )
        assert resp.status_code == 404

    @patch("app.api.admin.audit_log_repo")
    @patch("app.api.admin.city_repo")
    def test_delete_city_success(self, mock_repo, mock_audit):
        mock_repo.get_by_id.return_value = SimpleNamespace(id=1)

        resp = client.delete("/api/v1/admin/cities/1")
        assert resp.status_code == 200

    @patch("app.api.admin.city_repo")
    def test_delete_city_not_found(self, mock_repo):
        mock_repo.get_by_id.return_value = None

        resp = client.delete("/api/v1/admin/cities/999")
        assert resp.status_code == 404


# ---------- Categories CRUD ----------

class TestCategoriesCRUD:
    @patch("app.api.admin.category_repo")
    def test_list_categories(self, mock_repo):
        mock_repo.list_all.return_value = [
            SimpleNamespace(id=1, city_id=1, name="可回收物",
                            code="recyclable", color="#2196F3", sort_order=0),
        ]

        resp = client.get("/api/v1/admin/categories")
        assert resp.status_code == 200
        assert len(resp.json()["data"]) == 1

    @patch("app.api.admin.audit_log_repo")
    @patch("app.api.admin.category_repo")
    @patch("app.api.admin.city_repo")
    def test_create_category_success(self, mock_city, mock_cat, mock_audit):
        mock_city.get_by_id.return_value = SimpleNamespace(id=1)
        mock_cat.get_by_city_and_code.return_value = None
        mock_cat.create.return_value = SimpleNamespace(
            id=10, city_id=1, name="可回收物", code="recyclable",
            color="#2196F3", sort_order=0,
        )

        resp = client.post(
            "/api/v1/admin/categories",
            params={"city_id": 1, "name": "可回收物", "code": "recyclable",
                    "color": "#2196F3"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["name"] == "可回收物"

    @patch("app.api.admin.category_repo")
    def test_create_category_city_not_found(self, mock_cat):
        with patch("app.api.admin.city_repo") as mock_city:
            mock_city.get_by_id.return_value = None
            resp = client.post(
                "/api/v1/admin/categories",
                params={"city_id": 999, "name": "x", "code": "x", "color": "#000"},
            )
            assert resp.status_code == 404

    @patch("app.api.admin.audit_log_repo")
    @patch("app.api.admin.category_repo")
    def test_update_category_success(self, mock_cat, mock_audit):
        mock_cat.get_by_id.return_value = SimpleNamespace(
            id=1, city_id=1, name="旧名", code="recyclable",
            color="#000", sort_order=0,
        )
        mock_cat.update.return_value = SimpleNamespace(
            id=1, city_id=1, name="新名", code="recyclable",
            color="#fff", sort_order=1,
        )

        resp = client.put(
            "/api/v1/admin/categories/1",
            params={"name": "新名", "color": "#fff", "sort_order": 1},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["name"] == "新名"

    @patch("app.api.admin.audit_log_repo")
    @patch("app.api.admin.category_repo")
    def test_delete_category_success(self, mock_cat, mock_audit):
        mock_cat.get_by_id.return_value = SimpleNamespace(id=1)

        resp = client.delete("/api/v1/admin/categories/1")
        assert resp.status_code == 200


# ---------- Items CRUD + 审核 ----------

class TestItemsCRUD:
    @patch("app.api.admin.item_repo")
    def test_list_items(self, mock_repo):
        mock_repo.list_filtered.return_value = (
            [SimpleNamespace(id=1, canonical_name="塑料瓶", city_id=1,
                             category_id=1, source="manual", verified=True)],
            1,
        )

        resp = client.get("/api/v1/admin/items")
        assert resp.status_code == 200
        assert resp.json()["data"]["total"] == 1

    @patch("app.api.admin.audit_log_repo")
    @patch("app.api.admin.item_repo")
    @patch("app.api.admin.city_repo")
    @patch("app.api.admin.category_repo")
    def test_create_item_success(self, mock_cat, mock_city, mock_item, mock_audit):
        mock_city.get_by_id.return_value = SimpleNamespace(id=1)
        mock_cat.get_by_id.return_value = SimpleNamespace(id=1)
        mock_item.create.return_value = SimpleNamespace(
            id=10, canonical_name="塑料瓶", city_id=1,
            category_id=1, verified=True,
        )

        resp = client.post(
            "/api/v1/admin/items",
            params={"canonical_name": "塑料瓶", "city_id": 1,
                    "category_id": 1, "definition": "塑料容器",
                    "processing_method": "清洗后投放"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["canonical_name"] == "塑料瓶"

    @patch("app.api.admin.audit_log_repo")
    @patch("app.api.admin.item_repo")
    def test_verify_item_approve(self, mock_repo, mock_audit):
        mock_repo.get_by_id.return_value = SimpleNamespace(
            id=1, verified=False, canonical_name="旧电池",
        )
        mock_repo.set_verified.return_value = SimpleNamespace(
            id=1, verified=True, canonical_name="旧电池",
        )

        resp = client.post(
            "/api/v1/admin/items/1/verify",
            json={"verified": True},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["verified"] is True

    @patch("app.api.admin.audit_log_repo")
    @patch("app.api.admin.item_repo")
    def test_verify_item_reject(self, mock_repo, mock_audit):
        mock_repo.get_by_id.return_value = SimpleNamespace(
            id=1, verified=False, canonical_name="旧电池",
        )
        mock_repo.set_verified.return_value = SimpleNamespace(
            id=1, verified=False, canonical_name="旧电池",
        )

        resp = client.post(
            "/api/v1/admin/items/1/verify",
            json={"verified": False},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["verified"] is False

    @patch("app.api.admin.item_repo")
    def test_verify_item_not_found(self, mock_repo):
        mock_repo.get_by_id.return_value = None

        resp = client.post(
            "/api/v1/admin/items/999/verify",
            json={"verified": True},
        )
        assert resp.status_code == 404

    @patch("app.api.admin.audit_log_repo")
    @patch("app.api.admin.item_repo")
    def test_update_item_success(self, mock_repo, mock_audit):
        mock_repo.get_by_id.return_value = SimpleNamespace(
            id=1, canonical_name="旧名", verified=True,
        )
        mock_repo.update.return_value = SimpleNamespace(
            id=1, canonical_name="新名", verified=True,
        )

        resp = client.put(
            "/api/v1/admin/items/1",
            params={"canonical_name": "新名"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["canonical_name"] == "新名"

    @patch("app.api.admin.audit_log_repo")
    @patch("app.api.admin.item_repo")
    def test_delete_item_success(self, mock_repo, mock_audit):
        mock_repo.get_by_id.return_value = SimpleNamespace(id=1)

        resp = client.delete("/api/v1/admin/items/1")
        assert resp.status_code == 200


# ---------- Aliases ----------

class TestAliases:
    @patch("app.api.admin.audit_log_repo")
    @patch("app.api.admin.item_alias_repo")
    @patch("app.api.admin.item_repo")
    def test_add_alias_success(self, mock_item, mock_alias, mock_audit):
        mock_item.get_by_id.return_value = SimpleNamespace(id=1)
        mock_alias.add_alias.return_value = SimpleNamespace(
            id=10, item_id=1, alias_name="矿泉水瓶",
        )

        resp = client.post(
            "/api/v1/admin/items/1/aliases",
            json={"alias_name": "矿泉水瓶"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["alias_name"] == "矿泉水瓶"

    @patch("app.api.admin.item_repo")
    def test_add_alias_item_not_found(self, mock_repo):
        mock_repo.get_by_id.return_value = None

        resp = client.post(
            "/api/v1/admin/items/999/aliases",
            json={"alias_name": "x"},
        )
        assert resp.status_code == 404


# ---------- Feedbacks ----------

class TestFeedbacks:
    @patch("app.api.admin.feedback_repo")
    def test_list_feedbacks(self, mock_repo):
        mock_repo.list_by_status.return_value = (
            [SimpleNamespace(id=1, user_id=1, content="问题反馈",
                             status="pending", contact="a@b.com",
                             reply=None, created_at=datetime(2026, 1, 1))],
            1,
        )

        resp = client.get("/api/v1/admin/feedbacks")
        assert resp.status_code == 200
        assert resp.json()["data"]["total"] == 1

    @patch("app.api.admin.feedback_repo")
    def test_list_feedbacks_with_status_filter(self, mock_repo):
        mock_repo.list_by_status.return_value = ([], 0)

        resp = client.get("/api/v1/admin/feedbacks", params={"status": "resolved"})
        assert resp.status_code == 200
        assert resp.json()["data"]["total"] == 0

    @patch("app.api.admin.audit_log_repo")
    @patch("app.api.admin.feedback_repo")
    def test_reply_feedback_success(self, mock_repo, mock_audit):
        mock_repo.get_by_id.return_value = SimpleNamespace(id=1, status="pending")
        mock_repo.add_reply.return_value = SimpleNamespace(
            id=1, status="resolved", reply="已处理",
        )

        resp = client.post(
            "/api/v1/admin/feedbacks/1/reply",
            json={"reply": "已处理"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["reply"] == "已处理"

    @patch("app.api.admin.feedback_repo")
    def test_reply_feedback_not_found(self, mock_repo):
        mock_repo.get_by_id.return_value = None

        resp = client.post(
            "/api/v1/admin/feedbacks/999/reply",
            json={"reply": "x"},
        )
        assert resp.status_code == 404


# ---------- Stats + Audit ----------

class TestStatsAudit:
    def test_stats_overview(self):
        """统计面板：mock DB session 直接返回计数。"""
        mock_db = MagicMock()
        mock_query = MagicMock()
        mock_query.count.return_value = 42
        mock_query.filter.return_value.count.return_value = 5
        mock_db.query.return_value = mock_query

        app.dependency_overrides[get_db] = lambda: mock_db
        try:
            resp = client.get("/api/v1/admin/stats/overview")
            assert resp.status_code == 200
            data = resp.json()["data"]
            assert "total_users" in data
            assert "total_items" in data
            assert "total_feedbacks" in data
            assert "pending_items" in data
        finally:
            app.dependency_overrides[get_db] = _override_db

    @patch("app.api.admin.audit_log_repo")
    def test_list_audit_logs(self, mock_repo):
        mock_repo.list_all.return_value = (
            [SimpleNamespace(id=1, admin_id=1, action="create",
                             target_type="city", target_id=1,
                             created_at=datetime(2026, 1, 1))],
            1,
        )

        resp = client.get("/api/v1/admin/audit-logs")
        assert resp.status_code == 200
        assert resp.json()["data"]["total"] == 1
        assert resp.json()["data"]["items"][0]["action"] == "create"
