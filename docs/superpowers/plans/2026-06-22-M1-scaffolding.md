# M1 — 项目脚手架 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把仓库搭起来，让 3 个子项目（后端 / 前台 / 后台）能并行开发，并能用一条 `docker compose up -d` 命令一键启动并验证。

**Architecture:** Monorepo 风格，5 个一级目录（`backend/` `frontend-user/` `frontend-admin/` `deploy/` `docs/`）；4 个 Docker 容器（nginx 反代+静态托管 / fastapi uvicorn / mysql 8.0 / redis 7-alpine）共享一个 `appnet` 网络。Nginx 统一入口，`/` 给前台、`/admin` 给后台、`/api/*` 反代 FastAPI。

**Tech Stack:**
- 后端：Python 3.11 / FastAPI / Uvicorn[standard]
- 前端：Vue 3 + Vite + TypeScript + Element Plus + Pinia + Vue Router + Axios
- 基础设施：Docker Compose v2 / Nginx 1.25-alpine / MySQL 8.0 / Redis 7-alpine
- 测试：pytest（后端冒烟）、浏览器手验（前端）

---

## 工作约定（先读）

- 所有命令默认在仓库根目录执行
- 提交粒度：每个 Task 一个 commit，commit message 用 `chore(m1): ...` 或 `feat(m1): ...`
- 后端代码在 `backend/`，前端在 `frontend-user/` 和 `frontend-admin/`，所有部署物在 `deploy/`
- **本模块不写业务代码**，只搭骨架；JWT / 错误码 / 限流 / Schema 都在 M2 之后才有

---

## Task 1: 仓库目录骨架（M1.1）

**Files:**
- Create: `backend/`, `frontend-user/`, `frontend-admin/`, `deploy/`, `docs/`（如已存在则跳过）
- Create: `.env.example`
- Modify: `.gitignore`

### Step 1.1: 创建 5 个一级目录

```bash
cd /Users/petrel/Desktop/软件工程
mkdir -p backend frontend-user frontend-admin deploy docs
```

### Step 1.2: 写 `.env.example`

`.env.example` 内容（所有变量先占位，M2 起再回填）：

```bash
# ===== MySQL =====
MYSQL_ROOT_PASSWORD=change_me_root_pwd
MYSQL_DATABASE=garbage_classify
MYSQL_USER=app
MYSQL_PASSWORD=change_me_app_pwd

# ===== Redis =====
REDIS_URL=redis://redis:6379/0

# ===== JWT（前后台两套密钥，M2 用到）=====
JWT_SECRET_USER=please_replace_with_32_chars_min_secret_user_xxx
JWT_SECRET_ADMIN=please_replace_with_32_chars_min_secret_admin_xxx
JWT_ACCESS_TTL=3600
JWT_REFRESH_TTL=2592000

# ===== 阿里云 OSS（M7 用到）=====
OSS_ACCESS_KEY_ID=
OSS_ACCESS_KEY_SECRET=
OSS_BUCKET=garbage-classify-img
OSS_ENDPOINT=oss-cn-shanghai.aliyuncs.com

# ===== 通义千问（M4 用到）=====
QWEN_API_KEY=
QWEN_VL_MODEL=qwen-vl-plus
QWEN_LLM_MODEL=qwen-plus

# ===== 日志 =====
LOG_LEVEL=INFO
```

### Step 1.3: 扩展 `.gitignore`

`.gitignore` 当前内容（1 行 `ui/`）扩展为：

```gitignore
ui/

# 前端构建产物
frontend-user/dist/
frontend-admin/dist/
frontend-user/node_modules/
frontend-admin/node_modules/

# 后端
backend/.venv/
backend/__pycache__/
backend/**/__pycache__/
backend/*.egg-info/
backend/.pytest_cache/
backend/.mypy_cache/

# 环境变量
.env
.env.local

# 数据卷
deploy/mysql_data/
deploy/redis_data/
deploy/logs/

# IDE
.vscode/
.idea/
.DS_Store
```

### Step 1.4: 验证目录结构

```bash
cd /Users/petrel/Desktop/软件工程
ls -la
```

Expected output（含 5 个新目录 + `.env.example`）：

```
drwxr-xr-x  backend
drwxr-xr-x  deploy
drwxr-xr-x  docs
drwxr-xr-x  frontend-admin
drwxr-xr-x  frontend-user
-rw-r--r--  .env.example
-rw-r--r--  .gitignore
```

### Step 1.5: Commit

