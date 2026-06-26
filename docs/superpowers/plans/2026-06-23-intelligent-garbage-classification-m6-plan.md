# M6 执行计划 — 前台用户端

| 项 | 内容 |
|----|------|
| 文档版本 | v1.0 |
| 编写日期 | 2026-06-23 |
| 关联文档 | SRS / 设计文档 / 任务文档 |
| 执行策略 | 后端 API 优先 → 前端 UI → 联调 |

---

## 1. 文档对齐

### 1.1 SRS → 设计 → 任务 映射

| SRS 用例 | 设计文档章节 | 任务文档编号 | 本次执行范围 |
|----------|-------------|-------------|-------------|
| UC-01 注册/登录/登出 | §3.3 frontend-user, §5.2 JWT | M6.1 + M6.4 | ✅ 全量 |
| UC-02 拍照识别 | §6 AI 集成链路 | M6.5 + M6.6 | ⚠️ UI + mock 接口（M7 联调） |
| UC-03 文字查询 | §6.2 步骤步骤②③ | M6.5 | ⚠️ UI + mock 接口（M7 联调） |
| UC-05 切换城市 | §5.2 /cities | M6.9 | ✅ 全量 |
| UC-06 历史记录 | §5.2 /histories | M6.7 | ✅ 全量 |
| UC-07 意见反馈 | §5.2 /feedbacks | M6.8 | ✅ 全量 |

### 1.2 技术栈确认

| 层 | 技术 | 说明 |
|----|------|------|
| 前端框架 | Vue 3 + Vite + TypeScript | 与 frontend-admin 一致 |
| UI 库 | **Vant 4**（移动端） | 替代 Element Plus |
| 状态管理 | Pinia | token + 用户信息 + 城市 |
| HTTP | Axios | 统一拦截器 |
| 后端 | FastAPI + SQLAlchemy | 复用现有基础设施 |

---

## 2. 设计规范

### 2.1 美学定位：有机自然 · 治愈系环保

> 灵感：清晨森林的光影、树叶脉络、水滴透明感
> 关键词：柔和、呼吸感、自然纹理、圆润、温暖

### 2.2 全局 CSS 变量

```css
:root {
  /* 核心色板 — 森林绿系 */
  --primary: #2D6A4F;          /* 主色：深林绿 */
  --primary-light: #52B788;    /* 亮色：新叶绿 */
  --primary-lighter: #95D5B2;  /* 更浅：薄荷绿 */
  --primary-bg: #D8F3DC;       /* 背景：晨雾绿 */

  /* 辅助色 */
  --accent-warm: #E9C46A;      /* 暖阳金 */
  --accent-coral: #E76F51;     /* 珊瑚橙（CTA）*/
  --accent-sky: #48CAE4;       /* 天空蓝 */

  /* 分类色卡 */
  --category-recyclable: #2D6A4F;  /* 可回收：深绿 */
  --category-hazardous: #E63946;   /* 有害：警示红 */
  --category-wet: #8B5E3C;         /* 厨余：泥土棕 */
  --category-dry: #6C757D;         /* 其他：岩石灰 */

  /* 中性色 */
  --text-primary: #1B4332;
  --text-secondary: #588157;
  --text-muted: #A7C4BC;
  --bg-primary: #F8FDF9;
  --bg-card: #FFFFFF;

  /* 圆角 */
  --radius-sm: 8px;
  --radius-md: 16px;
  --radius-lg: 24px;
  --radius-full: 9999px;

  /* 阴影 */
  --shadow-sm: 0 2px 8px rgba(45, 106, 79, 0.08);
  --shadow-md: 0 4px 16px rgba(45, 106, 79, 0.12);
  --shadow-lg: 0 8px 32px rgba(45, 106, 79, 0.16);

  /* 动效 */
  --ease-bounce: cubic-bezier(0.34, 1.56, 0.64, 1);
  --ease-smooth: cubic-bezier(0.4, 0, 0.2, 1);
  --duration-fast: 200ms;
  --duration-normal: 300ms;
}
```

### 2.3 字体

```css
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&display=swap');

body {
  font-family: 'DM Sans', -apple-system, 'PingFang SC', 'Microsoft YaHei', sans-serif;
}
```

### 2.4 Vant 主题覆盖

