# 智能垃圾分类指导系统 — 设计说明书

| 项 | 内容 |
|----|------|
| 文档版本 | v1.0 |
| 编写日期 | 2026-06-22 |
| 关联需求文档 | `2026-06-22-intelligent-garbage-classification-SRS.md` |
| 课程 | 计科234 软件工程 |
| 成员 | 赵海燕、张亚菲 |
| 指导老师 | 郭晓娟 |

---

## 目录

1. [设计目标与原则](#1-设计目标与原则)
2. [系统架构总览](#2-系统架构总览)
3. [模块划分与分层](#3-模块划分与分层)
4. [数据库设计](#4-数据库设计)
5. [API 设计](#5-api-设计)
6. [AI 集成链路设计](#6-ai-集成链路设计)
7. [关键流程](#7-关键流程)
8. [部署架构](#8-部署架构)
9. [非功能设计](#9-非功能设计)
10. [附录：环境变量与关键 Prompt](#10-附录环境变量与关键-prompt)

---

## 1. 设计目标与原则

### 1.1 设计目标

把 SRS 中明确的需求**翻译成可落地的工程设计**：

- 给出可执行的**系统架构**（前后端分离、容器化部署）
- 定义**模块边界**（api / service / repository / model / schema 五层）
- 给出**9 张表的库表结构**与 ER 关系
- 给出**REST API 端点**与请求/响应规范
- 设计**AI 集成核心链路**：DB 查 → 缺则 LLM 补全入库（自学习）
- 给出**关键流程的时序**与异常分支
- 给出**Docker Compose 部署蓝图**
- 给出**缓存、日志、安全、监控**等非功能设计

### 1.2 设计原则

| 原则 | 体现 |
|------|------|
| 简单胜过复杂 | 单体 FastAPI + 同步响应，不引入 Celery/微服务 |
| 数据驱动 | 自学习机制：用户用过的说法自动沉淀为别名 |
| 类型安全 | Pydantic 全量校验，LLM 输出必须符合 Schema |
| 可观测 | 结构化 JSON 日志，每请求带 request_id |
| 部署即代码 | 一份 `docker-compose.yml` 一键起，零手工运维 |
| 答辩友好 | 架构一张图讲清，AI 链路一张时序图讲清 |

---

## 2. 系统架构总览

### 2.1 部署拓扑图

```
┌─────────────────────────────────────────────────────────────┐
│  云服务器（学生机/便宜云）                                    │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  Docker Compose                                       │  │
│  │                                                       │  │
│  │  ┌──────────┐   ┌──────────────────┐  ┌──────────┐  │  │
│  │  │  Nginx   │──▶│  FastAPI 容器    │  │  MySQL   │  │  │
│  │  │  (反向代理│   │  (uvicorn)       │─▶│  8.0     │  │  │
│  │  │  + 静态) │   │                  │  │          │  │  │
│  │  └────▲─────┘   │  ┌────────────┐  │  └──────────┘  │  │
│  │       │         │  │ Redis 容器  │  │                │  │
│  │       │         │  │ (缓存/限流) │  │                │  │
│  │       │         │  └────────────┘  │                │  │
│  │  ┌────┴────┐    └────────┬─────────┘                │  │
│  │  │ Vue 前台│             │                            │  │
│  │  │ 静态文件│             │                            │  │
│  │  └─────────┘             │                            │  │
│  │  ┌─────────┐             │                            │  │
│  │  │ Vue 后台│             │                            │  │
│  │  │ 静态文件│             │                            │  │
│  │  └─────────┘             │                            │  │
│  └───────────────────────────────────────────────────────┘  │
└────────────────┬──────────────────────────────────┬─────────┘
                 │                                  │
                 ▼                                  ▼
        ┌─────────────────┐               ┌──────────────────┐
        │ 通义千问 VL API  │               │ 通义千问 LLM API │
        │  (图像识别)      │               │ (名称规范化+补全)│
        └─────────────────┘               └──────────────────┘
                 │
                 ▼
        ┌─────────────────┐
        │ 阿里云 OSS       │
        │  (用户图片)      │
        └─────────────────┘
```

### 2.2 技术栈定版

| 层 | 技术 | 用途 |
|----|------|------|
| 前端框架 | Vue 3 + Vite + TypeScript | 前台 / 后台两个独立 SPA |
| UI 库 | Element Plus | PC 后台表格/表单 |
| 移动适配 | Vant（可选） / 自适应 CSS | H5 |
| 后端框架 | FastAPI + Pydantic + Uvicorn | REST API |
| ORM | SQLAlchemy 2.0 + Alembic | 数据库访问 + 迁移 |
| 数据库 | MySQL 8.0 | 业务数据 |
| 缓存 | Redis 7 | 会话、限流、城市分类标准缓存 |
| 文件存储 | 阿里云 OSS | 用户拍照图片 |
| AI 识别 | 通义千问 VL（qwen-vl-plus） | 图像 → 物体名 + 候选名 |
| AI 文本 | 通义千问 LLM（qwen-plus） | 名称规范化 + 详情补全 |
| 部署 | Docker Compose | 一键起 4 个容器 |
| 反向代理 | Nginx | 静态托管、API 反代 |

### 2.3 关键设计原则

1. **前后端分离**：Vue SPA 走 Nginx，API 走 FastAPI
2. **模块化分层**：api / service / repository / model / schema 五层
3. **AI 协同**：DB 查 → 缺则 LLM 补全入库（自学习）
4. **缓存先行**：城市分类标准、垃圾条目详情常驻 Redis
5. **同步响应**：拍照/查询 ≤5s 内一次返回（不引入 Celery）
6. **JWT 无状态**：前台 / 后台两套 JWT，不互通

---

## 3. 模块划分与分层

### 3.1 后端模块树（FastAPI）

```
backend/
├── app/
│   ├── main.py                      # FastAPI 入口
│   ├── core/                        # 核心：配置、安全、依赖注入
│   │   ├── config.py                # 配置读取（pydantic-settings）
│   │   ├── security.py              # JWT 签发/校验、密码哈希
│   │   ├── deps.py                  # 公共依赖（current_user, db, redis）
│   │   └── exceptions.py            # 统一异常类
│   ├── api/                         # 路由层（薄）
│   │   ├── v1/
│   │   │   ├── frontend/            # 前台用户 API
│   │   │   │   ├── auth.py          # 注册、登录、刷新
│   │   │   │   ├── recognize.py     # 拍照识别、文字查询
│   │   │   │   ├── history.py       # 历史记录
│   │   │   │   ├── city.py          # 获取可选城市
│   │   │   │   └── feedback.py      # 意见反馈
│   │   │   └── backend/             # 后台管理 API
│   │   │       ├── admin_auth.py
│   │   │       ├── city.py          # 城市 CRUD
│   │   │       ├── category.py      # 分类标准 CRUD
│   │   │       ├── item.py          # 垃圾条目 CRUD / 审核
│   │   │       ├── feedback.py      # 反馈查看 / 处理
│   │   │       └── stats.py         # 统计面板
│   │   └── router.py                # 统一挂载
│   ├── services/                    # 业务逻辑层（厚）
│   │   ├── user_service.py
│   │   ├── recognition_service.py   # 核心：DB 查 → LLM 补全
│   │   ├── history_service.py
│   │   ├── city_service.py
│   │   ├── category_service.py
│   │   ├── item_service.py
│   │   ├── feedback_service.py
│   │   └── ai/
│   │       ├── qwen_vl.py           # VL 客户端（图像识别）
│   │       ├── qwen_llm.py          # LLM 客户端（规范化+补全）
│   │       └── prompts.py           # Prompt 模板（JSON Schema）
│   ├── repositories/                # 数据访问层
│   │   ├── user_repo.py
│   │   ├── admin_repo.py
│   │   ├── city_repo.py
│   │   ├── category_repo.py
│   │   ├── item_repo.py
│   │   ├── item_alias_repo.py
│   │   ├── history_repo.py
│   │   ├── feedback_repo.py
│   │   └── audit_log_repo.py
│   ├── models/                      # SQLAlchemy ORM 模型
│   │   ├── base.py
│   │   ├── user.py
│   │   ├── admin.py
│   │   ├── city.py
│   │   ├── category.py
│   │   ├── item.py
│   │   ├── item_alias.py
│   │   ├── history.py
│   │   ├── feedback.py
│   │   └── audit_log.py
│   ├── schemas/                     # Pydantic 请求/响应模型
│   │   ├── auth.py
│   │   ├── recognition.py
│   │   ├── history.py
│   │   ├── city.py
│   │   ├── item.py
│   │   ├── feedback.py
│   │   └── llm_outputs.py           # LLM 输出 Schema（强校验）
│   ├── db/                          # 数据库基础设施
│   │   ├── session.py               # SessionLocal、engine
│   │   ├── redis_client.py
│   │   └── base.py
│   └── utils/                       # 工具
│       ├── oss.py                   # 阿里云 OSS 客户端
│       ├── cache.py                 # Redis 装饰器
│       ├── throttle.py              # 限流
│       └── logger.py
├── alembic/                         # 数据库迁移
├── tests/                           # pytest
├── scripts/                         # 初始化脚本（创建城市/分类/示例条目）
├── Dockerfile
├── requirements.txt
└── pyproject.toml
```

### 3.2 分层职责

| 层 | 职责 | 不做的事 |
|----|------|----------|
| **api/** | 解析参数、调用 service、返回响应 | 不写业务逻辑 |
| **services/** | 业务编排、事务控制、跨实体协调、AI 调用 | 不直接写 SQL |
| **repositories/** | 数据库 CRUD、查询构造 | 不写业务规则 |
| **models/** | 表结构定义 | 不含业务逻辑 |
| **schemas/** | 入参出参校验、序列化 | 不调 service |

**调用方向**：`api → service → repository → model`，反向不可达。

### 3.3 前端模块树（前台 + 后台两个 SPA）

```
frontend-user/                       # 前台 SPA
├── src/
│   ├── api/                         # axios 封装 + 接口定义
│   │   ├── request.ts               # axios 实例 + JWT 拦截
│   │   ├── auth.ts
│   │   ├── recognize.ts
│   │   ├── history.ts
│   │   ├── city.ts
│   │   └── feedback.ts
│   ├── views/
│   │   ├── Home.vue                 # 首页（核心入口：拍照/查询）
│   │   ├── Camera.vue               # 拍照识别
│   │   ├── Search.vue               # 文字查询
│   │   ├── Result.vue               # 识别结果展示
│   │   ├── History.vue              # 历史记录列表
│   │   ├── HistoryDetail.vue        # 历史详情（与首次一致）
│   │   ├── Feedback.vue
│   │   ├── Profile.vue
│   │   └── auth/
│   │       ├── Login.vue
│   │       └── Register.vue
│   ├── stores/                      # Pinia
│   │   ├── user.ts                  # 当前用户、token
│   │   └── city.ts                  # 当前选中城市
│   ├── router/
│   ├── components/
│   ├── styles/                      # 浅色 + 绿色环保主题
│   └── main.ts
└── vite.config.ts

frontend-admin/                      # 后台 SPA（结构同前台，仅 views 不同）
└── src/
    ├── api/
    └── views/
        ├── Login.vue
        ├── Dashboard.vue            # 统计面板
        ├── CityManage.vue
        ├── CategoryManage.vue
        ├── ItemManage.vue           # 垃圾条目（含 LLM 补全审核）
        ├── FeedbackManage.vue
        └── AuditLog.vue
```

### 3.4 跨模块复用

- `frontend-user` 和 `frontend-admin` 互不复用代码（两套独立 SPA）
- 共享常量（API_BASE_URL、主题色）通过环境变量注入
- 后台 `api/backend/*` 路由与前台 `api/frontend/*` 物理隔离，挂载在同一 FastAPI 实例的不同前缀下

---

## 4. 数据库设计

### 4.1 ER 总览

```
┌─────────┐         ┌───────────┐         ┌────────────┐
│  users  │────┬───▶│ histories │◀──┐     │ feedbacks  │
│  (前台) │    │    └───────────┘   │     └────────────┘
└─────────┘    │                    │            ▲
               │                    │            │
               │    ┌──────────┐    │     ┌──────┴──────┐
               │    │  items   │────┘     │   users     │
               │    │ (垃圾)   │          └─────────────┘
               │    └────┬─────┘
               │         │ 1:N
               │         ▼
               │    ┌──────────────┐
               │    │item_aliases  │  (别名：吃剩的苹果核 → 苹果核)
               │    └──────────────┘
               │
               │    ┌──────────┐
               │    │  cities  │──── N:1 ──▶ categories (每城市 4 类)
               │    └──────────┘
               │         │ 1:N
               │         ▼
               │    ┌──────────┐
               │    │  items   │── (city_id, category_id 双外键)
               │    └──────────┘
               │
               │    ┌─────────┐
               └────│ admins  │── 1:N ──▶ audit_logs (后台操作)
                    └─────────┘
```

### 4.2 表清单（9 张）

| # | 表名 | 用途 | 关键字段 |
|---|------|------|----------|
| 1 | `users` | 前台用户 | id, username, password_hash, phone, email, current_city_id, enabled, created_at |
| 2 | `admins` | 后台管理员（预开通） | id, username, password_hash, role, enabled, last_login_at, created_at |
| 3 | `cities` | 城市 | id, name, code, enabled, sort_order |
| 4 | `categories` | 分类标准 | id, city_id, name, code, color, sort_order |
| 5 | `items` | 垃圾条目（核心） | id, canonical_name, city_id, category_id, definition, processing_method, disposal_notes, source, verified, created_at, updated_at |
| 6 | `item_aliases` | 垃圾别名 | id, item_id, alias_name |
| 7 | `histories` | 用户历史 | id, user_id, query_type, query_text, image_url, result_json, created_at |
| 8 | `feedbacks` | 用户反馈 | id, user_id, content, contact, image_urls, status, reply, reply_at, replied_by_admin_id, created_at |
| 9 | `audit_logs` | 后台操作日志 | id, admin_id, action, target_type, target_id, payload, created_at |

> **字段补注（v1.1 补全，对齐 SRS §UC-07 / §UC-11 / §UC-13）：**
> - `users.enabled`：管理员可在后台启停用户（SRS UC-11）
> - `admins.enabled`：对称字段，便于将来多管理员场景下做"停用某个管理员"
> - `feedbacks.image_urls`：JSON 数组，存 SRS UC-07 提到的 ≤3 张图片 URL（OSS key）
> - `feedbacks.reply` + `reply_at` + `replied_by_admin_id`：SRS UC-13 管理员回复内容
> - `feedbacks.status` 取值：`pending`（未处理）→ `processing`（处理中）→ `resolved`（已处理），枚举值由 M5 service 层用 Pydantic `Literal` 强校验

### 4.3 核心表 DDL 草案

```sql
-- 前台用户
CREATE TABLE users (
  id               INT PRIMARY KEY AUTO_INCREMENT,
  username         VARCHAR(64)  NOT NULL UNIQUE,
  password_hash    VARCHAR(128) NOT NULL,
  phone            VARCHAR(20)  NULL,
  email            VARCHAR(128) NULL,
  current_city_id  INT          NULL,
  enabled          BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at       DATETIME     NOT NULL,
  FOREIGN KEY (current_city_id) REFERENCES cities(id)
);

-- 后台管理员
CREATE TABLE admins (
  id             INT PRIMARY KEY AUTO_INCREMENT,
  username       VARCHAR(64)  NOT NULL UNIQUE,
  password_hash  VARCHAR(128) NOT NULL,
  role           VARCHAR(32)  NOT NULL DEFAULT 'operator',
  enabled        BOOLEAN      NOT NULL DEFAULT TRUE,
  last_login_at  DATETIME     NULL,
  created_at     DATETIME     NOT NULL
);

-- 城市
CREATE TABLE cities (
  id          INT PRIMARY KEY AUTO_INCREMENT,
  name        VARCHAR(32)  NOT NULL,
  code        VARCHAR(16)  NOT NULL UNIQUE,
  enabled     BOOLEAN      NOT NULL DEFAULT TRUE,
  sort_order  INT          NOT NULL DEFAULT 0
);

-- 分类标准（每城市 4 类）
CREATE TABLE categories (
  id          INT PRIMARY KEY AUTO_INCREMENT,
  city_id     INT  NOT NULL,
  name        VARCHAR(32)  NOT NULL,
  code        VARCHAR(16)  NOT NULL,           -- recyclable / hazardous / wet / dry
  color       VARCHAR(16)  NOT NULL,
  sort_order  INT          NOT NULL DEFAULT 0,
  UNIQUE KEY uk_city_code (city_id, code),
  FOREIGN KEY (city_id) REFERENCES cities(id)
);

-- 垃圾条目（核心）
CREATE TABLE items (
  id                 INT PRIMARY KEY AUTO_INCREMENT,
  canonical_name     VARCHAR(64)  NOT NULL,
  city_id            INT          NOT NULL,
  category_id        INT          NOT NULL,
  definition         TEXT         NOT NULL,
  processing_method  TEXT         NOT NULL,
  disposal_notes     TEXT         NULL,
  source             ENUM('manual','llm') NOT NULL,
  verified           BOOLEAN      NOT NULL DEFAULT FALSE,
  created_at         DATETIME     NOT NULL,
  updated_at         DATETIME     NOT NULL,
  FOREIGN KEY (city_id)     REFERENCES cities(id),
  FOREIGN KEY (category_id) REFERENCES categories(id),
  INDEX idx_canonical (canonical_name),
  INDEX idx_city_category (city_id, category_id)
);

-- 别名
CREATE TABLE item_aliases (
  id          INT PRIMARY KEY AUTO_INCREMENT,
  item_id     INT NOT NULL,
  alias_name  VARCHAR(64) NOT NULL,
  FOREIGN KEY (item_id) REFERENCES items(id),
  UNIQUE KEY uk_alias (alias_name)
);

-- 用户历史
CREATE TABLE histories (
  id           INT PRIMARY KEY AUTO_INCREMENT,
  user_id      INT          NOT NULL,
  query_type   ENUM('photo','text') NOT NULL,
  query_text   VARCHAR(128) NULL,
  image_url    VARCHAR(255) NULL,
  result_json  JSON         NOT NULL,
  created_at   DATETIME     NOT NULL,
  FOREIGN KEY (user_id) REFERENCES users(id),
  INDEX idx_user_time (user_id, created_at DESC)
);

-- 后台操作日志
CREATE TABLE audit_logs (
  id           INT PRIMARY KEY AUTO_INCREMENT,
  admin_id     INT          NOT NULL,
  action       VARCHAR(32)  NOT NULL,
  target_type  VARCHAR(32)  NOT NULL,
  target_id    INT          NULL,
  payload      JSON         NULL,
  created_at   DATETIME     NOT NULL,
  FOREIGN KEY (admin_id) REFERENCES admins(id),
  INDEX idx_admin_time (admin_id, created_at DESC)
);

-- 用户反馈（含图片 + 管理员回复）
CREATE TABLE feedbacks (
  id                   INT PRIMARY KEY AUTO_INCREMENT,
  user_id              INT          NOT NULL,
  content              TEXT         NOT NULL,
  contact              VARCHAR(128) NOT NULL DEFAULT '',
  image_urls           JSON         NULL,              -- 最多 3 张图片 URL 列表（SRS UC-07）
  status               VARCHAR(16)  NOT NULL DEFAULT 'pending',  -- pending/processing/resolved
  reply                TEXT         NULL,              -- 管理员回复（SRS UC-13）
  reply_at             DATETIME     NULL,
  replied_by_admin_id  INT          NULL,
  created_at           DATETIME     NOT NULL,
  FOREIGN KEY (user_id)             REFERENCES users(id),
  FOREIGN KEY (replied_by_admin_id) REFERENCES admins(id),
  INDEX idx_feedbacks_status_time (status, created_at DESC)
);
```

### 4.4 关键设计说明

1. **同一物品不同城市分类不同**：`items` 表用 `(city_id, category_id)` 双外键。例如 `苹果核@上海→湿垃圾`、`苹果核@北京→厨余垃圾` 是两条独立行。
2. **LLM 补全条目**：`source='llm' + verified=false`，后台 `ItemManage.vue` 待审核列表，审核通过后 `verified=true`。
3. **历史存全量 JSON**：`result_json` 存识别时返回的完整 payload，用户删除历史时直接物理删除该行。
4. **识别日志合并入历史**：MVP 不单独建 `recognition_logs` 表；后台若需分析，从 `histories` 反查即可。
5. **别名自动沉淀（自学习核心）**：每次 LLM 规范化后，把"用户原说法 → 规范名"这一对自动写进 `item_aliases`：

```python
# 伪代码（app/services/recognition_service.py）
canonical = await llm_normalize(user_input)
item = await repo.find_by_name_or_alias(canonical)
if not item:
    item = await llm_complete(canonical, city_id)  # LLM 补全
    await repo.save(item)
# ⭐ 自动沉淀：用过即入库
if user_input != canonical:
    await repo.add_alias(item.id, user_input)
```

**效果**：用户用一次，"吃剩的苹果核" 就被永久记成"苹果核"的别名，下次免调 LLM 规范化。

---

## 5. API 设计

### 5.1 REST 风格规范

| 维度 | 约定 |
|------|------|
| 路径前缀 | 前台 `/api/v1/frontend/*`；后台 `/api/v1/backend/*` |
| 命名 | 资源用复数名词：`/cities`、`/items`、`/histories` |
| HTTP 方法 | `GET` 查 / `POST` 建 / `PUT` 改 / `DELETE` 删 |
| 状态码 | 200 成功 / 201 创建 / 400 参数错 / 401 未登录 / 403 无权限 / 404 不存在 / 409 冲突 / 500 服务错 |
| 分页 | `?page=1&page_size=20`，响应里带 `total`、`page`、`page_size` |
| 鉴权 | 除登录/注册外，所有接口 Header 带 `Authorization: Bearer <jwt>` |
| 时间格式 | ISO 8601 字符串（`2026-06-22T10:30:00+08:00`） |
| 错误格式 | 统一 `{ "code": 4000, "message": "参数错误", "detail": {...} }` |

### 5.2 前台 API 端点

| 方法 | 路径 | 鉴权 | 用途 | 对应 SRS 用例 |
|------|------|------|------|---------------|
| POST | `/auth/register` | ❌ | 注册 | UC-01 |
| POST | `/auth/login` | ❌ | 登录 | UC-01 |
| POST | `/auth/refresh` | ✅ | 刷新 token | — |
| GET | `/auth/me` | ✅ | 当前用户信息 | — |
| GET | `/cities` | ❌ | 列出已开通城市 | UC-12 |
| POST | `/recognize/photo` | ✅ | 拍照识别 | UC-02 |
| POST | `/recognize/text` | ✅ | 文字查询 | UC-03 |
| GET | `/histories` | ✅ | 历史记录列表 | UC-06 |
| GET | `/histories/{id}` | ✅ | 历史详情 | UC-06 |
| DELETE | `/histories/{id}` | ✅ | 删除历史 | UC-06 |
| POST | `/feedback` | ✅ | 提交反馈 | UC-13 |

### 5.3 后台 API 端点

| 方法 | 路径 | 鉴权 | 用途 |
|------|------|------|------|
| POST | `/auth/login` | ❌ | 管理员登录 |
| GET | `/auth/me` | ✅ | 当前管理员 |
| GET/POST | `/cities` | ✅ | 城市列表 / 新建 |
| PUT/DELETE | `/cities/{id}` | ✅ | 城市改 / 删 / 启停 |
| GET/POST | `/categories` | ✅ | 分类列表 / 新建 |
| PUT/DELETE | `/categories/{id}` | ✅ | 分类改 / 删 |
| GET/POST | `/items` | ✅ | 垃圾条目列表（带筛选）/ 新建 |
| GET/PUT/DELETE | `/items/{id}` | ✅ | 详情 / 改 / 删 |
| GET | `/items/pending` | ✅ | LLM 补全待审核列表 |
| POST | `/items/{id}/verify` | ✅ | 审核通过/驳回 |
| GET | `/feedbacks` | ✅ | 反馈列表 |
| PUT | `/feedbacks/{id}` | ✅ | 标记处理 |
| GET | `/stats/dashboard` | ✅ | 仪表盘数据 |
| GET | `/audit-logs` | ✅ | 操作日志 |

### 5.4 关键接口的请求/响应 schema

#### POST `/recognize/photo`（拍照识别）

```http
POST /api/v1/frontend/recognize/photo
Authorization: Bearer <jwt>
Content-Type: multipart/form-data

file: <image binary>
```

```json
{
  "code": 2000,
  "data": {
    "query_type": "photo",
    "city": "上海",
    "items": [
      {
        "name": "苹果核",
        "image": "https://xxx.oss-cn-shanghai.aliyuncs.com/2026-06-22/abc.jpg",
        "category": "厨余垃圾",
        "category_color": "#8BC34A",
        "definition": "水果食用后的果核残余",
        "processing_method": "沥干水分后投放",
        "disposal_notes": "请沥干后投入绿色桶"
      }
    ],
    "recognition_time_ms": 3200,
    "history_id": 1024
  }
}
```

#### POST `/recognize/text`（文字查询）

```http
POST /api/v1/frontend/recognize/text
Authorization: Bearer <jwt>
Content-Type: application/json

{ "text": "吃剩的苹果核" }
```

响应结构同上，`items` 数组最多 1 个。

#### GET `/histories`（历史列表）

```
?page=1&page_size=20&keyword=苹果
```

```json
{
  "code": 2000,
  "data": {
    "total": 53,
    "page": 1,
    "page_size": 20,
    "items": [
      {
        "id": 1024,
        "query_type": "photo",
        "thumbnail": "https://xxx.oss/.../thumb.jpg",
        "preview": "苹果核 / 厨余垃圾",
        "created_at": "2026-06-22T10:30:00+08:00"
      }
    ]
  }
}
```

### 5.5 错误码

| 业务码 | HTTP | 含义 |
|--------|------|------|
| `2000` | 200 | 成功 |
| `4000` | 400 | 参数校验失败 |
| `4010` | 401 | 未登录或 token 无效 |
| `4030` | 403 | 权限不足 |
| `4040` | 404 | 资源不存在 |
| `4090` | 409 | 资源冲突（如用户名重复） |
| `4290` | 429 | 限流触发 |
| `5000` | 500 | 服务错误（LLM/VL/OSS 失败等归此） |
| `5030` | 503 | 维护中 |

**命名规则**：`{3位HTTP码}{0}` = 4 位业务码。LLM/VL/OSS 等子错误都归在 `5000` 的 `message` 里区分。

### 5.6 限流策略

| 接口 | 限流维度 | 阈值 |
|------|----------|------|
| `/auth/login` | IP | 5 次/分钟 |
| `/recognize/*` | user_id | 30 次/小时（防滥用 + 控制 LLM 成本） |
| `/feedback` | user_id | 5 次/小时 |
| 其他 | — | 不限 |

用 `slowapi`（基于 Redis 的 FastAPI 限流中间件）。

---

## 6. AI 集成链路设计

### 6.1 总体流程

```
┌──────────────────────────────────────────────────────────────────┐
│                   拍照识别 Pipeline                              │
│                                                                  │
│  ┌─────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐   │
│  │ 上传图片│───▶│ ① VL识别 │───▶│② 名称规范 │───▶│ ③ DB 查  │   │
│  │  →OSS   │    │ (qwen-VL) │    │  (LLM)   │    │ items+   │   │
│  └─────────┘    └──────────┘    └──────────┘    │ aliases  │   │
│                                                  └────┬─────┘   │
│                                                       │         │
│                              ┌─── 全部命中 ───┐      │         │
│                              │                │      │         │
│                              ▼                ▼      ▼         │
│                        ┌──────────┐    ┌──────────┐  ④ 补全     │
│                        │ ⑤ 写历史  │◀──│ ⑥ 拼装响应│◀──┤(LLM)    │
│                        └──────────┘    └──────────┘  ⑤ 入库     │
│                                                       (待审)   │
│                                                                  │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐                   │
│  │ 文字查询  │───▶│② 名称规范 │───▶│ ③ DB 查  │   (相同链路)    │
│  └──────────┘    └──────────┘    └──────────┘                   │
└──────────────────────────────────────────────────────────────────┘
```

### 6.2 步骤详解

#### ① VL 图像识别（仅拍照路径）

**调用**：`qwen-vl-plus`  
**输入**：用户上传图片的 OSS URL  
**Prompt**：
```
请识别图片中的所有垃圾物品，输出 JSON 数组：
[{"name": "物体名", "confidence": 0.0~1.0}]

规则：
- 只输出明确可识别的物体
- 同一物体只出现一次
- 不确定的不输出
- 仅输出 JSON，无其他说明
```

**输出示例**：
```json
[
  {"name": "苹果核", "confidence": 0.92},
  {"name": "塑料袋", "confidence": 0.85}
]
```

#### ② LLM 名称规范化

**调用**：`qwen-plus`  
**输入**：① 的输出（拍照） 或 用户原文（文字查询）  
**Prompt**：
```
请将以下用户输入的物品名称规范化，输出对应的"标准名"：
输入：["吃剩的苹果核", "烂苹果"]
输出：["苹果核", "烂苹果"]

规则：
- 去除"吃剩的"、"用过的"等状态描述
- 合并同义/同物不同名（"果核"+"苹果核"→"苹果核"）
- 输出 JSON 数组，与输入等长，按顺序对应
- 仅输出 JSON，无其他说明
```

**缓存**：Redis 缓存 `原始名 → 规范名`（TTL 7 天），降低重复 LLM 调用。

#### ③ DB 精确查询

对每个规范名并行查询：

```sql
SELECT i.*, c.name AS category_name, c.color AS category_color
FROM items i
JOIN categories c ON c.id = i.category_id
WHERE i.city_id = :user_city_id
  AND (i.canonical_name = :name
       OR i.id IN (SELECT item_id FROM item_aliases WHERE alias_name = :name))
```

**结果分两种**：
- 命中 → 取该条记录的完整信息
- 未命中 → 进入 ④ 补全

#### ④ LLM 详情补全（仅未命中时）

**调用**：`qwen-plus`  
**输入**：规范名 + 用户当前城市 + 该城市的 4 类分类清单  
**Prompt**：
```
请为以下垃圾物品生成分类指导信息：
物品名：苹果核
城市：上海
分类标准（4 选 1）：可回收物 / 有害垃圾 / 湿垃圾 / 干垃圾

输出 JSON：
{
  "category_code": "wet",
  "definition": "水果食用后的果核残余",
  "processing_method": "沥干水分后投入湿垃圾桶",
  "disposal_notes": "请沥干后投放，避免与包装袋混投"
}

规则：
- 严格按照指定城市的分类标准
- 投放方式要具体可操作
- 仅输出 JSON，无其他说明
```

**category_code 枚举**：`recyclable` / `hazardous` / `wet` / `dry`（与服务端 categories.code 严格对齐）。

#### ⑤ 拼装响应

- 命中：直接用 DB 中的 `category_name`、`category_color` 等
- 补全：用 LLM 返回的 `category_code` 反查 categories 表拿 `name` + `color`

#### ⑥ 写入历史

无论命中还是补全，都把完整 `result_json` 写入 `histories` 表。

#### ⑦ 自动沉淀（关键创新）

```
对于每一个"用户原始输入 → 规范名"的映射：
- 若原始名 ≠ 规范名 且 aliases 表中不存在
  → 写入 item_aliases（item_id, alias_name）
- 无论是命中还是补全路径，都执行
```

### 6.3 时序图（拍照识别路径）

```
用户    前端     FastAPI    VL API    LLM API    MySQL    Redis    OSS
 │       │         │         │          │         │        │       │
 │ 拍照  │         │         │          │         │        │       │
 │──────▶│         │         │          │         │        │       │
 │       │ 上传图片 │         │          │         │        │       │
 │       │────────▶│         │          │         │        │       │
 │       │         │ OSS 上传 │          │         │        │       │
 │       │         │───────────────────────────────────────▶│       │
 │       │         │◀──────────────────────────────────────│       │
 │       │         │   image_url                          │       │
 │       │         │         │          │         │        │       │
 │       │         │ VL 调用 │          │         │        │       │
 │       │         │────────▶│          │         │        │       │
 │       │         │◀────────│          │         │        │       │
 │       │         │  items[]          │         │        │       │
 │       │         │                    │         │        │       │
 │       │         │ 名称规范化         │         │        │       │
 │       │         │───────────────────▶│         │        │       │
 │       │         │◀───────────────────│         │        │       │
 │       │         │  canonical[]       │         │        │       │
 │       │         │                    │         │        │       │
 │       │         │ 并行:              │         │        │       │
 │       │         │  ├─ DB 查 (city, name)        │        │       │
 │       │         │  ├─ 规范化缓存查              │───▶│       │
 │       │         │  │           │         │        │       │
 │       │         │  ├─ 命中 ──▶ 拼装              │        │       │
 │       │         │  └─ 未命中 ─▶ LLM 补全        │        │       │
 │       │         │                    │         │        │       │
 │       │         │  写历史 + 写别名               │        │       │
 │       │         │───────────────────────────────────▶│       │
 │       │         │                    │         │        │       │
 │ 展示  │         │                    │         │        │       │
 │◀──────│◀────────│                    │         │        │       │
```

### 6.4 性能预算（5s SLA）

| 步骤 | 单次耗时 | 备注 |
|------|----------|------|
| OSS 上传 | 0.3s | |
| ① VL 识别 | 1.5s | 固定 1 次 |
| ② 名称规范化 | 0.5s | 多物品批处理 1 次 |
| ③ DB 查询（命中） | 0.05s | N 个物品并行 |
| ④ LLM 补全（未命中） | 1.5s | 多个未命中时并行 |
| 拼装 + 写历史 | 0.1s | |
| **合计（命中）** | **~2.5s** | ✅ |
| **合计（未命中 1 个）** | **~4s** | ✅ |
| **合计（未命中 3 个）** | **~4.5s** | ✅（并行） |

### 6.5 结构化输出 + 强校验

**核心原则**：LLM 输出 = JSON，**不符合 Schema 的输出 = 错误输出**，必须拒绝重试。

#### 6.5.1 通义千问 JSON 模式

调用时强制 `response_format={"type": "json_object"}`：

```python
response = await qwen_client.chat(
    model="qwen-plus",
    messages=[{"role": "user", "content": prompt}],
    response_format={"type": "json_object"},  # ⭐ 强制 JSON 输出
    temperature=0.2,  # 低温度，结果更稳定
)
```

#### 6.5.2 Pydantic Schema 定义

每个 LLM 调用点都有对应的 Pydantic 模型做出口校验（`app/schemas/llm_outputs.py`）：

```python
class VLItem(BaseModel):
    name: str = Field(..., min_length=1, max_length=32)
    confidence: float = Field(..., ge=0.0, le=1.0)

class VLOutput(BaseModel):
    items: list[VLItem] = Field(..., min_length=1, max_length=10)


class NormalizationOutput(BaseModel):
    canonical_names: list[str] = Field(..., min_length=1, max_length=10)

    @field_validator("canonical_names")
    @classmethod
    def check_length(cls, v):
        for name in v:
            if not (1 <= len(name) <= 32):
                raise ValueError(f"规范名长度越界: {name}")
        return v


class ItemCompletionOutput(BaseModel):
    category_code: Literal["recyclable", "hazardous", "wet", "dry"]
    definition: str = Field(..., min_length=5, max_length=500)
    processing_method: str = Field(..., min_length=5, max_length=500)
    disposal_notes: str = Field(default="", max_length=500)
```

#### 6.5.3 统一调用入口 + 校验 + 重试

```python
# app/services/ai/qwen_llm.py

class LLMValidationError(Exception): ...

async def call_with_schema(
    prompt: str,
    schema_model: type[BaseModel],
    *,
    max_retries: int = 2,
) -> BaseModel:
    """
    调 LLM → 解析 JSON → Pydantic 校验 → 失败则重试。
    任何一次重试的 prompt 都会追加"上次为什么失败"的反馈。
    """
    last_err: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            raw = await qwen_client.chat(
                model="qwen-plus",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.2,
            )
            data = json.loads(raw)
            return schema_model.model_validate(data)   # ⭐ Pydantic 校验
        except (ValidationError, json.JSONDecodeError) as e:
            last_err = e
            if attempt < max_retries:
                prompt += (
                    f"\n\n[重试提示 {attempt+1}/{max_retries}] "
                    f"上次输出未通过校验：{e}。"
                    f"请重新生成，严格符合 JSON 格式与字段约束。"
                )
                continue
    raise LLMValidationError(f"LLM 输出经 {max_retries+1} 次校验仍不合格: {last_err}")
```

#### 6.5.4 校验失败的处理

| 失败次数 | 处理 |
|----------|------|
| 第 1 次失败 | 自动重试（prompt 加错误反馈） |
| 第 2 次失败 | 自动重试 |
| 第 3 次失败 | 抛 `LLMValidationError` → API 返回 `5000` "服务异常，请稍后重试" |
| **`category_code` 不在枚举内** | 视为致命错，直接 `5000`（不能让 LLM 编造分类） |
| **兜底**：名称规范化连续失败 | 把原文当规范名继续走（避免链路完全断） |

### 6.6 失败处理汇总

| 失败点 | 重试 | 降级 |
|--------|------|------|
| OSS 上传 | 1 次 | `5000` 图片上传失败 |
| VL 调用 | 1 次 | `5000` 图像识别失败，提示改用文字 |
| **LLM 规范化（输出不合 Schema）** | **2 次（每次 prompt 加错误反馈）** | 把原文当规范名 |
| LLM 规范化（超时/网络） | 1 次 | 同上 |
| **LLM 补全（输出不合 Schema）** | **2 次** | `5000` 服务异常 |
| LLM 补全（超时/网络） | 1 次 | `5000` |
| DB 查 | 不重试 | `5000` |
| `category_code` 不在枚举 | **不重试**（致命） | `5000` |

### 6.7 文本查询 Pipeline

文字查询是拍照路径的子集（去掉 ① VL 步骤）：

```
用户输入文字
   ↓
② 名称规范化（LLM）
   ↓
③ DB 查 (item + alias)
   ↓
┌─── 命中 ───┐    ┌─── 未命中 ───┐
│ 拼装 + 写历史 │   │ LLM 补全 + 写历史 │
└─────────────┘    └────────────────┘
   ↓
返回（最多 1 个 item）
```

**SLA**：1.5 ~ 2.5s（远低于 5s 预算）

---

## 7. 关键流程

### 7.1 拍照识别（核心流程）

#### 7.1.1 活动图

```
        ┌─ 用户已登录 + 选了城市
        │
        ▼
   ┌─────────┐    ┌─────────┐    ┌──────────┐
   │ 拍照/选图│───▶│ 上传OSS │───▶│ VL 识别   │
   └─────────┘    └────┬────┘    └─────┬────┘
                       │ image_url      │ items[]
                       │                ▼
                       │         ┌──────────┐
                       │         │ 名称规范化│
                       │         └─────┬────┘
                       │               │ canonical[]
                       │               ▼
                       │         ┌──────────┐
                       │         │  并行处理  │◀─── 缓存查 (Redis)
                       │         └─────┬────┘
                       │               │
                       │    ┌──────────┴──────────┐
                       │    ▼                     ▼
                       │  命中                  未命中
                       │  ┌────────┐         ┌────────┐
                       │  │拼装结果 │         │LLM 补全│
                       │  └───┬────┘         └───┬────┘
                       │      │                  │
                       │      │  拼装 ◀──────────┘
                       │      ▼
                       │ ┌────────┐
                       │ │写历史  │──▶ histories.result_json
                       │ └────┬───┘
                       │      │
                       │      ├─▶ 沉淀别名 (item_aliases)
                       │      │
                       │      ▼
                       │   返回前端
                       │
                       ▼
              异常时: 限流/超时/AI失败 → 5000 提示
```

#### 7.1.2 关键步骤耗时

| 步骤 | 组件 | 耗时 | 数据 |
|------|------|------|------|
| 1 | 前端 → 后端 | 0.3s | `multipart/form-data` 图片 |
| 2 | 后端 → OSS | 0.3s | `image_url` |
| 3 | 后端 → qwen-vl-plus | 1.5s | `items[]` |
| 4 | 后端 → qwen-plus | 0.5s | `canonical[]` |
| 5 | 后端 → MySQL + Redis | 0.05s/个 | item 详情 |
| 6 | 后端 → qwen-plus（仅 miss） | 1.5s/个（并行） | 详情 |
| 7 | 后端 → MySQL | 0.1s | history + alias |
| **总耗时** | — | **2.5 ~ 4.5s** | 全部命中 ~ 全部 miss |

#### 7.1.3 异常分支

```
[OSS 上传失败]      ─▶ 5000 "图片上传失败，请重试"
[VL 调用失败×2]     ─▶ 5000 "图像识别失败，建议改用文字搜索"
[LLM 规范化失败×3]  ─▶ 用原文做规范名，继续走 DB
[LLM 补全失败×3]    ─▶ 5000 "信息生成失败"
[DB 写入失败]       ─▶ 5000 "服务异常"
[限流触发]          ─▶ 4290 "请求过于频繁"
```

### 7.2 文字查询

文字查询是 7.1 的子集，**省去 VL 与 OSS**：

```
用户输入文字
   ↓
② 名称规范化（LLM）
   ↓
③ DB 查 (item + alias)
   ↓
┌─── 命中 ───┐    ┌─── 未命中 ───┐
│ 拼装 + 写历史 │   │ LLM 补全 + 写历史 │
└─────────────┘    └────────────────┘
   ↓
返回（最多 1 个 item）
```

**SLA**：1.5 ~ 2.5s

### 7.3 后台录入 + LLM 补全审核

```
管理员           后台 SPA          FastAPI          MySQL
 │                │                 │               │
 │ 新建条目        │                 │               │
 │───────────────▶│ POST /items     │               │
 │                │────────────────▶│               │
 │                │                 │ INSERT items  │
 │                │                 │──────────────▶│
 │                │                 │ source=manual │
 │                │                 │ verified=true │
 │                │                 │◀──────────────│
 │                │◀────────────────│ 200 OK        │
 │                │                 │               │
 │ 查看待审核     │ GET /items/pending               │
 │───────────────▶│────────────────▶│               │
 │                │                 │ SELECT WHERE  │
 │                │                 │ source=llm     │
 │                │                 │ AND verified=false
 │                │◀────────────────│ 返回列表       │
 │                │                 │               │
 │ 审核通过       │ POST /items/{id}/verify          │
 │───────────────▶│────────────────▶│               │
 │                │                 │ UPDATE verified=true
 │                │                 │──────────────▶│
 │                │◀────────────────│ 200 OK        │
```

**关键点**：
1. 人工录入 `source='manual' + verified=true` 默认
2. LLM 补全条目 `source='llm' + verified=false` 默认
3. 审核通过：下次用户查询该物品直接命中
4. 审核驳回：`verified=false` + 软删除（`enabled=false`）

### 7.4 切换城市（轻流程）

```
用户选择城市
   ↓
更新 Pinia store: userStore.currentCityId
   ↓
下次任何查询自动带 city_id
   ↓
结果页刷新
```

无后端调用，**纯前端状态切换**。

### 7.5 提交意见反馈

```
用户填写反馈内容（≤500 字）
   ↓
POST /feedback  { content, contact? }
   ↓
写 feedbacks 表
   ↓
返回成功 toast
```

---

## 8. 部署架构

### 8.1 Docker Compose 容器清单

| # | 服务名 | 镜像 | 内存限制 | CPU 限制 | 端口（宿主机→容器） |
|---|--------|------|----------|----------|---------------------|
| 1 | `nginx` | nginx:1.25-alpine | 128MB | 0.5 | 80:80 |
| 2 | `fastapi` | 自建（python:3.11-slim） | 512MB | 1.0 | 内网 8000 |
| 3 | `mysql` | mysql:8.0 | 768MB | 1.0 | 内网 3306 |
| 4 | `redis` | redis:7-alpine | 128MB | 0.3 | 内网 6379 |

**合计最大内存**：~1.5GB（学生云 2GB 规格可跑，预留 500MB 给 OS）

### 8.2 目录结构

```
/opt/garbage-classify/                   # 云服务器部署根目录
├── docker-compose.yml
├── .env                                  # 环境变量（不入 git）
├── nginx/
│   ├── nginx.conf
│   └── conf.d/
│       └── default.conf                  # 反向代理 + 静态托管
├── backend/                              # FastAPI 代码
│   ├── Dockerfile
│   ├── app/
│   ├── requirements.txt
│   ├── alembic/
│   ├── scripts/
│   │   └── init_db.py                    # 初始化城市/分类/示例条目
│   └── tests/
├── frontend-user/dist/                   # 编译产物（gitignore）
├── frontend-admin/dist/                  # 编译产物（gitignore）
├── mysql_data/                           # MySQL 数据卷
├── redis_data/                           # Redis 数据卷
└── logs/
    ├── nginx/
    └── fastapi/
```

### 8.3 docker-compose.yml（节选）

```yaml
version: '3.8'

services:
  nginx:
    image: nginx:1.25-alpine
    restart: always
    ports:
      - "80:80"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/conf.d:/etc/nginx/conf.d:ro
      - ./frontend-user/dist:/var/www/frontend-user:ro
      - ./frontend-admin/dist:/var/www/frontend-admin:ro
      - ./logs/nginx:/var/log/nginx
    depends_on:
      fastapi:
        condition: service_healthy
    networks: [appnet]

  fastapi:
    build: ./backend
    restart: always
    env_file: .env
    volumes:
      - ./backend:/app
      - ./logs/fastapi:/app/logs
    depends_on:
      mysql:
        condition: service_healthy
      redis:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 5s
      retries: 3
    networks: [appnet]

  mysql:
    image: mysql:8.0
    restart: always
    environment:
      MYSQL_ROOT_PASSWORD: ${MYSQL_ROOT_PASSWORD}
      MYSQL_DATABASE: ${MYSQL_DATABASE}
      MYSQL_USER: ${MYSQL_USER}
      MYSQL_PASSWORD: ${MYSQL_PASSWORD}
    command: --character-set-server=utf8mb4 --collation-server=utf8mb4_unicode_ci
    volumes:
      - ./mysql_data:/var/lib/mysql
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost"]
      interval: 30s
      timeout: 5s
      retries: 5
    networks: [appnet]

  redis:
    image: redis:7-alpine
    restart: always
    volumes:
      - ./redis_data:/data
    command: redis-server --appendonly yes
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 30s
      timeout: 3s
      retries: 3
    networks: [appnet]

networks:
  appnet:
    driver: bridge
```

### 8.4 Nginx 反向代理关键配置

```nginx
# /etc/nginx/conf.d/default.conf

# 前台用户端
server {
  listen 80;
  server_name user.example.com;

  location / {
    root /var/www/frontend-user;
    try_files $uri $uri/ /index.html;
  }

  location /api/v1/frontend/ {
    proxy_pass http://fastapi:8000/api/v1/frontend/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_read_timeout 10s;
    client_max_body_size 10M;
  }
}

# 后台管理端
server {
  listen 80;
  server_name admin.example.com;

  location / {
    root /var/www/frontend-admin;
    try_files $uri $uri/ /index.html;
  }

  location /api/v1/backend/ {
    proxy_pass http://fastapi:8000/api/v1/backend/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_read_timeout 10s;
  }
}
```

### 8.5 环境变量（.env）

见附录 10.1。

### 8.6 启动顺序

```
1. mysql（必须先起，alembic 迁移要连库）
2. redis
3. fastapi（启动时跑 alembic upgrade head → 写入 cities/categories 初始数据）
4. nginx（fastapi health 通过后才反向代理）
```

通过 `depends_on.condition: service_healthy` 保证。

### 8.7 部署命令（一键）

```bash
# 首次部署
cd /opt/garbage-classify
git clone <repo> .
cp .env.example .env && vim .env   # 填密钥
docker compose up -d --build
docker compose exec fastapi alembic upgrade head
docker compose exec fastapi python scripts/init_db.py   # 初始化城市/分类/示例条目

# 后续更新
git pull
docker compose build fastapi
docker compose up -d
docker compose exec fastapi alembic upgrade head
```

### 8.8 备份策略

| 数据 | 方式 | 频率 | 保留 |
|------|------|------|------|
| MySQL | `mysqldump` 定时任务 | 每日凌晨 3 点 | 7 天滚动 |
| Redis | AOF 持久化（已开启 `appendonly yes`） | 实时 | 7 天 |
| OSS 图片 | OSS 自带跨区复制 + 版本控制 | 实时 | 永久 |
| 上传日志 | 滚动文件 | 实时 | 30 天 |

```bash
# 备份脚本 /opt/garbage-classify/scripts/backup.sh
docker compose exec -T mysql mysqldump -u root -p$MYSQL_ROOT_PASSWORD \
  garbage_classify > backups/db_$(date +%Y%m%d).sql
```

---

## 9. 非功能设计

### 9.1 缓存策略

| Key 模式 | 内容 | TTL | 失效时机 |
|----------|------|-----|----------|
| `city:{id}:categories` | 城市 4 分类列表 | 7 天 | 后台改/删分类时 `DEL` |
| `item:{id}` | 物品详情 | 7 天 | 后台改/删物品时 `DEL` |
| `norm:{raw_name}` | 名称规范化结果 | 7 天 | 主动 `DEL`（不自动过期） |
| `user:city:{user_id}` | 用户当前城市 | 30 天 | 用户切换城市时 `SET` |
| `ratelimit:{action}:{key}` | 限流计数 | 按窗口 | 自动过期 |

**实现**：统一 `app/utils/cache.py`，提供 `cached(key, ttl)` 装饰器。

```python
@cached("city:{city_id}:categories", ttl=7*24*3600)
async def get_categories(city_id: int) -> list[Category]:
    return await category_repo.find_by_city(city_id)

# 后台改分类时
await invalidate("city:{city_id}:categories")
```

### 9.2 错误处理

#### 9.2.1 全局异常处理

```python
# app/main.py
@app.exception_handler(BusinessError)
async def business_error_handler(request, exc: BusinessError):
    return JSONResponse(
        status_code=exc.http_status,
        content={"code": exc.biz_code, "message": exc.message, "detail": exc.detail}
    )

@app.exception_handler(Exception)
async def unhandled_handler(request, exc):
    logger.exception("unhandled", exc_info=exc)
    return JSONResponse(
        status_code=500,
        content={"code": 5000, "message": "服务异常，请稍后重试"}
    )
```

#### 9.2.2 业务异常类

```python
class BusinessError(Exception):
    def __init__(self, biz_code: int, message: str, *, http_status: int = 400, detail: dict = None):
        self.biz_code = biz_code
        self.message = message
        self.http_status = http_status
        self.detail = detail or {}

class ParamError(BusinessError):
    def __init__(self, msg="参数错误", detail=None):
        super().__init__(4000, msg, http_status=400, detail=detail)

class AuthError(BusinessError):
    def __init__(self, msg="未登录"):
        super().__init__(4010, msg, http_status=401)

class NotFoundError(BusinessError):
    def __init__(self, msg="资源不存在"):
        super().__init__(4040, msg, http_status=404)
```

### 9.3 日志

#### 9.3.1 结构化 JSON 日志

```json
{
  "ts": "2026-06-22T10:30:00.123+08:00",
  "level": "INFO",
  "request_id": "req-7f3a-...",
  "user_id": 1024,
  "method": "POST",
  "path": "/api/v1/frontend/recognize/photo",
  "status": 200,
  "biz_code": 2000,
  "latency_ms": 3245,
  "ai_steps": {"vl": 1500, "normalize": 480, "db": 50, "complete": 1300},
  "msg": "recognize success"
}
```

**每个请求自动带** `request_id`（FastAPI middleware 生成），便于链路追踪。

#### 9.3.2 关键日志点

| 事件 | 级别 | 字段 |
|------|------|------|
| 请求开始/结束 | INFO | method, path, request_id, user_id, latency_ms |
| AI 调用 | INFO | step, model, latency_ms, token_count, cost |
| AI 校验失败重试 | WARN | schema_errors, attempt |
| 后台写操作 | INFO | admin_id, action, target_type, target_id |
| 限流触发 | WARN | user_id, action, count |
| 5xx 异常 | ERROR | stack_trace |
| LLM 补全条目入库 | INFO | item_id, source=llm, verified=false |

### 9.4 安全

| 维度 | 措施 |
|------|------|
| 密码 | bcrypt 哈希（cost=12），明文不入库不入日志 |
| JWT | HS256 + `JWT_SECRET`（32+ 字符），access 1h + refresh 30d 双 token |
| SQL 注入 | 全走 SQLAlchemy ORM，禁字符串拼接 |
| XSS | 前端 Vue 模板默认转义，AI 文本输出走 `v-html` 时先 sanitize |
| CORS | 限定来源域名（前台/后台各自允许的 origin） |
| 文件上传 | 后端校验 MIME + 扩展名 + 大小（≤10M），OSS 直传用临时签名 URL |
| 敏感字段 | `password_hash`、`JWT_SECRET` 一律不写日志 |
| 越权防护 | 后台所有接口校验 `admin` 角色，前台所有接口校验 `current_user` 是否本人资源 |

### 9.5 性能优化

| 维度 | 措施 |
|------|------|
| DB 索引 | `items.canonical_name`、`item_aliases.alias_name`、`histories(user_id, created_at)`、`audit_logs(admin_id, created_at)` |
| 连接池 | SQLAlchemy `pool_size=10, max_overflow=20` |
| 异步 | FastAPI 全异步；DB 操作走 `aiomysql`/`asyncmy` |
| 图片 | 前端 `<img loading="lazy">`；OSS 返回 CDN 加速域名 |
| 名称规范化缓存 | 见 9.1（7 天 TTL） |
| 静态资源 | 前端构建产物带 hash 强缓存（1 年）；`index.html` 协商缓存 |
| Gzip | Nginx 开启 `gzip on` |

### 9.6 监控（轻量）

#### 9.6.1 健康检查

```
GET /health       → {"status": "ok", "db": "ok", "redis": "ok"}
GET /health/db    → 仅 DB
GET /health/redis → 仅 Redis
```

Docker Compose 用 `/health` 探活。

#### 9.6.2 自建最小仪表盘

后台 `Dashboard.vue` 显示：
- 今日识别次数、累计识别次数
- 命中率（命中 / 总查询）
- LLM 补全待审核数
- 用户数、反馈数

数据来源：聚合 `histories` + `items` + `feedbacks` SQL，单次查询搞定。

#### 9.6.3 告警（不引第三方）

| 触发 | 处理 |
|------|------|
| `fastapi` 容器连续 3 次 health 失败 | `restart: always` 自动拉起 |
| MySQL/Redis 容器 OOM | `mem_limit` + 人工监控 |
| 磁盘 ≥ 80% | 人工 cron 检查 + 清理日志 |
| 通义千问 API 持续 5xx | 看板标记，下次部署改 prompt 或限流降级 |

---

## 10. 附录：环境变量与关键 Prompt

### 10.1 环境变量（.env）

```bash
# 数据库
MYSQL_ROOT_PASSWORD=xxx
MYSQL_DATABASE=garbage_classify
MYSQL_USER=app
MYSQL_PASSWORD=xxx
DATABASE_URL=mysql+pymysql://app:xxx@mysql:3306/garbage_classify?charset=utf8mb4

# Redis
REDIS_URL=redis://redis:6379/0

# JWT
JWT_SECRET=xxx        # 32+ 字符
JWT_ACCESS_TTL=3600
JWT_REFRESH_TTL=2592000

# 阿里云 OSS
OSS_ACCESS_KEY_ID=xxx
OSS_ACCESS_KEY_SECRET=xxx
OSS_BUCKET=garbage-classify-img
OSS_ENDPOINT=oss-cn-shanghai.aliyuncs.com

# 通义千问
QWEN_API_KEY=xxx
QWEN_VL_MODEL=qwen-vl-plus
QWEN_LLM_MODEL=qwen-plus

# 日志
LOG_LEVEL=INFO
```

### 10.2 关键 Prompt 模板

#### VL 图像识别 Prompt
```
请识别图片中的所有垃圾物品，输出 JSON 数组：
[{"name": "物体名", "confidence": 0.0~1.0}]

规则：
- 只输出明确可识别的物体
- 同一物体只出现一次
- 不确定的不输出
- 仅输出 JSON，无其他说明
```

#### 名称规范化 Prompt
```
请将以下用户输入的物品名称规范化，输出对应的"标准名"：

输入示例：["吃剩的苹果核", "烂苹果"]
期望输出：
{
  "canonical_names": ["苹果核", "烂苹果"]
}

规则：
- 去除"吃剩的"、"用过的"等状态描述
- 合并同义/同物不同名
- canonical_names 数组长度 = 输入长度，按顺序对应
- 每个名字 1~32 字符
- 仅输出 JSON，无其他说明
```

#### 详情补全 Prompt
```
请为以下垃圾物品生成分类指导信息：

物品名：{name}
城市：{city}
分类标准（4 选 1）：recyclable / hazardous / wet / dry

期望输出：
{
  "category_code": "wet",
  "definition": "水果食用后的果核残余",
  "processing_method": "沥干水分后投入湿垃圾桶",
  "disposal_notes": "请沥干后投放，避免与包装袋混投"
}

规则：
- 严格按照指定城市的分类标准
- 投放方式要具体可操作
- definition 5~500 字
- processing_method 5~500 字
- disposal_notes 0~500 字
- 仅输出 JSON，无其他说明
```

---

**文档结束**
