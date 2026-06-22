# 智能垃圾分类指导系统 — 任务划分

| 项 | 内容 |
|----|------|
| 文档版本 | v2.0 |
| 编写日期 | 2026-06-22 |
| 关联文档 | `../specs/2026-06-22-intelligent-garbage-classification-SRS.md` <br> `../specs/2026-06-22-intelligent-garbage-classification-design.md` |
| 课程 | 计科234 软件工程 |
| 成员 | 赵海燕、张亚菲 |
| 指导老师 | 郭晓娟 |

---

## 0. 总览

**9 大模块，按依赖顺序推进；每模块下有 4-10 个叶子任务，开发时直接照着叶子任务勾。**

| # | 模块 | 估时 | 关键产出 |
|---|------|------|----------|
| M1 | 项目脚手架 | 0.5 天 | 仓库结构 + Compose 一键起 |
| M2 | 后端基础设施 | 1 天 | 配置/中间件/异常/JWT |
| M3 | 数据库与数据访问 | 1 天 | 9 张表 + Repo + 初始数据 |
| M4 | AI 能力封装 | 1.5 天 | VL/LLM 客户端 + Schema 强校验 |
| M5 | 后台管理端（前端+后端） | 3 天 | 14 端点 + 后台 SPA |
| M6 | 前台用户端（前端+后端） | 2 天 | 11 端点 + 前台 SPA |
| M7 | 核心业务流程联调 | 1.5 天 | 拍照/查询/审核/历史 全链路跑通 |
| M8 | 非功能（性能/日志/安全） | 1 天 | 缓存/限流/JSON 日志/异常降级 |
| M9 | 部署上线 + 答辩资料 | 1 天 | 云服务器部署 + PPT + 备份 |

**总计 ~12.5 人天**（2 人并行约 6-7 个工作日）。

---

## M1 — 项目脚手架（0.5 天）

> 目标：仓库结构清晰，4 容器一键起。

### 大模块结构

```
M1/
├── M1.1 仓库目录骨架
├── M1.2 后端 FastAPI 骨架
├── M1.3 前台 SPA 骨架
├── M1.4 后台 SPA 骨架
├── M1.5 Docker Compose 编排
└── M1.6 Nginx 反代配置
```

### 叶子任务

- [ ] **M1.1 仓库目录骨架**（10 min）
  - 创建 `backend/` `frontend-user/` `frontend-admin/` `deploy/` `docs/`
  - 根目录加 `.env.example` 和 `.gitignore`（已含 `ui/`）

- [ ] **M1.2 后端 FastAPI 骨架**（1.5 h）
  - `backend/requirements.txt`：fastapi / uvicorn[standard] / sqlalchemy / pymysql / alembic / redis / pydantic-settings / python-jose / passlib[bcrypt] / oss2 / httpx / pytest
  - `backend/app/main.py`：`FastAPI()` + CORS + 挂载 `api/v1/router`
  - `backend/Dockerfile`：python:3.11-slim 基础

- [ ] **M1.3 前台 SPA 骨架**（1 h）
  - `frontend-user/`：`npm create vite@latest` → vue + ts
  - 装 `vue-router pinia axios element-plus`
  - `vite.config.ts` 配 `proxy` 指向 `http://localhost:8000`
  - 跑通 `npm run dev`

- [ ] **M1.4 后台 SPA 骨架**（1 h）
  - 同 M1.3，独立目录 `frontend-admin/`

- [ ] **M1.5 Docker Compose 编排**（30 min）
  - `deploy/docker-compose.yml`：4 服务 `nginx` `backend` `mysql:8.0` `redis:7-alpine`
  - 根目录一键命令：`docker compose -f deploy/docker-compose.yml up -d`

- [ ] **M1.6 Nginx 反代配置**（30 min）
  - `deploy/nginx/conf.d/default.conf`
  - `/api/*` → `http://backend:8000`
  - `/admin/*` → `frontend-admin/dist/`
  - `/` → `frontend-user/dist/`

**验收**：`docker compose up -d` 后浏览器能开前台占位页 + `/api/docs`。

---

## M2 — 后端基础设施（1 天）

> 目标：跨模块复用的配置、安全、异常、日志全部到位。

### 大模块结构