```ts
// vite.config.ts
import { defineConfig } from 'vite'
import vant from 'vite-plugin-vant'

export default defineConfig({
  plugins: [
    vant({
      theme: {
        '--van-primary-color': '#2D6A4F',
        '--van-button-primary-background': '#2D6A4F',
        '--van-tabbar-item-active-color': '#2D6A4F',
        '--van-nav-bar-icon-color': '#2D6A4F',
      }
    })
  ]
})
```

---

## 3. 执行计划

### Phase 1：后端 API（M6.1 + M6.2）— 预计 4h

#### 3.1 目录结构

```
backend/app/api/v1/frontend/
├── __init__.py
├── auth.py          # 注册/登录/刷新
├── city.py          # 城市列表/切换
├── recognize.py     # 拍照识别/文字查询（mock）
├── history.py       # 历史记录 CRUD
└── feedback.py      # 反馈提交

backend/app/services/
├── user_service.py      # 注册/登录/刷新逻辑
├── history_service.py   # 历史 CRUD
└── feedback_service.py  # 反馈提交

backend/app/schemas/frontend/
├── __init__.py
├── auth.py          # 注册/登录请求/响应
├── recognize.py     # 识别请求/响应（mock）
├── history.py       # 历史记录
└── feedback.py      # 反馈
```

#### 3.2 API 端点清单

| 方法 | 路由 | 功能 | 请求体 | 响应 |
|------|------|------|--------|------|
| POST | `/api/v1/frontend/auth/register` | 注册 | `{username, password, confirm_password}` | `{access_token, token_type}` |
| POST | `/api/v1/frontend/auth/login` | 登录 | `{username, password}` | `{access_token, token_type}` |
| POST | `/api/v1/frontend/auth/refresh` | 刷新 token | — | `{access_token, token_type}` |
| GET | `/api/v1/frontend/cities` | 城市列表 | — | `[{id, name, province}]` |
| PUT | `/api/v1/frontend/me/city` | 切换城市 | `{city_id}` | `{message}` |
| POST | `/api/v1/frontend/recognize/image` | 拍照识别 | `multipart/form-data` | mock 响应 |
| POST | `/api/v1/frontend/recognize/text` | 文字查询 | `{query_text, city_id}` | mock 响应 |
| GET | `/api/v1/frontend/histories` | 历史列表 | `?page=&page_size=` | `{items[], total}` |
| GET | `/api/v1/frontend/histories/:id` | 历史详情 | — | 完整历史记录 |
| DELETE | `/api/v1/frontend/histories/:id` | 删除历史 | — | `{message}` |
| POST | `/api/v1/frontend/feedbacks` | 提交反馈 | `{content}` | `{message}` |

#### 3.3 认证流程

```
注册：POST /auth/register
  → 校验：用户名唯一、密码≥8位、两次一致
  → hash_password(password)
  → INSERT users
  → create_access_token(user_id)
  → 返回 {access_token}

登录：POST /auth/login
  → 校验：用户名存在、密码正确
  → create_access_token(user_id)
  → 返回 {access_token}

刷新：POST /auth/refresh
  → 验证当前 token
  → create_access_token(user_id)
  → 返回 {access_token}
```

#### 3.4 Mock 识别接口

```python
# recognize.py — M7 联调前使用 mock
@router.post("/image")
async def recognize_image(file: UploadFile, city_id: int, ...):
    """M7 联调前返回 mock 数据"""
    return {
        "code": 2000,
        "data": {
            "items": [
                {
                    "name": "塑料瓶",
                    "category_code": "recyclable",
                    "category_name": "可回收物",
                    "category_color": "#2D6A4F",
                    "definition": "塑料材质的饮料瓶",
                    "processing_method": "清空内容物，压扁后投入可回收物桶",
                    "disposal_notes": "请勿投入其他垃圾",
                    "confidence": 0.95,
                    "source": "db_hit"
                }
            ],
            "image_url": "https://example.com/mock.jpg"
        }
    }
```

#### 3.5 任务清单

