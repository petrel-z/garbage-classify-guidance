# CLAUDE.md

> 智能垃圾分类指导系统（计科234 软件工程 / 郭晓娟 / 赵海燕、张亚菲）。读完这一份就能上手。

## 1. 项目
拍照/文字查垃圾分类（4 类：可回收/有害/厨余/其他）。预置上海/北京/广州，30+ 条样例。指标：准确率 ≥70%，p95 ≤5s。
**核心机制**：DB 查别名 → 未命中 LLM 补全入库（`verified=false`，后台审核）→ 别名自动沉淀。

## 2. 技术栈
- **后端**：Python 3.11 / FastAPI / SQLAlchemy 2.0 / Alembic / Pydantic v2 / PyMySQL / python-jose / passlib[bcrypt] / oss2 / httpx
- **AI**：通义 VL（`qwen-vl-plus`）+ 通义 LLM（`qwen-plus`）
- **前端**：Vue 3 + Vite + TS + Element Plus + Pinia + Axios（**前后台两套独立 SPA**）
- **基础设施**：Docker Compose（4 容器）+ Nginx + MySQL 8.0 + Redis 7

## 3. 分层
后端五层：`api → services → repositories → models → schemas`，**反向不可达**。
- `api/` 不写业务 / `services/` 不写 SQL / `repositories/` 不写规则 / `schemas/` 不调 service

前端：`frontend-user/` 前台，`frontend-admin/` 后台，**互不复用**。

AI 6 步 Pipeline：OSS → VL 识别 → LLM 规范化 → DB 查（alias→item）→ 命中返回 / 未命中 LLM 补全入库 → 写 histories。

## 4. 硬规则
**错误码（4 位 = HTTP+0）**：`2000` 成功 / `4000` 参数 / `4010` 未认证 / `4030` 无权限 / `4040` 不存在 / `4090` 冲突 / `4290` 限流 / `5000` 内部 / `5030` 上游不可用。响应结构 `{code, message, request_id}`。

**LLM 输出**：必须 `response_format={"type":"json_object"}` + `model_validate_json` 强校验，重试 2 次；`category_code` 越界 fast-fail。合法值：`recyclable`/`hazardous`/`wet`/`dry`。

**9 张表**（禁增减）：`users` `admins` `cities` `categories` `items` `item_aliases` `histories` `feedbacks` `audit_logs`。

**安全**：前台/后台 JWT 密钥隔离、bcrypt cost=12、CORS 白名单、SQLAlchemy 全参数化（**禁 f-string 拼 SQL**）、上传 ≤10MB + mime 校验。

**限流**：识别 10/min/用户、登录 5/min/IP（Redis token bucket）。

## 5. 文档
- `docs/superpowers/specs/2026-06-22-intelligent-garbage-classification-SRS.md` — 需求（13 用例）
- `docs/superpowers/specs/2026-06-22-intelligent-garbage-classification-design.md` — 设计（10 章）
- `docs/superpowers/plans/2026-06-22-intelligent-garbage-classification-tasks.md` — 任务（M1-M9）
- 变更约定：改 SRS → 同步设计+任务；改设计 → 同步任务；不加新文档文件
- 有不清楚的地方要去看这些文档

## 6. Git
**分支**：`main`（保护）/ `develop` / `feature/*` / `fix/*` / `docs/*`

**Commit**（Conventional Commits）：`<type>(<scope>): <subject>`

- type：`feat` `fix` `refactor` `docs` `style` `test` `chore` `perf`
- scope：推荐填 `m1`-`m9`（对应任务模块）或 `backend`/`frontend-user`/`frontend-admin`/`db`/`ai`/`deploy`/`docs`
- subject ≤50 字，动词开头，不加句号
- body 写**为什么**；footer 可加 `Refs: M5.7` / `Closes: #12`
- 注意：提交前检验是否有敏感数据被提交

**频率**：每叶子任务 1 提交，一提交只做一件事。PR 至少 1 人 review，squash merge。



## 务必遵守以下四个原则

1. 编码前先思考

不要假设。不要掩盖困惑。要明确说明取舍。

在实现之前：

明确说出你的假设。如果不确定，就提问。
如果存在多种理解，列出来，不要默默选择其中一种。
如果有更简单的方案，要说出来。必要时提出反对意见。
如果有不清楚的地方，就停下来。说清楚哪里让你困惑，然后提问。

2. 简单优先

用最少的代码解决问题。不要做推测性的扩展。

不要实现需求之外的功能。
不要为只使用一次的代码抽象封装。
不要添加未被要求的“灵活性”或“可配置性”。
不要为不可能发生的场景写错误处理。
如果你写了 200 行代码，而本可以用 50 行完成，就重写。
问自己：“资深工程师会不会觉得这太复杂了？”如果会，那就简化。

3. 精准修改

只改必须改的地方。只清理你自己造成的问题。

编辑已有代码时：

不要顺手“优化”旁边的代码、注释或格式。
不要重构没有坏掉的东西。
遵循现有代码风格，即使你个人会用另一种写法。
如果发现无关的废弃代码，可以提出来，但不要删除。

当你的改动产生了无用代码时：

删除因为你的改动而变得无用的 import、变量、函数。
不要删除原本就存在的废弃代码，除非用户要求。

检验标准：每一行被修改的代码，都应该能直接对应到用户的请求。

4. 目标驱动执行

定义成功标准。循环执行，直到验证通过。

把任务转化成可验证的目标：

“添加校验” → “先为非法输入写测试，再让测试通过”
“修复 bug” → “先写一个能复现 bug 的测试，再让测试通过”
“重构 X” → “确保重构前后测试都通过”

对于多步骤任务，先写一个简短计划：

1. [步骤] → 验证：[检查方式]
2. [步骤] → 验证：[检查方式]
3. [步骤] → 验证：[检查方式]


## 必须执行
- 每次都要叫我‘刘亦菲’，否则表示你已经出现幻觉