```
M2/
├── M2.1 配置加载
├── M2.2 安全模块（JWT + 密码）
├── M2.3 统一异常与错误码
├── M2.4 公共依赖注入
├── M2.5 工具层（OSS / Redis / 限流）
├── M2.6 Pydantic Schema
└── M2.7 日志与 Request-ID
```

### 叶子任务

- [ ] **M2.1 配置加载** `app/core/config.py`（30 min）
  - pydantic-settings 读 `.env`
  - 字段：`DATABASE_URL` `REDIS_URL` `OSS_*` `QWEN_API_KEY` `JWT_SECRET_USER` `JWT_SECRET_ADMIN` `ACCESS_TOKEN_EXPIRE_MINUTES=60` `REFRESH_TOKEN_EXPIRE_DAYS=30`

- [ ] **M2.2 安全模块** `app/core/security.py`（1 h）
  - `hash_password(plain)` / `verify_password(plain, hash)`（bcrypt cost=12）
  - `create_access_token(payload, is_admin=False)` / `create_refresh_token`
  - `decode_token(token, is_admin=False)` → 抛 `AuthError(4010)`

- [ ] **M2.3 统一异常与错误码** `app/core/exceptions.py`（1 h）
  - 定义 9 个业务码（HTTP+0 格式）：

    | 业务码 | HTTP | 含义 |
    |--------|------|------|
    | 2000 | 200 | 成功 |
    | 4000 | 400 | 参数错误 |
    | 4010 | 401 | 未认证 |
    | 4030 | 403 | 无权限 |
    | 4040 | 404 | 资源不存在 |
    | 4090 | 409 | 冲突（重复/状态非法）|
    | 4290 | 429 | 限流 |
    | 5000 | 500 | 内部错误 |
    | 5030 | 503 | 上游不可用（通义/OSS）|

  - 自定义异常类 `BizError(code, message)`
  - `app/main.py` 注册 `exception_handler(BizError)` 统一返回 `{code, message, request_id}`

- [ ] **M2.4 公共依赖注入** `app/core/deps.py`（1 h）
  - `get_db()` → SQLAlchemy Session
  - `get_redis()` → Redis 连接
  - `get_current_user(token)` → User 对象
  - `get_current_admin(token)` → Admin 对象

- [ ] **M2.5 工具层** `app/utils/`（1.5 h）
  - `oss.py`：`upload_bytes(data, ext) → url`
  - `cache.py`：`@cache_result(key, ttl=3600)` 装饰器
  - `throttle.py`：`check_rate_limit(user_id, path, limit=10, window=60)`（Redis token bucket）

- [ ] **M2.6 Pydantic Schema** `app/schemas/`（1.5 h）
  - `auth.py`：LoginReq / RegisterReq / TokenResp
  - `recognition.py`：RecognizeImageResp / RecognizeTextReq
  - `history.py`：HistoryItem / HistoryListResp
  - `city.py`：CityItem
  - `item.py`：ItemDetail / ItemCreateReq
  - `feedback.py`：FeedbackCreateReq
  - **`llm_outputs.py`（关键单列）**：
    - `VLItem` / `VLOutput` / `NormalizationOutput` / `ItemCompletionOutput`

- [ ] **M2.7 日志与 Request-ID** `app/utils/logger.py`（30 min）
  - 中间件：每个请求生成 `uuid4().hex` 作为 `request_id`
  - 注入到 `request.state.request_id`
  - 响应头 `X-Request-ID` 回传
  - 日志格式：JSON `{ts, level, request_id, method, path, status, latency_ms, msg}`

**验收**：手写一个 `GET /api/v1/ping` 走通整条链路（认证 / 异常 / 日志 / request_id）。

---

## M3 — 数据库与数据访问（1 天）

> 目标：9 张表 + Repository + 预置数据。

### 大模块结构

```
M3/
├── M3.1 SQLAlchemy ORM 模型
├── M3.2 Alembic 迁移
├── M3.3 Repository 层
├── M3.4 初始化数据脚本
└── M3.5 DB 连接 Session
```

### 叶子任务