| 序号 | 任务 | 文件 | 验证方式 |
|------|------|------|---------|
| 1.1 | 创建目录结构 | `api/v1/frontend/__init__.py` | 目录存在 |
| 1.2 | 用户 Schema | `schemas/frontend/auth.py` | Pydantic 校验通过 |
| 1.3 | 用户 Service | `services/user_service.py` | 单元测试 |
| 1.4 | 认证 API | `api/v1/frontend/auth.py` | Swagger 测试 |
| 1.5 | 城市 API | `api/v1/frontend/city.py` | Swagger 测试 |
| 1.6 | 历史 Schema + Service | `schemas/frontend/history.py` + `services/history_service.py` | 单元测试 |
| 1.7 | 历史 API | `api/v1/frontend/history.py` | Swagger 测试 |
| 1.8 | 反馈 Schema + Service | `schemas/frontend/feedback.py` + `services/feedback_service.py` | 单元测试 |
| 1.9 | 反馈 API | `api/v1/frontend/feedback.py` | Swagger 测试 |
| 1.10 | Mock 识别 API | `api/v1/frontend/recognize.py` | Swagger 测试 |
| 1.11 | 路由挂载 | `main.py` | /docs 可见所有端点 |

---

### Phase 2：前端基础设施（M6.3）— 预计 2h

#### 3.6 目录结构

```
frontend-user/
├── src/
│   ├── api/
│   │   ├── request.ts       # axios 实例 + JWT 拦截
│   │   ├── auth.ts          # 注册/登录/刷新
│   │   ├── city.ts          # 城市列表
│   │   ├── recognize.ts     # 识别接口
│   │   ├── history.ts       # 历史记录
│   │   └── feedback.ts      # 反馈
│   ├── components/
│   │   └── CategoryCard.vue # 分类色卡组件
│   ├── layout/
│   │   └── UserLayout.vue   # 底部 Tab 布局
│   ├── router/
│   │   └── index.ts         # 路由 + 守卫
│   ├── stores/
│   │   ├── user.ts          # 用户状态
│   │   └── city.ts          # 城市状态
│   ├── styles/
│   │   └── theme.css        # 全局主题变量
│   ├── views/
│   │   ├── Home.vue
│   │   ├── Camera.vue
│   │   ├── Result.vue
│   │   ├── History.vue
│   │   ├── HistoryDetail.vue
│   │   ├── Feedback.vue
│   │   ├── Profile.vue
│   │   └── auth/
│   │       ├── Login.vue
│   │       └── Register.vue
│   ├── App.vue
│   └── main.ts
├── index.html
├── package.json
├── tsconfig.json
└── vite.config.ts
```

#### 3.7 任务清单

| 序号 | 任务 | 文件 | 验证方式 |
|------|------|------|---------|
| 2.1 | 安装 Vant 依赖 | `package.json` | npm install |
| 2.2 | 全局主题 | `styles/theme.css` | CSS 变量生效 |
| 2.3 | Vant 主题配置 | `vite.config.ts` | 主题色覆盖 |
| 2.4 | axios 实例 | `api/request.ts` | 401 跳登录 |
| 2.5 | Pinia user store | `stores/user.ts` | token 持久化 |
| 2.6 | Pinia city store | `stores/city.ts` | 城市持久化 |
| 2.7 | 路由 + 守卫 | `router/index.ts` | 未登录跳 /login |
| 2.8 | 底部 Tab 布局 | `layout/UserLayout.vue` | 5 Tab 可切换 |
| 2.9 | API 模块 | `api/*.ts` | 类型定义完整 |

---

### Phase 3：前端页面（M6.4 ~ M6.9）— 预计 6h

#### 3.8 页面清单

| 序号 | 页面 | 文件 | 核心组件 | 验证方式 |
|------|------|------|----------|---------|
| 3.1 | 登录 | `views/auth/Login.vue` | `van-form`, `van-field`, `van-button` | 登录跳首页 |
| 3.2 | 注册 | `views/auth/Register.vue` | `van-form`, `van-field` | 注册自动登录 |
| 3.3 | 首页 | `views/Home.vue` | `van-search`, 自定义拍照按钮 | 搜索框+拍照按钮 |
| 3.4 | 拍照/识别 | `views/Camera.vue` | `van-uploader` | 选图+压缩+上传 |
| 3.5 | 结果展示 | `views/Result.vue` | `CategoryCard` 自定义组件 | 4分类色卡+详情 |
| 3.6 | 历史列表 | `views/History.vue` | `van-list`, `van-swipe-cell` | 分页+滑动删除 |
| 3.7 | 历史详情 | `views/HistoryDetail.vue` | 复用 Result 布局 | 详情展示 |
| 3.8 | 反馈 | `views/Feedback.vue` | `van-field`, `van-uploader` | 表单提交 |
| 3.9 | 个人中心 | `views/Profile.vue` | `van-action-sheet` | 城市切换+退出 |

#### 3.9 关键组件设计