```bash
cd /Users/petrel/Desktop/软件工程
git add backend frontend-user frontend-admin deploy docs .env.example .gitignore
git commit -m "chore(m1): init project skeleton with 5 dirs and env example"
```

---

## Task 2: 后端 FastAPI 骨架（M1.2）

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`
- Create: `backend/tests/__init__.py`
- Create: `backend/tests/test_app.py`
- Create: `backend/Dockerfile`
- Create: `backend/.dockerignore`

### Step 2.1: 写失败测试 `backend/tests/test_app.py`

```python
"""冒烟测试：验证 FastAPI 应用能启动、健康检查和占位端点可用。"""


def test_app_creates():
    """应用实例能创建不报错。"""
    from app.main import app

    assert app is not None


def test_health_endpoint():
    """GET /health 返回 200 + status=ok。"""
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    resp = client.get("/health")

    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_api_v1_router_mounted():
    """GET /api/v1/ping 返回 200（占位端点，M2 起会替换为 ping 业务）。"""
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    resp = client.get("/api/v1/ping")

    assert resp.status_code == 200
    assert resp.json() == {"message": "pong"}
```

### Step 2.2: 跑测试，确认失败

```bash
cd /Users/petrel/Desktop/软件工程/backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install pytest httpx
pytest tests/test_app.py -v
```

Expected: `ModuleNotFoundError: No module named 'app'`（3 个测试都红）

### Step 2.3: 写 `backend/requirements.txt`

```text
# ===== Web 框架 =====
fastapi==0.115.6
uvicorn[standard]==0.32.1

# ===== 配置 =====
pydantic==2.10.4
pydantic-settings==2.7.1

# ===== 数据访问（M3 才用到，先占位）=====
SQLAlchemy==2.0.36
PyMySQL==1.1.1
alembic==1.14.0
redis==5.2.1

# ===== 安全（M2 才用到）=====
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4

# ===== 阿里云 OSS（M7 用到）=====
oss2==2.18.5

# ===== HTTP 客户端 =====
httpx==0.28.1