- [ ] **M3.1 SQLAlchemy ORM 模型** `app/models/`（1.5 h）
  - `base.py`：`Base = DeclarativeBase`
  - 9 个文件：`user.py` `admin.py` `city.py` `category.py` `item.py` `item_alias.py` `history.py` `feedback.py` `audit_log.py`
  - 字段、外键、唯一约束对齐设计文档 §4.3

- [ ] **M3.2 Alembic 迁移**（30 min）
  - `cd backend && alembic init alembic`
  - `alembic.ini` 配 `DATABASE_URL`
  - `alembic revision --autogenerate -m "init 9 tables"`
  - `alembic upgrade head` 成功

- [ ] **M3.3 Repository 层** `app/repositories/`（1.5 h）
  - 9 个 `*_repo.py`，每个文件只写本实体的查询方法：
    - `item_repo.py`：`get_by_id` / `list_by_city` / `create` / `update` / `search_by_canonical` / `search_by_alias`
    - `item_alias_repo.py`：`get_by_alias` / `add_alias` / `list_for_item`
    - `history_repo.py`：`create` / `list_by_user` / `get_by_id` / `delete_by_id`
    - 其它实体按需

- [ ] **M3.4 初始化数据脚本** `backend/scripts/seed.py`（1 h）
  - 3 城市：上海（`sh`）、北京（`bj`）、广州（`gz`）
  - 每城市 4 分类：recyclable / hazardous / wet / dry + 色卡
  - 30 条样例条目（覆盖常见垃圾）
  - 每条配 1-2 个别名（如 苹果核 → 吃剩的苹果核）

- [ ] **M3.5 DB Session** `app/db/session.py`（15 min）
  - `engine = create_engine(DATABASE_URL, pool_pre_ping=True)`
  - `SessionLocal = sessionmaker(bind=engine)`
  - `get_db()` 依赖（与 M2.4 配合）

**验收**：`alembic upgrade head` + `python -m scripts.seed` 后，`SELECT count(*) FROM items` ≥ 30。

---

## M4 — AI 能力封装（1.5 天）

> 目标：VL/LLM 客户端 + Schema 强校验 + 重试。

### 大模块结构

```
M4/
├── M4.1 通用 LLM 调用入口（带强校验）
├── M4.2 通义 VL 客户端
├── M4.3 通义 LLM 客户端（名称规范化）
├── M4.4 通义 LLM 客户端（条目补全）
└── M4.5 Prompt 模板
```

### 叶子任务

- [ ] **M4.1 通用 LLM 调用入口** `app/services/ai/qwen_llm.py::call_with_schema`（1.5 h）
  - 签名：`async def call_with_schema(prompt, schema_model, max_retries=2) -> BaseModel`
  - 调用：httpx 调通义 `chat/completions`，`response_format={"type": "json_object"}`, `temperature=0.2`
  - 校验：`model_validate_json(raw)`；失败则把错误信息追加到 prompt 重新调
  - 致命错：`category_code` 不在 4 个合法值 → 直接 `LLMValidationError`（不重试）

- [ ] **M4.2 通义 VL 客户端** `app/services/ai/qwen_vl.py`（1.5 h）
  - `async def recognize_image(image_url: str) -> VLOutput`
  - 输入：图片 URL（OSS）
  - 输出：候选名列表 + 置信度（0-1）
  - 走 M4.1 的 `call_with_schema`

- [ ] **M4.3 名称规范化** `app/services/ai/qwen_llm.py::normalize_names`（1 h）
  - `async def normalize_names(raw_names: list[str], city_id: int) -> NormalizationOutput`
  - 选 1 个最贴近用户说法的标准名

- [ ] **M4.4 条目详情补全** `app/services/ai/qwen_llm.py::complete_item`（1 h）
  - `async def complete_item(name: str, city_id: int) -> ItemCompletionOutput`
  - 产出 `category_code` / `definition` / `processing_method` / `disposal_notes`

- [ ] **M4.5 Prompt 模板** `app/services/ai/prompts.py`（1 h）
  - 3 个模板字符串常量：`VL_PROMPT` / `NORMALIZE_PROMPT` / `COMPLETE_PROMPT`
  - 每个 prompt 末尾都附 JSON Schema 示例，确保 LLM 知道输出形状

**验收**：单元测试喂 3 个样例（图片 URL、垃圾名），VL/LLM 客户端能返回合法 Pydantic 对象。