**CategoryCard.vue — 分类色卡**

```vue
<template>
  <div class="category-card" :class="`category-${categoryCode}`">
    <div class="card-header">
      <span class="category-badge">{{ categoryName }}</span>
      <span v-if="confidence" class="confidence">{{ Math.round(confidence * 100) }}%</span>
    </div>
    <h3 class="item-name">{{ name }}</h3>
    <p class="definition">{{ definition }}</p>
    <div class="details">
      <div class="detail-item">
        <van-icon name="guide-o" />
        <span>{{ processingMethod }}</span>
      </div>
      <div v-if="disposalNotes" class="detail-item warning">
        <van-icon name="warning-o" />
        <span>{{ disposalNotes }}</span>
      </div>
    </div>
    <div v-if="source === 'llm_generated'" class="ai-badge">
      <van-icon name="magic-stick" /> AI 推测，待审核
    </div>
  </div>
</template>

<style scoped>
.category-card {
  border-radius: var(--radius-lg);
  padding: 20px;
  margin: 12px 0;
  background: var(--bg-card);
  box-shadow: var(--shadow-md);
  border-left: 4px solid;
  transition: transform var(--duration-fast) var(--ease-smooth);
}
.category-card:active { transform: scale(0.98); }
.category-recyclable { border-left-color: var(--category-recyclable); }
.category-hazardous { border-left-color: var(--category-hazardous); }
.category-wet { border-left-color: var(--category-wet); }
.category-dry { border-left-color: var(--category-dry); }
</style>
```

**Home.vue — 首页核心**

```vue
<template>
  <div class="home">
    <!-- 渐变背景 -->
    <div class="hero-section">
      <h1 class="title">垃圾分类指导</h1>
      <p class="subtitle">拍照或搜索，轻松分类</p>

      <!-- 搜索框 -->
      <van-search
        v-model="searchText"
        placeholder="输入垃圾名称..."
        shape="round"
        @search="onSearch"
      />

      <!-- 拍照按钮 -->
      <div class="camera-btn-wrapper">
        <div class="camera-btn" @click="goCamera">
          <van-icon name="photograph" size="48" />
          <span>拍照识别</span>
        </div>
      </div>
    </div>

    <!-- 当前城市 -->
    <div class="current-city" @click="showCityPicker = true">
      <van-icon name="location-o" />
      <span>{{ currentCity?.name || '选择城市' }}</span>
    </div>

    <!-- 城市选择器 -->
    <van-action-sheet v-model:show="showCityPicker" title="选择城市">
      <van-cell-group>
        <van-cell
          v-for="city in cities"
          :key="city.id"
          :title="city.name"
          :label="city.province"
          @click="selectCity(city)"
        />
      </van-cell-group>
    </van-action-sheet>
  </div>
</template>
```

---

## 4. 验收标准

### 4.1 功能验收

| 用例 | 验收条目 | 通过条件 |
|------|---------|---------|
| UC-01 | 注册 | 填写用户名+密码(≥8位) → 注册成功 → 自动跳转首页 |
| UC-01 | 登录 | 正确账号密码 → 登录成功；错误 → 提示"账号或密码错误" |
| UC-01 | 登出 | 点击退出 → 清除 token → 跳转登录页 |
| UC-03 | 文字查询 | 输入"苹果核" → 显示分类色卡（mock 数据） |
| UC-05 | 切换城市 | 选择"上海" → 首页显示"上海" → 刷新后仍为"上海" |
| UC-06 | 历史列表 | 识别后 → 历史页可见记录 → 可删除 |
| UC-07 | 反馈提交 | 输入文字 → 提交成功 → 提示"已收到" |

### 4.2 非功能验收

| 类别 | 验收条目 | 通过条件 |
|------|---------|---------|
| 性能 | 首屏加载 | ≤ 3s（本地开发） |
| 兼容性 | 响应式 | 375px / 768px 无横向滚动 |
| 安全 | JWT | token 存 localStorage，401 自动跳登录 |

---

## 5. 风险与对策

| 风险 | 影响 | 对策 |
|------|------|------|
| Vant 4 与 Vue 3 兼容性 | 组件不工作 | 锁定 vant@4.x，查文档 |
| Mock 数据与真实响应不一致 | M7 联调时需改前端 | Mock 响应结构与设计文档对齐 |
| 拍照压缩在低端机卡顿 | 用户体验差 | 使用 Canvas API，限制长边 1024px |