# ===== 测试 =====
pytest==8.3.4
pytest-asyncio==0.25.0
```

### Step 2.4: 写 `backend/app/__init__.py` 和 `backend/app/main.py`

`backend/app/__init__.py`（空文件）：
```python
```

`backend/app/main.py`：

```python
"""FastAPI 入口（M1 骨架）。"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


def create_app() -> FastAPI:
    """工厂函数，方便测试与未来多实例。"""
    app = FastAPI(
        title="智能垃圾分类指导系统",
        version="0.1.0",
        description="拍照/文字查垃圾分类 — M1 脚手架",
    )

    # CORS：开发期全放开；M8 会收紧到白名单
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 健康检查（Docker Compose healthcheck 用到）
    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    # 占位 ping 端点（M2 起会接真实业务）
    @app.get("/api/v1/ping")
    def ping() -> dict:
        return {"message": "pong"}

    return app


app = create_app()
```

### Step 2.5: 写 `backend/tests/__init__.py`（空文件）

```python
```

### Step 2.6: 装全依赖并跑测试

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pip install -r requirements.txt
pytest tests/test_app.py -v
```

Expected: 3 passed

### Step 2.7: 启动 dev server 手验

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

另开终端：

```bash
curl -s http://localhost:8000/health
# Expected: {"status":"ok"}

curl -s http://localhost:8000/api/v1/ping
# Expected: {"message":"pong"}

# 浏览器访问 http://localhost:8000/docs 应看到 Swagger UI
```

Ctrl+C 关掉 dev server。

### Step 2.8: 写 `backend/Dockerfile`

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# 系统依赖：build-essential 给某些 wheel 备用，curl 给 healthcheck
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 先装依赖（缓存友好）
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# 再拷代码
COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Step 2.9: 写 `backend/.dockerignore`

```
.venv/
__pycache__/
**/__pycache__/
*.pyc
.pytest_cache/
.mypy_cache/
tests/
*.md
.git/
.gitignore
```

### Step 2.10: 验证 Docker 构建（可选，本地有 Docker 时执行）

```bash
cd /Users/petrel/Desktop/软件工程/backend
docker build -t garbage-backend:m1 .
# Expected: Successfully tagged garbage-backend:m1
docker run --rm -p 8000:8000 garbage-backend:m1 &
sleep 3
curl -s http://localhost:8000/health
# Expected: {"status":"ok"}
docker stop $(docker ps -q --filter ancestor=garbage-backend:m1)
```

如果本机没装 Docker，跳过此步，Task 5 的 compose 起来时会一并验证。

### Step 2.11: Commit

```bash
cd /Users/petrel/Desktop/软件工程
git add backend/requirements.txt backend/app backend/tests backend/Dockerfile backend/.dockerignore
git commit -m "feat(m1): bootstrap FastAPI app with health and ping endpoints"
```

---

## Task 3: 前台 SPA 骨架（M1.3）

**Files:**
- Create: `frontend-user/`（Vite 脚手架产物）
- Modify: `frontend-user/package.json`
- Modify: `frontend-user/vite.config.ts`
- Create: `frontend-user/src/views/Home.vue`
- Modify: `frontend-user/src/router/index.ts`
- Modify: `frontend-user/src/App.vue`
- Modify: `frontend-user/src/main.ts`

### Step 3.1: 用 Vite 官方模板创建项目

```bash
cd /Users/petrel/Desktop/软件工程
npm create vite@latest frontend-user -- --template vue-ts
# 如果已存在 frontend-user 目录，Vite 会询问是否覆盖；选 "Ignore files and continue"
cd frontend-user
npm install
```

Expected: 生成 `frontend-user/` 含 `package.json` `vite.config.ts` `src/`

### Step 3.2: 装业务依赖

```bash
cd /Users/petrel/Desktop/软件工程/frontend-user
npm install vue-router@4 pinia axios element-plus @element-plus/icons-vue
npm install -D unplugin-auto-import unplugin-vue-components
```

### Step 3.3: 改 `frontend-user/vite.config.ts`

```typescript
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import AutoImport from 'unplugin-auto-import/vite'
import Components from 'unplugin-vue-components/vite'
import { ElementPlusResolver } from 'unplugin-vue-components/resolvers'
import path from 'node:path'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [
    vue(),
    AutoImport({ resolvers: [ElementPlusResolver()] }),
    Components({ resolvers: [ElementPlusResolver()] }),
  ],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    host: '0.0.0.0',
    port: 5173,
    // 开发期：所有 /api/* 请求反代到 FastAPI
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
```

### Step 3.4: 创建 `frontend-user/src/views/Home.vue`

```vue
<script setup lang="ts">
import { ref, onMounted } from 'vue'
import axios from 'axios'

const health = ref<string>('checking...')
const ping = ref<string>('checking...')

onMounted(async () => {
  // 通过 Vite proxy 打到后端
  const h = await axios.get('/health')
  health.value = JSON.stringify(h.data)
  const p = await axios.get('/api/v1/ping')
  ping.value = JSON.stringify(p.data)
})
</script>

<template>
  <main class="placeholder">
    <h1>🗑️ 智能垃圾分类指导系统</h1>
    <p>前台用户端 — M1 脚手架占位页</p>
    <el-card>
      <p>后端健康检查：{{ health }}</p>
      <p>ping 端点：{{ ping }}</p>
    </el-card>
  </main>
</template>

<style scoped>
.placeholder {
  max-width: 720px;
  margin: 64px auto;
  padding: 0 16px;
  text-align: center;
}
h1 {
  color: #2e7d32;
}
</style>
```

### Step 3.5: 创建 `frontend-user/src/router/index.ts`

```typescript
import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import Home from '@/views/Home.vue'

const routes: RouteRecordRaw[] = [
  { path: '/', name: 'home', component: Home },
]

export default createRouter({
  history: createWebHistory(),
  routes,
})
```

### Step 3.6: 改 `frontend-user/src/main.ts`

```typescript
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import router from './router'
import App from './App.vue'

// Element Plus 全局样式（按需引入自动处理组件样式，这里只引基础重置）
import 'element-plus/theme-chalk/index.css'

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.mount('#app')
```

### Step 3.7: 简化 `frontend-user/src/App.vue`

```vue
<script setup lang="ts">
// 根组件：交给 router-view 渲染
</script>

<template>
  <router-view />
</template>

<style>
/* 全局重置 */
* { box-sizing: border-box; }
body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f5f7f5; }
</style>
```

### Step 3.8: 删掉模板自带的 `src/components/HelloWorld.vue` 和 `src/style.css`（可选清理）

```bash
cd /Users/petrel/Desktop/软件工程/frontend-user
rm -f src/components/HelloWorld.vue src/style.css src/assets/vue.svg
```

### Step 3.9: 验证 dev server

```bash
cd /Users/petrel/Desktop/软件工程/frontend-user
npm run dev
```

另开终端：

```bash
# 后端要起在 8000 端口，否则 proxy 会失败
cd /Users/petrel/Desktop/软件工程/backend && source .venv/bin/activate
uvicorn app.main:app --port 8000 &
```

Expected:
- 浏览器打开 http://localhost:5173/ 看到"智能垃圾分类指导系统" + 后端 health/ping 返回值
- 控制台无报错

Ctrl+C 关掉两个进程。

### Step 3.10: Commit

```bash
cd /Users/petrel/Desktop/软件工程
git add frontend-user
git commit -m "feat(m1): scaffold frontend-user SPA with Vite + Element Plus + proxy"
```

---

## Task 4: 后台 SPA 骨架（M1.4）

**Files:** 同 Task 3，目录换成 `frontend-admin/`

### Step 4.1: 用 Vite 创建后台项目

```bash
cd /Users/petrel/Desktop/软件工程
npm create vite@latest frontend-admin -- --template vue-ts
cd frontend-admin
npm install
npm install vue-router@4 pinia axios element-plus @element-plus/icons-vue
npm install -D unplugin-auto-import unplugin-vue-components
```

### Step 4.2: 改 `frontend-admin/vite.config.ts`

跟前台几乎一样，**仅端口改 5174、base 路径加 `/admin/`**：

```typescript
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import AutoImport from 'unplugin-auto-import/vite'
import Components from 'unplugin-vue-components/vite'
import { ElementPlusResolver } from 'unplugin-vue-components/resolvers'
import path from 'node:path'

export default defineConfig({
  base: '/admin/',  // 后台走子路径
  plugins: [
    vue(),
    AutoImport({ resolvers: [ElementPlusResolver()] }),
    Components({ resolvers: [ElementPlusResolver()] }),
  ],
  resolve: {
    alias: { '@': path.resolve(__dirname, './src') },
  },
  server: {
    host: '0.0.0.0',
    port: 5174,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
```

### Step 4.3: 创建 `frontend-admin/src/views/Dashboard.vue`

```vue
<script setup lang="ts">
import { ref, onMounted } from 'vue'
import axios from 'axios'

const health = ref<string>('checking...')

onMounted(async () => {
  const h = await axios.get('/health')
  health.value = JSON.stringify(h.data)
})
</script>

<template>
  <main class="placeholder">
    <h1>⚙️ 后台管理端</h1>
    <p>M1 脚手架占位页</p>
    <el-card>
      <p>后端健康检查：{{ health }}</p>
    </el-card>
  </main>
</template>

<style scoped>
.placeholder {
  max-width: 720px;
  margin: 64px auto;
  padding: 0 16px;
}
h1 {
  color: #1565c0;
}
</style>
```

### Step 4.4: 写 `frontend-admin/src/router/index.ts`

```typescript
import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import Dashboard from '@/views/Dashboard.vue'

const routes: RouteRecordRaw[] = [
  { path: '/', name: 'dashboard', component: Dashboard },
]

export default createRouter({
  history: createWebHistory('/admin/'),  // 与 base 保持一致
  routes,
})
```

### Step 4.5: 改 `frontend-admin/src/main.ts`

```typescript
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import router from './router'
import App from './App.vue'
import 'element-plus/theme-chalk/index.css'

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.mount('#app')
```

### Step 4.6: 简化 `frontend-admin/src/App.vue`

```vue
<script setup lang="ts">
</script>

<template>
  <router-view />
</template>

<style>
* { box-sizing: border-box; }
body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, sans-serif; background: #f5f7fa; }
</style>
```

### Step 4.7: 清理模板

```bash
cd /Users/petrel/Desktop/软件工程/frontend-admin
rm -f src/components/HelloWorld.vue src/style.css src/assets/vue.svg
```

### Step 4.8: 验证 dev server

```bash
cd /Users/petrel/Desktop/软件工程/frontend-admin
npm run dev
```

浏览器 http://localhost:5174/ → 看到"后台管理端"标题 + health 返回值。Ctrl+C 关闭。

### Step 4.9: Commit

```bash
cd /Users/petrel/Desktop/软件工程
git add frontend-admin
git commit -m "feat(m1): scaffold frontend-admin SPA with /admin base path"
```

---

## Task 5: Docker Compose 编排（M1.5）

**Files:**
- Create: `deploy/docker-compose.yml`
- Create: `deploy/.env`（从 `.env.example` 拷）

### Step 5.1: 写 `deploy/docker-compose.yml`

```yaml
version: '3.8'

services:
  nginx:
    image: nginx:1.25-alpine
    container_name: garbage-nginx
    restart: unless-stopped
    ports:
      - "80:80"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/conf.d:/etc/nginx/conf.d:ro
      # 前台构建产物挂进来；开发期可以注释掉这两行
      - ../frontend-user/dist:/var/www/frontend-user:ro
      - ../frontend-admin/dist:/var/www/frontend-admin:ro
      - ./logs/nginx:/var/log/nginx
    depends_on:
      fastapi:
        condition: service_healthy
    networks: [appnet]

  fastapi:
    build:
      context: ../backend
      dockerfile: Dockerfile
    container_name: garbage-backend
    restart: unless-stopped
    env_file:
      - .env
    environment:
      # 容器内连接 mysql/redis 用服务名
      DATABASE_URL: mysql+pymysql://${MYSQL_USER}:${MYSQL_PASSWORD}@mysql:3306/${MYSQL_DATABASE}?charset=utf8mb4
      REDIS_URL: redis://redis:6379/0
    volumes:
      - ../backend:/app
      - ./logs/fastapi:/app/logs
    expose:
      - "8000"
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 5s
      retries: 3
      start_period: 10s
    networks: [appnet]

  mysql:
    image: mysql:8.0
    container_name: garbage-mysql
    restart: unless-stopped
    environment:
      MYSQL_ROOT_PASSWORD: ${MYSQL_ROOT_PASSWORD}
      MYSQL_DATABASE: ${MYSQL_DATABASE}
      MYSQL_USER: ${MYSQL_USER}
      MYSQL_PASSWORD: ${MYSQL_PASSWORD}
    command:
      - --character-set-server=utf8mb4
      - --collation-server=utf8mb4_unicode_ci
      - --default-authentication-plugin=mysql_native_password
    volumes:
      - ./mysql_data:/var/lib/mysql
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost", "-u", "root", "-p${MYSQL_ROOT_PASSWORD}"]
      interval: 30s
      timeout: 5s
      retries: 5
      start_period: 30s
    networks: [appnet]

  redis:
    image: redis:7-alpine
    container_name: garbage-redis
    restart: unless-stopped
    command: redis-server --appendonly yes
    volumes:
      - ./redis_data:/data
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

### Step 5.2: 准备 `deploy/.env`（不入 git）

```bash
cd /Users/petrel/Desktop/软件工程/deploy
cp ../.env.example .env
# 编辑 .env，把 MYSQL_*/JWT_SECRET_* 等占位符换成真值（开发期可以先保持原样）
```

**注意**：`deploy/.env` 已在 `.gitignore`（Step 1.3），不会被提交。

### Step 5.3: 验证 compose 配置语法

```bash
cd /Users/petrel/Desktop/软件工程/deploy
docker compose config
```

Expected: 打印展开后的 YAML（变量已替换），无错误。

如果本机没装 Docker，跳过此步。

### Step 5.4: Commit（仅 compose 文件本身）

```bash
cd /Users/petrel/Desktop/软件工程
git add deploy/docker-compose.yml
git commit -m "feat(m1): add docker-compose with nginx/fastapi/mysql/redis services"
```

---

## Task 6: Nginx 反代配置（M1.6）+ 端到端冒烟

**Files:**
- Create: `deploy/nginx/nginx.conf`
- Create: `deploy/nginx/conf.d/default.conf`

### Step 6.1: 写 `deploy/nginx/nginx.conf`（主进程配置）

```nginx
user  nginx;
worker_processes  auto;

error_log  /var/log/nginx/error.log warn;
pid        /var/run/nginx.pid;

events {
    worker_connections  1024;
}

http {
    include       /etc/nginx/mime.types;
    default_type  application/octet-stream;

    log_format  main  '$remote_addr - $remote_user [$time_local] "$request" '
                      '$status $body_bytes_sent "$http_referer" '
                      '"$http_user_agent"';
    access_log  /var/log/nginx/access.log  main;

    sendfile        on;
    tcp_nopush      on;
    keepalive_timeout  65;

    gzip on;
    gzip_min_length 1k;
    gzip_types text/plain text/css application/json application/javascript text/xml;

    include /etc/nginx/conf.d/*.conf;
}
```

### Step 6.2: 写 `deploy/nginx/conf.d/default.conf`（server 块）

```nginx
# 前台用户端（默认 server）
server {
    listen 80 default_server;
    server_name _;

    # 前台 SPA 静态托管
    location / {
        root /var/www/frontend-user;
        try_files $uri $uri/ /index.html;
    }

    # 后台 SPA 静态托管（子路径 /admin/）
    location /admin/ {
        alias /var/www/frontend-admin/;
        try_files $uri $uri/ /admin/index.html;
    }

    # 前台 API 反代
    location /api/v1/frontend/ {
        proxy_pass http://fastapi:8000/api/v1/frontend/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 10s;
        client_max_body_size 10M;
    }

    # 后台 API 反代
    location /api/v1/backend/ {
        proxy_pass http://fastapi:8000/api/v1/backend/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_read_timeout 10s;
    }

    # FastAPI 文档（开发期方便调试）
    location /docs {
        proxy_pass http://fastapi:8000/docs;
    }

    location /openapi.json {
        proxy_pass http://fastapi:8000/openapi.json;
    }

    # 健康检查（绕过 nginx，直通后端，方便外部探活）
    location /health {
        proxy_pass http://fastapi:8000/health;
    }
}
```

### Step 6.3: 构建前端产物

```bash
cd /Users/petrel/Desktop/软件工程/frontend-user
npm run build
cd /Users/petrel/Desktop/软件工程/frontend-admin
npm run build
```

Expected: 两个 `dist/` 目录都生成。

### Step 6.4: 端到端冒烟

```bash
cd /Users/petrel/Desktop/软件工程/deploy
docker compose up -d --build
```

Expected: 4 个容器都 up。

```bash
# 等待健康检查通过
sleep 30
docker compose ps
```

Expected: 所有 4 个服务的 STATE 是 `healthy` 或 `Up`（mysql/redis 可能显示 healthy，nginx 直接 up）。

```bash
# 1. 测健康检查（绕过 nginx）
curl -s http://localhost/health
# Expected: {"status":"ok"}

# 2. 测 ping（走 nginx → fastapi）
curl -s http://localhost/api/v1/ping
# Expected: {"message":"pong"}

# 3. 测 Swagger UI
curl -sI http://localhost/docs | head -1
# Expected: HTTP/1.1 200 OK

# 4. 测前台占位页（需要先 build）
curl -sI http://localhost/ | head -1
# Expected: HTTP/1.1 200 OK

# 5. 测后台占位页
curl -sI http://localhost/admin/ | head -1
# Expected: HTTP/1.1 200 OK
```

最后浏览器手验：
- 浏览器开 http://localhost/ → 看到前台占位页 + health/ping 数据
- 浏览器开 http://localhost/admin/ → 看到后台占位页 + health 数据
- 浏览器开 http://localhost/docs → 看到 Swagger UI

### Step 6.5: 关掉容器（开发期不留）

```bash
cd /Users/petrel/Desktop/软件工程/deploy
docker compose down
```

数据卷保留，下次 `up` 时数据还在。

### Step 6.6: Commit

```bash
cd /Users/petrel/Desktop/软件工程
git add deploy/nginx/nginx.conf deploy/nginx/conf.d/default.conf
git commit -m "feat(m1): add nginx reverse proxy for frontend, admin and api"
```

---

## 完成验收（M1 全模块）

满足以下全部条件即为 M1 收官：

- [ ] 仓库根目录 `ls` 能看到 5 个新目录（`backend/` `frontend-user/` `frontend-admin/` `deploy/` `docs/`）
- [ ] `.env.example` 在根目录，含全部 5 类变量（DB/Redis/JWT/OSS/Qwen）
- [ ] `.gitignore` 含前端构建产物、Python 缓存、`.env`、`deploy/*_data/`
- [ ] 后端 `pytest tests/test_app.py -v` 全绿
- [ ] 后端 `uvicorn app.main:app --port 8000` 起得来，`/health` 和 `/api/v1/ping` 都返回 200
- [ ] 前台 `npm run dev` 起得来，浏览器看得到占位页
- [ ] 后台 `npm run dev` 起得来，浏览器看得到占位页
- [ ] `docker compose -f deploy/docker-compose.yml up -d --build` 4 容器都起来
- [ ] `curl http://localhost/health`、`/api/v1/ping`、`/docs`、`/`、`/admin/` 都 200
- [ ] 浏览器手验 3 个页面都能开
- [ ] 6 次 commit 全部在 `feature/m1-scaffolding` 分支（或直接在 `develop`）

## 下一步

进入 **M2 — 后端基础设施**：配置加载、JWT、统一异常、Schema、Redis 客户端、Request-ID 中间件。