---

## M5 — 后台管理端（3 天）

> 目标：管理员能完整管所有数据。

### 大模块结构

```
M5/
├── M5.1 后台 API 路由（14 端点）
├── M5.2 后台 Service 层
├── M5.3 后台 SPA — 公共（布局 / 路由 / 拦截器）
├── M5.4 后台 SPA — 登录 + Dashboard
├── M5.5 后台 SPA — 城市管理
├── M5.6 后台 SPA — 分类管理
├── M5.7 后台 SPA — 条目管理（含 LLM 补全审核）
├── M5.8 后台 SPA — 反馈管理
└── M5.9 后台 SPA — 审计日志
```

### 叶子任务

**后端**

- [ ] **M5.1 后台 API 路由** `app/api/v1/backend/`（3 h）

  | 路由 | 方法 | 功能 |
  |------|------|------|
  | `/admin/auth/login` | POST | 管理员登录 |
  | `/admin/cities` | GET/POST | 列表/创建 |
  | `/admin/cities/{id}` | PUT/DELETE | 更新/删除 |
  | `/admin/categories` | GET/POST | 同上 |
  | `/admin/items` | GET/POST | 列表/创建 |
  | `/admin/items/{id}` | PUT/DELETE | 更新/删除 |
  | `/admin/items/{id}/verify` | POST | 审核 LLM 补全条目 |
  | `/admin/items/{id}/aliases` | POST | 加别名 |
  | `/admin/feedbacks` | GET | 反馈列表 |
  | `/admin/feedbacks/{id}/reply` | POST | 处理反馈 |
  | `/admin/stats/overview` | GET | 统计面板 |
  | `/admin/audit-logs` | GET | 操作日志 |

- [ ] **M5.2 后台 Service 层** `app/services/`（3 h）
  - `admin_service.py`：登录 + JWT 签发
  - `city_service.py` / `category_service.py`：CRUD
  - `item_service.py`：CRUD + 加别名 + 审核（写 `audit_log`）
  - `feedback_service.py`：列表 + 处理
  - 任何后台写操作都自动写 `audit_logs`（中间件 + 显式调用）

**前端** `frontend-admin/src/views/`

- [ ] **M5.3 后台 SPA 公共**（1 h）
  - `api/request.ts`：axios 实例 + 请求拦截（带 admin token）+ 401 跳登录
  - `router/index.ts`：路由守卫（未登录跳登录页）
  - `layout/AdminLayout.vue`：侧边栏 + 顶栏

- [ ] **M5.4 登录 + Dashboard**（1.5 h）
  - `Login.vue`：表单 + 调 `admin/auth/login` + 存 token
  - `Dashboard.vue`：调 `stats/overview` 显示 4 个数字卡片

- [ ] **M5.5 城市管理** `CityManage.vue`（1.5 h）
  - Element Plus 表格 + 新增/编辑对话框 + 启用开关

- [ ] **M5.6 分类管理** `CategoryManage.vue`（1.5 h）
  - 同上 + 选城市下拉

- [ ] **M5.7 条目管理** `ItemManage.vue`（2.5 h）
  - 表格 + 搜索框 + 分页
  - 新增/编辑对话框（含别名列表）
  - **审核 tab**：列出 `verified=false` 的条目 → 一键通过 / 驳回

- [ ] **M5.8 反馈管理** `FeedbackManage.vue`（1 h）
  - 表格 + 回复对话框

- [ ] **M5.9 审计日志** `AuditLog.vue`（30 min）
  - 表格 + 时间筛选

**验收**：用后台账号走完"新增城市 → 新增分类 → 新增条目 → 加别名 → 审核 LLM 补全条目 → 看审计日志"。

---

## M6 — 前台用户端（2 天）

> 目标：用户能完整用上系统。

### 大模块结构

```
M6/
├── M6.1 前台 API 路由（11 端点）
├── M6.2 前台 Service 层
├── M6.3 前台 SPA — 公共（布局 / 路由 / Pinia）
├── M6.4 前台 SPA — 注册/登录
├── M6.5 前台 SPA — 首页 + 拍照 + 查询
├── M6.6 前台 SPA — 结果展示
├── M6.7 前台 SPA — 历史
├── M6.8 前台 SPA — 反馈
└── M6.9 前台 SPA — 个人中心
```

### 叶子任务

**后端**

- [ ] **M6.1 前台 API 路由** `app/api/v1/frontend/`（2 h）

  | 路由 | 方法 | 功能 |
  |------|------|------|
  | `/auth/register` | POST | 注册 |
  | `/auth/login` | POST | 登录返回 access+refresh |
  | `/auth/refresh` | POST | 刷新 token |
  | `/cities` | GET | 可选城市列表 |
  | `/me/city` | PUT | 切换当前城市 |
  | `/recognize/image` | POST | 拍照（核心，业务在 M7 联调）|
  | `/recognize/text` | POST | 文字查询（同上）|
  | `/histories` | GET | 历史列表（分页）|
  | `/histories/{id}` | GET | 历史详情 |
  | `/histories/{id}` | DELETE | 单条删除 |
  | `/feedbacks` | POST | 提交反馈 |

- [ ] **M6.2 前台 Service 层** `app/services/`（2 h）
  - `user_service.py`：注册（密码 bcrypt）/ 登录 / 刷新
  - `history_service.py`：列表 / 详情 / 删除
  - `city_service.py`：列表 / 切换
  - `feedback_service.py`：提交

**前端** `frontend-user/src/views/`

- [ ] **M6.3 前台 SPA 公共**（1 h）
  - `api/request.ts`：axios + user token 拦截 + 401 刷新逻辑
  - `router/index.ts`：路由守卫
  - `stores/user.ts`（Pinia，token + 用户信息，持久化到 localStorage）
  - `stores/city.ts`（当前选中城市）
  - `layout/UserLayout.vue`：底部 Tab 栏

- [ ] **M6.4 注册 / 登录**（1 h）
  - `auth/Login.vue` / `auth/Register.vue`：表单 + 调 API

- [ ] **M6.5 首页 + 拍照 + 查询**（2 h）
  - `Home.vue`：核心入口，大按钮"拍照识别" + 搜索框
  - `Camera.vue`：`<input type="file" capture="environment">` 调摄像头
  - `Search.vue`：输入文字 → 调 `/recognize/text`

- [ ] **M6.6 结果展示** `Result.vue`（1.5 h）
  - 4 分类色卡（绿/红/灰/蓝）+ 名称 + 定义 + 处理方式
  - 4 个分类色卡：可回收物(绿) / 有害垃圾(红) / 厨余垃圾(灰) / 其他垃圾(蓝)
  - 顶部分类大色块 + 下方文字说明
  - 浅色 + 绿色环保主题

- [ ] **M6.7 历史**（1 h）
  - `History.vue`：列表（图片缩略图 + 名称 + 分类色块 + 时间）
  - `HistoryDetail.vue`：与 Result 同样的展示（点进去等于"再识别一次"的静态版）
  - 长按/滑动 → 删除确认

- [ ] **M6.8 反馈** `Feedback.vue`（30 min）
  - 表单：内容 + 联系方式 → 提交

- [ ] **M6.9 个人中心** `Profile.vue`（30 min）
  - 切换城市（弹城市选择器） / 退出登录

**验收**：注册 → 登录 → 拍照（用本地图片）→ 看到分类 → 进历史能重看 → 删除一条 → 退出。

---

## M7 — 核心业务流程联调（1.5 天）

> 目标：把 M4 的 AI 能力接到 M6 的 API 上，全链路跑通。

### 大模块结构

```
M7/
├── M7.1 Recognition Service（核心编排）
├── M7.2 图片上传 → OSS 接入
├── M7.3 拍照识别 API 接入
├── M7.4 文字查询 API 接入
├── M7.5 别名自动沉淀
├── M7.6 历史写入与去重
└── M7.7 后台审核 LLM 补全条目
```

### 叶子任务

- [ ] **M7.1 Recognition Service** `app/services/recognition_service.py`（3 h）
  - 实现 6 步 Pipeline（设计文档 §6.2）：
    1. 接收 `image_url` 或 `query_text`
    2. 有图 → 调 M4.2 VL 识别 → 候选名列表；纯文字 → 跳过
    3. 调 M4.3 名称规范化 → 标准名
    4. DB 查 `item_aliases` → 命中则取 `item_id`；未命中再查 `items.canonical_name`
    5. 命中 → 返回分类结果
    6. 未命中 → 调 M4.4 条目补全 → 写 `items`（`source='llm'`, `verified=false`）→ 返回（标记"AI 推测，待审核"）

- [ ] **M7.2 图片上传 → OSS**（30 min）
  - `/recognize/image` 先收 multipart → 调 `utils.oss.upload_bytes` → 拿到 URL
  - 把 URL 传给 Recognition Service

- [ ] **M7.3 拍照识别 API**（30 min）
  - `POST /recognize/image`：multipart + `city_id` → 调 M7.1
  - 限流：单用户 10 次/分钟（M2.5 throttle）
  - 5s SLA 监控

- [ ] **M7.4 文字查询 API**（30 min）
  - `POST /recognize/text`：JSON `{query_text, city_id}` → 调 M7.1

- [ ] **M7.5 别名自动沉淀**（30 min）
  - Recognition Service 里：用户原 query 没匹配上但 LLM 规范化后匹配上 → 写 `item_aliases`（item_id, alias_name=原 query）

- [ ] **M7.6 历史写入与去重**（30 min）
  - 每次识别成功 → 写 `histories`（含 `result_json` JSON 字段）
  - 失败也写（方便用户事后看）

- [ ] **M7.7 后台审核 LLM 补全条目**（30 min）
  - M5.7 里的"审核 tab"调 `/admin/items/{id}/verify`
  - 通过 → `verified=true`；驳回 → 删除该条目

**验收**：10 张测试图 + 10 个查询词，14+ 命中正确分类，5 秒内返回；未命中的能看到"AI 推测"标记并进后台审核。

---

## M8 — 非功能（性能 / 日志 / 安全）（1 天）

> 目标：稳定、有据可查、扛得住。

### 大模块结构

```
M8/
├── M8.1 Redis 缓存
├── M8.2 Prometheus 指标
├── M8.3 JSON 日志完善
├── M8.4 LLM 调用埋点
├── M8.5 限流
├── M8.6 安全加固
├── M8.7 异常降级
└── M8.8 压测
```

### 叶子任务

- [ ] **M8.1 Redis 缓存**（1 h）
  - 缓存 key：`city:{id}:categories` / `item:{id}:detail` / `popular:items:city:{id}`
  - TTL：1 小时
  - 写操作时主动失效

- [ ] **M8.2 Prometheus 指标**（30 min）
  - `prometheus_client` 暴露 `GET /metrics`
  - 指标：`http_requests_total{method,path,status}` / `http_request_duration_seconds` / `llm_call_duration_seconds{kind=vl|llm,outcome}`

- [ ] **M8.3 JSON 日志完善**（30 min）
  - LLM 调用、OSS 调用、限流触发 都打 info/warn 日志
  - 日志走 stdout，Docker 收集

- [ ] **M8.4 LLM 调用埋点**（30 min）
  - 记录：prompt 长度、返回 token 数、耗时、是否走重试
  - 失败原因（解析错/超时/限流）

- [ ] **M8.5 限流**（30 min）
  - `/recognize/*`：10 次/分钟/用户
  - `/auth/login`：5 次/分钟/IP
  - 用 M2.5 的 `throttle.py`

- [ ] **M8.6 安全加固**（1 h）
  - 前台/后台 JWT 密钥隔离（`JWT_SECRET_USER` / `JWT_SECRET_ADMIN`）
  - CORS 白名单（只放自家域名）
  - 文件上传：mime 校验 + 大小限制 ≤10MB
  - SQLAlchemy 全部参数化

- [ ] **M8.7 异常降级**（1 h）
  - LLM 超时/解析失败 → 降级文案"未能识别，请换个角度"
  - OSS 失败 → 返回 5030
  - DB 失败 → 返回 5000 + request_id（用户可凭此查日志）

- [ ] **M8.8 压测**（1 h）
  - `wrk -t4 -c100 -d30s http://your-domain/api/v1/ping`
  - 验收：p95 ≤ 5s，错误率 < 1%

**验收**：`curl /api/v1/ping` 能看到 `X-Request-ID` 头；日志用 `jq` 能查单条请求；压测数据达标。

---

## M9 — 部署上线 + 答辩资料（1 天）

> 目标：上线、跑通、写文档。

### 大模块结构

```
M9/
├── M9.1 云服务器准备
├── M9.2 一键部署脚本
├── M9.3 HTTPS 证书
├── M9.4 数据库备份
├── M9.5 监控告警
├── M9.6 README
├── M9.7 演示 PPT
└── M9.8 演示脚本
```

### 叶子任务

- [ ] **M9.1 云服务器准备**（30 min）
  - 学生机（阿里云/腾讯云 2C4G 即可）
  - 安装 Docker + Docker Compose
  - 安全组开放 80/443

- [ ] **M9.2 一键部署脚本** `deploy/deploy.sh`（30 min）
  - `git pull` → `cp .env.example .env`（运维填密钥）→ `docker compose pull` → `docker compose up -d` → `alembic upgrade head` → `python -m scripts.seed`

- [ ] **M9.3 HTTPS 证书**（30 min）
  - 申请域名 → Let's Encrypt 免费证书
  - Nginx 配 SSL

- [ ] **M9.4 数据库备份** `deploy/backup.sh`（30 min）
  - 每天凌晨 3 点 mysqldump，保留 7 天
  - crontab：`0 3 * * * /opt/garbage/deploy/backup.sh`

- [ ] **M9.5 监控告警**（30 min）
  - `/metrics` 对接云监控
  - 关键告警：5xx 比例 > 5% / 磁盘 > 80%

- [ ] **M9.6 README**（30 min）
  - 项目介绍 / 架构图 / 一键启动命令 / 测试账号 / 常见问题

- [ ] **M9.7 演示 PPT**（1 h，10 页）
  - 1 背景与目标
  - 2 需求分析
  - 3 架构图
  - 4 AI 链路时序图
  - 5 数据库 ER
  - 6-7 界面截图（前台 + 后台）
  - 8 准确率与性能
  - 9 部署与备份
  - 10 总结与展望

- [ ] **M9.8 演示脚本** `docs/演示.md`（30 min）
  - 5 分钟走完：注册 → 拍照（2 张）→ 看结果 → 看历史 → 进后台审核 LLM 补全条目

**验收**：外网能访问 `https://your-domain.com/`；演示 PPT 能 5 分钟内讲完。

---

## 附录 A：分工建议（2 人）

| 模块 | 赵海燕 | 张亚菲 |
|------|--------|--------|
| M1 | Docker Compose + Nginx | 前台/后台 SPA 骨架 |
| M2 | config / security / exceptions | schemas / utils / 中间件 |
| M3 | ORM + Alembic + Repository | seed 脚本 |
| M4 | AI 客户端（VL + LLM）| Prompt 模板 + 单元测试 |
| M5 | 后台 API + Service | 后台 SPA |
| M6 | 前台 API + Service | 前台 SPA |
| M7 | Recognition Service | 联调 + 测试 |
| M8 | 缓存 / 限流 / 安全 | 压测 / 异常降级 |
| M9 | 部署 + 备份 | 文档 + PPT |

## 附录 B：风险与对策

| 风险 | 影响 | 对策 |
|------|------|------|
| 通义 API 限流或超时 | 识别失败 | 重试 2 次 + 降级文案 + 监控告警 |
| 准确率 < 70% | 不达标 | 预置 100+ 条样例 + 收集反馈 + 调 prompt |
| 云服务器性能不够 | p95 > 5s | 选 2C4G / 加 Redis / VL 改小图 |
| 团队成员时间冲突 | 延期 | 任务按"每日可完成"切，任意模块可独立演示 |

## 附录 C：里程碑

| 时间 | 里程碑 |
|------|--------|
| Day 1 EOD | M1 + M2 跑通 |
| Day 2 EOD | M3 跑通，9 张表 + 预置数据 |
| Day 4 EOD | M4 + M5 跑通，后台能管数据 |
| Day 5 EOD | M6 跑通，前台能用 |
| Day 6 EOD | M7 跑通，识别全链路通 |
| Day 7 EOD | M8 跑通，非功能达标 |
| Day 8 EOD | **M9 部署上线 + 答辩 PPT ready** |
