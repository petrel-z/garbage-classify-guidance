"""生成智能垃圾分类系统项目文档所需的全部图表。"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import matplotlib.font_manager as fm
import os

# ── 中文字体 ──────────────────────────────────────────────
_font_path = "/System/Library/Fonts/STHeiti Medium.ttc"
_fp = fm.FontProperties(fname=_font_path)
_fp_bold = fm.FontProperties(fname=_font_path, weight="bold")
_fp_title = fm.FontProperties(fname=_font_path, size=16, weight="bold")
_fp_sub = fm.FontProperties(fname=_font_path, size=11)

OUTPUT_DIR = "/Users/petrel/Desktop/作业/软件工程/docs/images"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def save_fig(fig, filename):
    """保存图片并关闭。"""
    path = os.path.join(OUTPUT_DIR, filename)
    fig.savefig(path, dpi=180, bbox_inches="tight", pad_inches=0.3,
                facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"✅ 已生成: {filename}")
    return path


# ══════════════════════════════════════════════════════════════
# 1. 用例图
# ══════════════════════════════════════════════════════════════
def draw_usecase_diagram():
    fig, ax = plt.subplots(figsize=(20, 14))
    ax.set_xlim(0, 20)
    ax.set_ylim(0, 14)
    ax.axis("off")
    fig.patch.set_facecolor("#FAFBFC")
    ax.set_facecolor("#FAFBFC")

    # 标题
    ax.text(10, 13.5, "智能垃圾分类指导系统 — 用例图", ha="center", va="center",
            fontproperties=_fp_title, color="#2C3E50")

    # 系统边界
    sys_rect = FancyBboxPatch((3, 1), 14, 11.5, boxstyle="round,pad=0.1",
                               linewidth=2, edgecolor="#3498DB", facecolor="none",
                               linestyle="--")
    ax.add_patch(sys_rect)
    ax.text(10, 12.2, "智能垃圾分类指导系统", ha="center", va="center",
            fontproperties=_fp_bold, fontsize=12, color="#3498DB")

    # 参与者
    def draw_actor(x, y, label):
        # 头
        circle = plt.Circle((x, y + 0.6), 0.25, color="#2C3E50", fill=False, linewidth=2)
        ax.add_patch(circle)
        # 身体
        ax.plot([x, x], [y + 0.35, y - 0.1], color="#2C3E50", linewidth=2)
        # 手
        ax.plot([x - 0.4, x + 0.4], [y + 0.15, y + 0.15], color="#2C3E50", linewidth=2)
        # 腿
        ax.plot([x, x - 0.3], [y - 0.1, y - 0.5], color="#2C3E50", linewidth=2)
        ax.plot([x, x + 0.3], [y - 0.1, y - 0.5], color="#2C3E50", linewidth=2)
        ax.text(x, y - 0.8, label, ha="center", va="center",
                fontproperties=_fp_bold, fontsize=10, color="#2C3E50")

    draw_actor(1.2, 7, "前台用户")
    draw_actor(18.8, 7, "后台管理员")

    # 用例（椭圆）
    def draw_usecase(x, y, text, w=2.0, h=0.5):
        ellipse = matplotlib.patches.Ellipse((x, y), w, h, facecolor="#E8F4FD",
                                              edgecolor="#3498DB", linewidth=1.5)
        ax.add_patch(ellipse)
        ax.text(x, y, text, ha="center", va="center", fontproperties=_fp,
                fontsize=8, color="#2C3E50")

    import matplotlib.patches

    # 前台用户用例
    draw_usecase(6, 10.5, "注册账号")
    draw_usecase(6, 9.2, "登录/登出")
    draw_usecase(6, 7.9, "拍照识别")
    draw_usecase(6, 6.6, "文字查询")
    draw_usecase(6, 5.3, "切换城市")
    draw_usecase(6, 4.0, "查看历史记录")
    draw_usecase(6, 2.7, "意见反馈")

    # 后台管理员用例
    draw_usecase(14, 10.5, "管理员登录")
    draw_usecase(14, 9.2, "垃圾数据管理")
    draw_usecase(14, 7.9, "城市分类配置")
    draw_usecase(14, 6.6, "用户管理")
    draw_usecase(14, 5.3, "反馈处理")
    draw_usecase(14, 4.0, "日志查看")
    draw_usecase(14, 2.7, "数据统计")

    # 连线
    def draw_line(x1, y1, x2, y2):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", color="#7F8C8D", lw=1.2))

    # 前台用户连线
    draw_line(1.8, 7.5, 5, 10.5)
    draw_line(1.8, 7.3, 5, 9.2)
    draw_line(1.8, 7.0, 5, 7.9)
    draw_line(1.8, 6.8, 5, 6.6)
    draw_line(1.8, 6.5, 5, 5.3)
    draw_line(1.8, 6.2, 5, 4.0)
    draw_line(1.8, 5.9, 5, 2.7)

    # 后台管理员连线
    draw_line(18.2, 7.5, 15, 10.5)
    draw_line(18.2, 7.3, 15, 9.2)
    draw_line(18.2, 7.0, 15, 7.9)
    draw_line(18.2, 6.8, 15, 6.6)
    draw_line(18.2, 6.5, 15, 5.3)
    draw_line(18.2, 6.2, 15, 4.0)
    draw_line(18.2, 5.9, 15, 2.7)

    return save_fig(fig, "usecase_diagram.png")


# ══════════════════════════════════════════════════════════════
# 2. 体系结构图
# ══════════════════════════════════════════════════════════════
def draw_architecture_diagram():
    fig, ax = plt.subplots(figsize=(22, 16))
    ax.set_xlim(0, 22)
    ax.set_ylim(0, 16)
    ax.axis("off")
    fig.patch.set_facecolor("#FAFBFC")
    ax.set_facecolor("#FAFBFC")

    ax.text(11, 15.5, "智能垃圾分类指导系统 — 体系结构图", ha="center", va="center",
            fontproperties=_fp_title, color="#2C3E50")

    def draw_box(x, y, w, h, text, color="#3498DB", fontsize=10):
        rect = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05",
                               linewidth=1.5, edgecolor=color, facecolor=color, alpha=0.15)
        ax.add_patch(rect)
        border = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05",
                                 linewidth=2, edgecolor=color, facecolor="none")
        ax.add_patch(border)
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontproperties=_fp_bold, fontsize=fontsize, color="#2C3E50")
        return (x, y, w, h)  # 返回方框信息

    def draw_arrow(x1, y1, x2, y2, label=""):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", color="#7F8C8D", lw=1.5))
        if label:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            ax.text(mx + 0.1, my + 0.15, label, fontsize=7, color="#E74C3C",
                    ha="center", va="center", fontproperties=_fp)

    # 第1层：用户层
    ax.text(11, 14.7, "用户层", ha="center", va="center",
            fontproperties=_fp_bold, fontsize=11, color="#7F8C8D")
    user_h5 = draw_box(2, 13.5, 4, 1, "前台用户 H5\n(Vue 3 + Vant)", "#27AE60")
    admin_pc = draw_box(9, 13.5, 4, 1, "后台管理 PC\n(Vue 3 + Element Plus)", "#27AE60")
    wechat = draw_box(16, 13.5, 4, 1, "微信浏览器\n(未来扩展)", "#95A5A6")

    # 第2层：网关层
    ax.text(11, 12.8, "网关层", ha="center", va="center",
            fontproperties=_fp_bold, fontsize=11, color="#7F8C8D")
    nginx = draw_box(5, 11.5, 12, 1, "Nginx 反向代理 + 静态资源托管", "#3498DB")

    # 第3层：应用层
    ax.text(11, 10.8, "应用层", ha="center", va="center",
            fontproperties=_fp_bold, fontsize=11, color="#7F8C8D")
    fastapi = draw_box(2, 9, 8, 1.5, "FastAPI 后端\nAPI 路由 / 业务逻辑 / 数据访问\n(前后台两套路由前缀隔离)", "#E67E22")
    ai_layer = draw_box(12, 9, 8, 1.5, "AI 集成层\n通义千问 VL (图像识别)\n通义千问 LLM (名称规范化+补全)", "#9B59B6")

    # 第4层：数据层
    ax.text(11, 8.3, "数据层", ha="center", va="center",
            fontproperties=_fp_bold, fontsize=11, color="#7F8C8D")
    mysql = draw_box(1, 6.5, 5, 1.2, "MySQL 8.0\n(9 张业务表)", "#3498DB")
    redis = draw_box(7, 6.5, 5, 1.2, "Redis 7\n(缓存 / 限流 / 会话)", "#E74C3C")
    oss = draw_box(13, 6.5, 5, 1.2, "阿里云 OSS\n(用户图片存储)", "#F39C12")
    alembic = draw_box(19, 6.5, 2, 1.2, "Alembic\n(迁移)", "#95A5A6")

    # 第5层：基础设施
    ax.text(11, 5.8, "基础设施层", ha="center", va="center",
            fontproperties=_fp_bold, fontsize=11, color="#7F8C8D")
    docker = draw_box(3, 4.2, 16, 1, "Docker Compose (4 容器: Nginx + FastAPI + MySQL + Redis)", "#34495E")

    # 连线 - 用户层到网关层
    # 前台用户 H5 底部中心 -> Nginx 顶部
    draw_arrow(user_h5[0] + user_h5[2]/2, user_h5[1],
               nginx[0] + nginx[2]/3, nginx[1] + nginx[3], "HTTP")
    # 后台管理 PC 底部中心 -> Nginx 顶部
    draw_arrow(admin_pc[0] + admin_pc[2]/2, admin_pc[1],
               nginx[0] + 2*nginx[2]/3, nginx[1] + nginx[3], "HTTP")

    # 连线 - 网关层到应用层
    # Nginx 底部左侧 -> FastAPI 顶部
    draw_arrow(nginx[0] + nginx[2]/3, nginx[1],
               fastapi[0] + fastapi[2]/2, fastapi[1] + fastapi[3], "反向代理")
    # Nginx 底部右侧 -> AI 集成层 顶部
    draw_arrow(nginx[0] + 2*nginx[2]/3, nginx[1],
               ai_layer[0] + ai_layer[2]/2, ai_layer[1] + ai_layer[3], "反向代理")

    # 连线 - 应用层到数据层
    # FastAPI 底部 -> MySQL 顶部
    draw_arrow(fastapi[0] + fastapi[2]/4, fastapi[1],
               mysql[0] + mysql[2]/2, mysql[1] + mysql[3], "SQLAlchemy")
    # FastAPI 底部 -> Redis 顶部
    draw_arrow(fastapi[0] + 3*fastapi[2]/4, fastapi[1],
               redis[0] + redis[2]/2, redis[1] + redis[3], "Redis Client")
    # AI 集成层 底部 -> OSS 顶部
    draw_arrow(ai_layer[0] + ai_layer[2]/3, ai_layer[1],
               oss[0] + oss[2]/2, oss[1] + oss[3], "OSS SDK")
    # AI 集成层 左侧 -> FastAPI 右侧 (httpx 调用)
    draw_arrow(ai_layer[0], ai_layer[1] + ai_layer[3]/2,
               fastapi[0] + fastapi[2], fastapi[1] + fastapi[3]/2, "httpx")

    # 连线 - 数据层到基础设施层
    # MySQL 底部 -> Docker 顶部
    draw_arrow(mysql[0] + mysql[2]/2, mysql[1],
               docker[0] + docker[2]/4, docker[1] + docker[3])
    # Redis 底部 -> Docker 顶部
    draw_arrow(redis[0] + redis[2]/2, redis[1],
               docker[0] + docker[2]/2, docker[1] + docker[3])
    # OSS 底部 -> Docker 顶部
    draw_arrow(oss[0] + oss[2]/2, oss[1],
               docker[0] + 3*docker[2]/4, docker[1] + docker[3])

    return save_fig(fig, "architecture_diagram.png")


# ══════════════════════════════════════════════════════════════
# 3. 功能结构图
# ══════════════════════════════════════════════════════════════
def draw_functional_structure():
    fig, ax = plt.subplots(figsize=(32, 14))
    ax.set_xlim(0, 32)
    ax.set_ylim(0, 14)
    ax.axis("off")
    fig.patch.set_facecolor("#FAFBFC")
    ax.set_facecolor("#FAFBFC")

    ax.text(16, 13.5, "智能垃圾分类指导系统 — 功能结构图", ha="center", va="center",
            fontproperties=_fp_title, color="#2C3E50")

    def draw_node(x, y, w, h, text, color="#3498DB", fontsize=7):
        rect = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02",
                               linewidth=1.0, edgecolor=color, facecolor=color, alpha=0.12)
        ax.add_patch(rect)
        border = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02",
                                 linewidth=1.0, edgecolor=color, facecolor="none")
        ax.add_patch(border)
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontproperties=_fp, fontsize=fontsize, color="#2C3E50")

    # ══════════════════════════════════════════════════════════════
    # 根节点
    # ══════════════════════════════════════════════════════════════
    draw_node(12, 12.5, 8, 0.5, "智能垃圾分类指导系统", "#2C3E50", 10)

    # ══════════════════════════════════════════════════════════════
    # 一级模块（一行，y=11.0）
    # ══════════════════════════════════════════════════════════════
    ax.plot([16, 16], [12.5, 11.8], color="#7F8C8D", lw=1.2)
    ax.plot([5, 27], [11.8, 11.8], color="#7F8C8D", lw=1.2)
    ax.plot([5, 5], [11.8, 11.5], color="#7F8C8D", lw=1.2)
    ax.plot([16, 16], [11.8, 11.5], color="#7F8C8D", lw=1.2)
    ax.plot([27, 27], [11.8, 11.5], color="#7F8C8D", lw=1.2)

    draw_node(2, 11.0, 6, 0.5, "前台用户功能", "#27AE60", 9)
    draw_node(13, 11.0, 6, 0.5, "后台管理功能", "#E67E22", 9)
    draw_node(24, 11.0, 6, 0.5, "AI 智能功能", "#9B59B6", 9)

    # ══════════════════════════════════════════════════════════════
    # 二级功能（一行，y=9.0，间距足够大给CRUD留空间）
    # ══════════════════════════════════════════════════════════════

    # 前台用户功能 -> 子功能（7个，间距1.3，拍照识别和登录登出在前面）
    ax.plot([5, 5], [11.0, 10.3], color="#7F8C8D", lw=1.0)
    ax.plot([1, 9], [10.3, 10.3], color="#7F8C8D", lw=1.0)
    sub_funcs_1 = ["拍照识别", "登录/登出", "账号注册", "文字查询", "切换城市", "历史记录", "意见反馈"]
    for i, name in enumerate(sub_funcs_1):
        x = 0.5 + i * 1.3
        ax.plot([x + 0.5, x + 0.5], [10.3, 10.0], color="#7F8C8D", lw=0.7)
        draw_node(x, 9.0, 1.05, 0.5, name, "#27AE60", 6.5)

    # 后台管理功能 -> 子功能（7个，间距1.3，垃圾数据管理在前面，日志查看在第4位）
    ax.plot([16, 16], [11.0, 10.3], color="#7F8C8D", lw=1.0)
    ax.plot([12, 20], [10.3, 10.3], color="#7F8C8D", lw=1.0)
    sub_funcs_2 = ["垃圾数据管理", "管理员登录", "城市分类配置", "日志查看", "反馈处理", "用户管理", "数据统计"]
    for i, name in enumerate(sub_funcs_2):
        x = 11.5 + i * 1.3
        ax.plot([x + 0.5, x + 0.5], [10.3, 10.0], color="#7F8C8D", lw=0.7)
        draw_node(x, 9.0, 1.05, 0.5, name, "#E67E22", 6.5)

    # AI 智能功能 -> 子功能（4个，间距2.2）
    ax.plot([27, 27], [11.0, 10.3], color="#7F8C8D", lw=1.0)
    ax.plot([24, 30], [10.3, 10.3], color="#7F8C8D", lw=1.0)
    sub_funcs_3 = ["图像识别", "名称规范化", "分类详情补全", "别名自动沉淀"]
    for i, name in enumerate(sub_funcs_3):
        x = 23.5 + i * 1.7
        ax.plot([x + 0.7, x + 0.7], [10.3, 10.0], color="#7F8C8D", lw=0.7)
        draw_node(x, 9.0, 1.45, 0.5, name, "#9B59B6", 7)

    # ══════════════════════════════════════════════════════════════
    # 三级CRUD操作（一行，y=7.0，对齐到对应的二级功能下方）
    # ══════════════════════════════════════════════════════════════

    # 拍照识别 -> CRUD（第1个子功能，中心 x=0.5+0.525=1.025）
    parent_center = 0.5 + 0.525  # 二级功能中心
    crud_xs = [0.4 + i * 0.48 for i in range(4)]  # CRUD节点x坐标
    crud_centers = [x + 0.21 for x in crud_xs]  # CRUD节点中心
    ax.plot([parent_center, parent_center], [9.0, 8.3], color="#7F8C8D", lw=0.6)
    ax.plot([crud_centers[0], crud_centers[-1]], [8.3, 8.3], color="#7F8C8D", lw=0.6)
    for i, item in enumerate(["调起相机", "压缩上传", "VL识别", "展示结果"]):
        ax.plot([crud_centers[i], crud_centers[i]], [8.3, 8.0], color="#7F8C8D", lw=0.5)
        draw_node(crud_xs[i], 7.0, 0.42, 0.55, item, "#D5F5E3", 5.5)

    # 文字查询 -> CRUD（第4个子功能，中心 x=0.5+3*1.3+0.525=4.925）
    parent_center = 0.5 + 3 * 1.3 + 0.525
    crud_xs = [4.3 + i * 0.48 for i in range(4)]
    crud_centers = [x + 0.21 for x in crud_xs]
    ax.plot([parent_center, parent_center], [9.0, 8.3], color="#7F8C8D", lw=0.6)
    ax.plot([crud_centers[0], crud_centers[-1]], [8.3, 8.3], color="#7F8C8D", lw=0.6)
    for i, item in enumerate(["输入名称", "防抖提交", "LLM规范", "返回详情"]):
        ax.plot([crud_centers[i], crud_centers[i]], [8.3, 8.0], color="#7F8C8D", lw=0.5)
        draw_node(crud_xs[i], 7.0, 0.42, 0.55, item, "#D5F5E3", 5.5)

    # 垃圾数据管理 -> CRUD（第1个子功能，中心 x=11.5+0.525=12.025）
    parent_center = 11.5 + 0.525
    crud_xs = [11.4 + i * 0.48 for i in range(4)]
    crud_centers = [x + 0.21 for x in crud_xs]
    ax.plot([parent_center, parent_center], [9.0, 8.3], color="#7F8C8D", lw=0.6)
    ax.plot([crud_centers[0], crud_centers[-1]], [8.3, 8.3], color="#7F8C8D", lw=0.6)
    for i, item in enumerate(["增删改查", "补全审核", "别名管理", "导入导出"]):
        ax.plot([crud_centers[i], crud_centers[i]], [8.3, 8.0], color="#7F8C8D", lw=0.5)
        draw_node(crud_xs[i], 7.0, 0.42, 0.55, item, "#FADBD8", 5.5)

    # 城市分类配置 -> CRUD（第3个子功能，中心 x=11.5+2*1.3+0.525=14.625）
    parent_center = 11.5 + 2 * 1.3 + 0.525
    crud_xs = [14.0 + i * 0.48 for i in range(3)]
    crud_centers = [x + 0.21 for x in crud_xs]
    ax.plot([parent_center, parent_center], [9.0, 8.3], color="#7F8C8D", lw=0.6)
    ax.plot([crud_centers[0], crud_centers[-1]], [8.3, 8.3], color="#7F8C8D", lw=0.6)
    for i, item in enumerate(["城市CRUD", "分类CRUD", "启用停用"]):
        ax.plot([crud_centers[i], crud_centers[i]], [8.3, 8.0], color="#7F8C8D", lw=0.5)
        draw_node(crud_xs[i], 7.0, 0.42, 0.55, item, "#FADBD8", 5.5)

    # 用户管理 -> CRUD（第6个子功能，中心 x=11.5+5*1.3+0.525=18.525）
    parent_center = 11.5 + 5 * 1.3 + 0.525
    crud_xs = [17.9 + i * 0.48 for i in range(3)]
    crud_centers = [x + 0.21 for x in crud_xs]
    ax.plot([parent_center, parent_center], [9.0, 8.3], color="#7F8C8D", lw=0.6)
    ax.plot([crud_centers[0], crud_centers[-1]], [8.3, 8.3], color="#7F8C8D", lw=0.6)
    for i, item in enumerate(["用户列表", "搜索查询", "启用停用"]):
        ax.plot([crud_centers[i], crud_centers[i]], [8.3, 8.0], color="#7F8C8D", lw=0.5)
        draw_node(crud_xs[i], 7.0, 0.42, 0.55, item, "#FADBD8", 5.5)

    # 图像识别 -> CRUD（第1个子功能，中心 x=23.5+0.725=24.225）
    parent_center = 23.5 + 0.725
    crud_xs = [23.6 + i * 0.52 for i in range(3)]
    crud_centers = [x + 0.24 for x in crud_xs]
    ax.plot([parent_center, parent_center], [9.0, 8.3], color="#7F8C8D", lw=0.6)
    ax.plot([crud_centers[0], crud_centers[-1]], [8.3, 8.3], color="#7F8C8D", lw=0.6)
    for i, item in enumerate(["上传图片", "调用API", "返回结果"]):
        ax.plot([crud_centers[i], crud_centers[i]], [8.3, 8.0], color="#7F8C8D", lw=0.5)
        draw_node(crud_xs[i], 7.0, 0.48, 0.55, item, "#E8DAEF", 5.5)

    # 名称规范化 -> CRUD（第2个子功能，中心 x=23.5+1.7+0.725=25.925）
    parent_center = 23.5 + 1.7 + 0.725
    crud_xs = [25.3 + i * 0.52 for i in range(3)]
    crud_centers = [x + 0.24 for x in crud_xs]
    ax.plot([parent_center, parent_center], [9.0, 8.3], color="#7F8C8D", lw=0.6)
    ax.plot([crud_centers[0], crud_centers[-1]], [8.3, 8.3], color="#7F8C8D", lw=0.6)
    for i, item in enumerate(["提取名称", "LLM处理", "返回标准名"]):
        ax.plot([crud_centers[i], crud_centers[i]], [8.3, 8.0], color="#7F8C8D", lw=0.5)
        draw_node(crud_xs[i], 7.0, 0.48, 0.55, item, "#E8DAEF", 5.5)

    # 分类详情补全 -> CRUD（第3个子功能，中心 x=23.5+2*1.7+0.725=27.625）
    parent_center = 23.5 + 2 * 1.7 + 0.725
    crud_xs = [27.0 + i * 0.52 for i in range(3)]
    crud_centers = [x + 0.24 for x in crud_xs]
    ax.plot([parent_center, parent_center], [9.0, 8.3], color="#7F8C8D", lw=0.6)
    ax.plot([crud_centers[0], crud_centers[-1]], [8.3, 8.3], color="#7F8C8D", lw=0.6)
    for i, item in enumerate(["接收名称", "LLM生成", "写入DB"]):
        ax.plot([crud_centers[i], crud_centers[i]], [8.3, 8.0], color="#7F8C8D", lw=0.5)
        draw_node(crud_xs[i], 7.0, 0.48, 0.55, item, "#E8DAEF", 5.5)

    # 别名自动沉淀 -> CRUD（第4个子功能，中心 x=23.5+3*1.7+0.725=29.325）
    parent_center = 23.5 + 3 * 1.7 + 0.725
    crud_xs = [28.7 + i * 0.52 for i in range(3)]
    crud_centers = [x + 0.24 for x in crud_xs]
    ax.plot([parent_center, parent_center], [9.0, 8.3], color="#7F8C8D", lw=0.6)
    ax.plot([crud_centers[0], crud_centers[-1]], [8.3, 8.3], color="#7F8C8D", lw=0.6)
    for i, item in enumerate(["获取原名", "获取标准名", "写入别名"]):
        ax.plot([crud_centers[i], crud_centers[i]], [8.3, 8.0], color="#7F8C8D", lw=0.5)
        draw_node(crud_xs[i], 7.0, 0.48, 0.55, item, "#E8DAEF", 5.5)

    return save_fig(fig, "functional_structure.png")


# ══════════════════════════════════════════════════════════════
# 4. 类图
# ══════════════════════════════════════════════════════════════
def draw_class_diagram():
    fig, ax = plt.subplots(figsize=(24, 18))
    ax.set_xlim(0, 24)
    ax.set_ylim(0, 18)
    ax.axis("off")
    fig.patch.set_facecolor("#FAFBFC")
    ax.set_facecolor("#FAFBFC")

    ax.text(12, 17.5, "智能垃圾分类指导系统 — 核心类图", ha="center", va="center",
            fontproperties=_fp_title, color="#2C3E50")

    def draw_class_box(x, y, name, attrs, methods, w=4.5, color="#3498DB"):
        row_h = 0.32
        header_h = 0.45
        attr_h = len(attrs) * row_h + 0.1
        method_h = len(methods) * row_h + 0.1
        total_h = header_h + attr_h + method_h

        # 类名头部
        header = FancyBboxPatch((x, y - header_h), w, header_h,
                                 boxstyle="round,pad=0.02", linewidth=1.5,
                                 edgecolor=color, facecolor=color)
        ax.add_patch(header)
        ax.text(x + w / 2, y - header_h / 2, name, ha="center", va="center",
                fontproperties=_fp_bold, fontsize=9, color="white")

        # 属性区
        attr_bg = FancyBboxPatch((x, y - header_h - attr_h), w, attr_h,
                                  boxstyle="round,pad=0.02", linewidth=1,
                                  edgecolor=color, facecolor="#FAFBFC")
        ax.add_patch(attr_bg)
        for i, attr in enumerate(attrs):
            ax.text(x + 0.1, y - header_h - 0.15 - i * row_h, attr,
                    ha="left", va="center", fontsize=7, family="monospace", color="#2C3E50")

        # 方法区
        method_bg = FancyBboxPatch((x, y - header_h - attr_h - method_h), w, method_h,
                                    boxstyle="round,pad=0.02", linewidth=1,
                                    edgecolor=color, facecolor="#FAFBFC")
        ax.add_patch(method_bg)
        for i, method in enumerate(methods):
            ax.text(x + 0.1, y - header_h - attr_h - 0.15 - i * row_h, method,
                    ha="left", va="center", fontsize=7, family="monospace", color="#2C3E50")

        # 分隔线
        ax.plot([x, x + w], [y - header_h - attr_h, y - header_h - attr_h],
                color=color, linewidth=0.8)

        return (x, y, w, total_h)

    def draw_relation_line(cls1, cls2, label="", style="solid", side="bottom-top"):
        """绘制关系线，从指定边缘连接"""
        x1, y1, w1, h1 = cls1
        x2, y2, w2, h2 = cls2

        # 根据连接方向计算起点和终点
        if side == "bottom-top":
            # cls1 底部 -> cls2 顶部
            sx, sy = x1 + w1/2, y1 - h1
            ex, ey = x2 + w2/2, y2
        elif side == "top-bottom":
            # cls1 顶部 -> cls2 底部
            sx, sy = x1 + w1/2, y1
            ex, ey = x2 + w2/2, y2 - h2
        elif side == "right-left":
            # cls1 右侧 -> cls2 左侧
            sx, sy = x1 + w1, y1 - h1/2
            ex, ey = x2, y2 - h2/2
        elif side == "left-right":
            # cls1 左侧 -> cls2 右侧
            sx, sy = x1, y1 - h1/2
            ex, ey = x2 + w2, y2 - h2/2
        else:
            # 默认中心到中心
            sx, sy = x1 + w1/2, y1 - h1/2
            ex, ey = x2 + w2/2, y2 - h2/2

        ls = "-" if style == "solid" else "--"

        # 使用折线避免交叉
        if side in ["bottom-top", "top-bottom"] and abs(sx - ex) > 1:
            # 垂直连接但水平有距离，用折线
            mid_y = (sy + ey) / 2
            ax.plot([sx, sx], [sy, mid_y], color="#7F8C8D", lw=1.2, ls=ls)
            ax.plot([sx, ex], [mid_y, mid_y], color="#7F8C8D", lw=1.2, ls=ls)
            ax.plot([ex, ex], [mid_y, ey], color="#7F8C8D", lw=1.2, ls=ls)
            ax.annotate("", xy=(ex, ey), xytext=(ex, mid_y),
                        arrowprops=dict(arrowstyle="-|>", color="#7F8C8D", lw=1.2, ls=ls))
        elif side in ["right-left", "left-right"] and abs(sy - ey) > 1:
            # 水平连接但垂直有距离，用折线
            mid_x = (sx + ex) / 2
            ax.plot([sx, mid_x], [sy, sy], color="#7F8C8D", lw=1.2, ls=ls)
            ax.plot([mid_x, mid_x], [sy, ey], color="#7F8C8D", lw=1.2, ls=ls)
            ax.plot([mid_x, ex], [ey, ey], color="#7F8C8D", lw=1.2, ls=ls)
            ax.annotate("", xy=(ex, ey), xytext=(mid_x, ey),
                        arrowprops=dict(arrowstyle="-|>", color="#7F8C8D", lw=1.2, ls=ls))
        else:
            # 直线连接
            ax.annotate("", xy=(ex, ey), xytext=(sx, sy),
                        arrowprops=dict(arrowstyle="-|>", color="#7F8C8D", lw=1.2, ls=ls))

        if label:
            mx, my = (sx + ex) / 2, (sy + ey) / 2
            ax.text(mx + 0.15, my + 0.15, label, fontsize=7, color="#E74C3C",
                    ha="center", va="center", fontproperties=_fp)

    # ══════════════════════════════════════════════════════════════
    # 重新布局：按功能模块分组，避免线交叉
    # ══════════════════════════════════════════════════════════════

    classes = {}

    # ── 左侧：用户模块 ──────────────────────────────────────
    classes["UserService"] = draw_class_box(
        0.5, 16, "UserService",
        ["user_repo: UserRepository", "redis: RedisClient"],
        ["register()", "login()", "get_user_by_id()"]
    )

    classes["UserRepository"] = draw_class_box(
        0.5, 12, "UserRepository",
        ["db: Session"],
        ["create()", "find_by_username()", "update_city()"]
    )

    classes["User"] = draw_class_box(
        0.5, 8.5, "User (Model)",
        ["id: int", "username: str", "password_hash: str", "current_city_id: int", "enabled: bool"],
        []
    )

    # ── 中间：识别模块（核心）────────────────────────────────
    classes["RecognitionService"] = draw_class_box(
        6, 16, "RecognitionService",
        ["item_repo: ItemRepository", "alias_repo: AliasRepo", "vl_client: QwenVL", "llm_client: QwenLLM"],
        ["recognize_image()", "query_text()", "normalize_name()", "complete_item()"]
    )

    classes["ItemRepository"] = draw_class_box(
        6, 12, "ItemRepository",
        ["db: Session"],
        ["find_by_name_or_alias()", "create()", "update()", "list_pending()"]
    )

    classes["Item"] = draw_class_box(
        6, 8.5, "Item (Model)",
        ["id: int", "canonical_name: str", "city_id: int", "category_id: int", "source: str", "verified: bool"],
        []
    )

    classes["Category"] = draw_class_box(
        6, 5, "Category (Model)",
        ["id: int", "city_id: int", "name: str", "code: str", "color: str"],
        []
    )

    # ── 右上：历史模块 ──────────────────────────────────────
    classes["HistoryService"] = draw_class_box(
        12.5, 16, "HistoryService",
        ["history_repo: HistoryRepository"],
        ["save()", "list_by_user()", "delete()"]
    )

    classes["HistoryRepository"] = draw_class_box(
        12.5, 12, "HistoryRepository",
        ["db: Session"],
        ["create()", "list_by_user()", "delete()"]
    )

    classes["History"] = draw_class_box(
        12.5, 8.5, "History (Model)",
        ["id: int", "user_id: int", "query_type: str", "query_text: str", "result_json: JSON"],
        []
    )

    # ── 右侧：反馈模块 ──────────────────────────────────────
    classes["FeedbackService"] = draw_class_box(
        18.5, 16, "FeedbackService",
        ["feedback_repo: FeedbackRepository"],
        ["submit()", "list_all()", "reply()"]
    )

    classes["FeedbackRepository"] = draw_class_box(
        18.5, 12, "FeedbackRepository",
        ["db: Session"],
        ["create()", "list_all()", "update_status()"]
    )

    classes["Feedback"] = draw_class_box(
        18.5, 8.5, "Feedback (Model)",
        ["id: int", "user_id: int", "content: str", "status: str", "reply: str"],
        []
    )

    # ── AI 客户端（右侧独立）────────────────────────────────
    classes["QwenVLClient"] = draw_class_box(
        18.5, 5, "QwenVLClient",
        ["api_key: str", "model: str"],
        ["recognize(image_url) -> List[str]"]
    )

    classes["QwenLLMClient"] = draw_class_box(
        18.5, 2, "QwenLLMClient",
        ["api_key: str", "model: str"],
        ["normalize(text) -> str", "complete(name, city) -> Item"]
    )

    # ══════════════════════════════════════════════════════════════
    # 绘制关系线（使用边缘连接，避免交叉）
    # ══════════════════════════════════════════════════════════════

    # 用户模块内部：Service -> Repository -> Model
    draw_relation_line(classes["UserService"], classes["UserRepository"], "", "solid", "bottom-top")
    draw_relation_line(classes["UserRepository"], classes["User"], "", "solid", "bottom-top")

    # 识别模块内部：Service -> Repository -> Model
    draw_relation_line(classes["RecognitionService"], classes["ItemRepository"], "", "solid", "bottom-top")
    draw_relation_line(classes["ItemRepository"], classes["Item"], "", "solid", "bottom-top")
    draw_relation_line(classes["Item"], classes["Category"], "N:1", "solid", "bottom-top")

    # 历史模块内部
    draw_relation_line(classes["HistoryService"], classes["HistoryRepository"], "", "solid", "bottom-top")
    draw_relation_line(classes["HistoryRepository"], classes["History"], "", "solid", "bottom-top")

    # 反馈模块内部
    draw_relation_line(classes["FeedbackService"], classes["FeedbackRepository"], "", "solid", "bottom-top")
    draw_relation_line(classes["FeedbackRepository"], classes["Feedback"], "", "solid", "bottom-top")

    # 跨模块关系：History -> User (外键)
    draw_relation_line(classes["History"], classes["User"], "N:1", "solid", "left-right")

    # 跨模块关系：Feedback -> User (外键)
    draw_relation_line(classes["Feedback"], classes["User"], "N:1", "solid", "left-right")

    # AI 客户端 -> RecognitionService
    draw_relation_line(classes["QwenVLClient"], classes["RecognitionService"], "", "solid", "top-bottom")
    draw_relation_line(classes["QwenLLMClient"], classes["RecognitionService"], "", "solid", "top-bottom")

    return save_fig(fig, "class_diagram.png")


# ══════════════════════════════════════════════════════════════
# 5. 活动图 - 注册
# ══════════════════════════════════════════════════════════════
def draw_register_activity():
    fig, ax = plt.subplots(figsize=(10, 16))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 16)
    ax.axis("off")
    fig.patch.set_facecolor("#FAFBFC")
    ax.set_facecolor("#FAFBFC")

    ax.text(5, 15.5, "注册功能活动图", ha="center", va="center",
            fontproperties=_fp_title, color="#2C3E50")

    def draw_activity(x, y, text, w=3, h=0.5, color="#3498DB"):
        rect = FancyBboxPatch((x - w/2, y - h/2), w, h, boxstyle="round,pad=0.05",
                               linewidth=1.5, edgecolor=color, facecolor=color, alpha=0.15)
        ax.add_patch(rect)
        ax.text(x, y, text, ha="center", va="center", fontproperties=_fp, fontsize=9, color="#2C3E50")

    def draw_decision(x, y, text, size=0.8):
        diamond = plt.Polygon([(x, y+size), (x+size, y), (x, y-size), (x-size, y)],
                               facecolor="#FFF3CD", edgecolor="#F39C12", linewidth=1.5)
        ax.add_patch(diamond)
        ax.text(x, y, text, ha="center", va="center", fontproperties=_fp, fontsize=7, color="#2C3E50")

    def draw_start_end(x, y, text, is_start=True):
        circle = plt.Circle((x, y), 0.3, color="#27AE60" if is_start else "#E74C3C",
                             fill=True, linewidth=2)
        ax.add_patch(circle)
        ax.text(x, y, text, ha="center", va="center", fontproperties=_fp_bold,
                fontsize=8, color="white")

    def draw_arrow(x1, y1, x2, y2, label=""):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", color="#7F8C8D", lw=1.2))
        if label:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            ax.text(mx + 0.15, my, label, fontsize=7, color="#E74C3C",
                    ha="left", va="center", fontproperties=_fp)

    # 开始
    draw_start_end(5, 14.5, "开始", True)
    draw_arrow(5, 14.2, 5, 13.7)

    # 流程
    draw_activity(5, 13.4, "用户点击注册")
    draw_arrow(5, 13.15, 5, 12.6)

    draw_activity(5, 12.3, "填写用户名、密码、确认密码")
    draw_arrow(5, 12.05, 5, 11.5)

    draw_decision(5, 11.2, "校验", 0.6)
    draw_arrow(5, 10.9, 5, 10.4)

    # 校验失败分支
    draw_activity(8, 11.2, "提示错误信息", w=2.5)
    ax.annotate("", xy=(6.75, 11.2), xytext=(5.6, 11.2),
                arrowprops=dict(arrowstyle="-|>", color="#E74C3C", lw=1.2))
    ax.text(6.5, 11.4, "失败", fontsize=7, color="#E74C3C", fontproperties=_fp)

    # 校验成功
    draw_activity(5, 10.1, "密码 bcrypt 加密")
    draw_arrow(5, 9.85, 5, 9.3)

    draw_activity(5, 9.0, "写入 users 表")
    draw_arrow(5, 8.75, 5, 8.2)

    draw_activity(5, 7.9, "生成 JWT Token")
    draw_arrow(5, 7.65, 5, 7.1)

    draw_activity(5, 6.8, "返回用户信息 + Token")
    draw_arrow(5, 6.55, 5, 6.0)

    draw_activity(5, 5.7, "前端保存 Token → 跳转首页")
    draw_arrow(5, 5.45, 5, 4.9)

    # 结束
    draw_start_end(5, 4.6, "结束", False)

    return save_fig(fig, "activity_register.png")


# ══════════════════════════════════════════════════════════════
# 6. 活动图 - 登录
# ══════════════════════════════════════════════════════════════
def draw_login_activity():
    fig, ax = plt.subplots(figsize=(10, 16))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 16)
    ax.axis("off")
    fig.patch.set_facecolor("#FAFBFC")
    ax.set_facecolor("#FAFBFC")

    ax.text(5, 15.5, "登录功能活动图", ha="center", va="center",
            fontproperties=_fp_title, color="#2C3E50")

    def draw_activity(x, y, text, w=3, h=0.5, color="#3498DB"):
        rect = FancyBboxPatch((x - w/2, y - h/2), w, h, boxstyle="round,pad=0.05",
                               linewidth=1.5, edgecolor=color, facecolor=color, alpha=0.15)
        ax.add_patch(rect)
        ax.text(x, y, text, ha="center", va="center", fontproperties=_fp, fontsize=9, color="#2C3E50")

    def draw_decision(x, y, text, size=0.8):
        diamond = plt.Polygon([(x, y+size), (x+size, y), (x, y-size), (x-size, y)],
                               facecolor="#FFF3CD", edgecolor="#F39C12", linewidth=1.5)
        ax.add_patch(diamond)
        ax.text(x, y, text, ha="center", va="center", fontproperties=_fp, fontsize=7, color="#2C3E50")

    def draw_start_end(x, y, text, is_start=True):
        circle = plt.Circle((x, y), 0.3, color="#27AE60" if is_start else "#E74C3C",
                             fill=True, linewidth=2)
        ax.add_patch(circle)
        ax.text(x, y, text, ha="center", va="center", fontproperties=_fp_bold,
                fontsize=8, color="white")

    def draw_arrow(x1, y1, x2, y2, label=""):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", color="#7F8C8D", lw=1.2))
        if label:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            ax.text(mx + 0.15, my, label, fontsize=7, color="#E74C3C",
                    ha="left", va="center", fontproperties=_fp)

    # 开始
    draw_start_end(5, 14.5, "开始", True)
    draw_arrow(5, 14.2, 5, 13.7)

    draw_activity(5, 13.4, "用户输入用户名和密码")
    draw_arrow(5, 13.15, 5, 12.6)

    draw_activity(5, 12.3, "点击登录按钮")
    draw_arrow(5, 12.05, 5, 11.5)

    draw_activity(5, 11.2, "查询 users 表")
    draw_arrow(5, 10.95, 5, 10.4)

    draw_decision(5, 10.1, "验证", 0.6)
    draw_arrow(5, 9.8, 5, 9.3)

    # 失败分支
    draw_activity(8.5, 10.1, "提示账号或密码错误", w=2.5)
    ax.annotate("", xy=(8.2, 10.1), xytext=(5.6, 10.1),
                arrowprops=dict(arrowstyle="-|>", color="#E74C3C", lw=1.2))
    ax.text(6.8, 10.3, "失败", fontsize=7, color="#E74C3C", fontproperties=_fp)

    # 检查 enabled
    draw_decision(5, 9.0, "启用?", 0.6)
    draw_arrow(5, 8.7, 5, 8.2)

    # 未启用分支
    draw_activity(8.5, 9.0, "提示账号已停用", w=2.5)
    ax.annotate("", xy=(8.2, 9.0), xytext=(5.6, 9.0),
                arrowprops=dict(arrowstyle="-|>", color="#E74C3C", lw=1.2))
    ax.text(6.8, 9.2, "否", fontsize=7, color="#E74C3C", fontproperties=_fp)

    # 成功
    draw_activity(5, 7.9, "bcrypt 校验密码")
    draw_arrow(5, 7.65, 5, 7.1)

    draw_activity(5, 6.8, "生成 JWT Token")
    draw_arrow(5, 6.55, 5, 6.0)

    draw_activity(5, 5.7, "更新 last_login_at")
    draw_arrow(5, 5.45, 5, 4.9)

    draw_activity(5, 4.6, "返回 Token + 用户信息")
    draw_arrow(5, 4.35, 5, 3.8)

    draw_activity(5, 3.5, "前端保存 Token → 跳转首页")
    draw_arrow(5, 3.25, 5, 2.7)

    draw_start_end(5, 2.4, "结束", False)

    return save_fig(fig, "activity_login.png")


# ══════════════════════════════════════════════════════════════
# 7. 活动图 - 垃圾分类查询（核心流程）
# ══════════════════════════════════════════════════════════════
def draw_recognition_activity():
    fig, ax = plt.subplots(figsize=(14, 20))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 20)
    ax.axis("off")
    fig.patch.set_facecolor("#FAFBFC")
    ax.set_facecolor("#FAFBFC")

    ax.text(7, 19.5, "垃圾分类查询活动图（拍照识别 / 文字查询）", ha="center", va="center",
            fontproperties=_fp_title, color="#2C3E50")

    def draw_activity(x, y, text, w=4, h=0.5, color="#3498DB"):
        rect = FancyBboxPatch((x - w/2, y - h/2), w, h, boxstyle="round,pad=0.05",
                               linewidth=1.5, edgecolor=color, facecolor=color, alpha=0.15)
        ax.add_patch(rect)
        ax.text(x, y, text, ha="center", va="center", fontproperties=_fp, fontsize=8, color="#2C3E50")

    def draw_decision(x, y, text, size=0.7):
        diamond = plt.Polygon([(x, y+size), (x+size, y), (x, y-size), (x-size, y)],
                               facecolor="#FFF3CD", edgecolor="#F39C12", linewidth=1.5)
        ax.add_patch(diamond)
        ax.text(x, y, text, ha="center", va="center", fontproperties=_fp, fontsize=7, color="#2C3E50")

    def draw_start_end(x, y, text, is_start=True):
        circle = plt.Circle((x, y), 0.3, color="#27AE60" if is_start else "#E74C3C",
                             fill=True, linewidth=2)
        ax.add_patch(circle)
        ax.text(x, y, text, ha="center", va="center", fontproperties=_fp_bold,
                fontsize=8, color="white")

    def draw_arrow(x1, y1, x2, y2, label=""):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", color="#7F8C8D", lw=1.2))
        if label:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            ax.text(mx + 0.2, my, label, fontsize=7, color="#E74C3C",
                    ha="left", va="center", fontproperties=_fp)

    def draw_parallel(x1, y1, x2, y2, x3, y3, x4, y4):
        """画并行分支"""
        ax.plot([x1, x2], [y1, y1], color="#7F8C8D", linewidth=1.2)
        ax.plot([x2, x2], [y1, y2], color="#7F8C8D", linewidth=1.2)
        ax.plot([x3, x3], [y3, y4], color="#7F8C8D", linewidth=1.2)
        ax.plot([x3, x4], [y4, y4], color="#7F8C8D", linewidth=1.2)

    # 开始
    draw_start_end(7, 18.8, "开始", True)
    draw_arrow(7, 18.5, 7, 18.0)

    # 用户选择输入方式
    draw_decision(7, 17.7, "输入方式", 0.7)

    # 拍照分支 (左侧)
    draw_activity(3, 17.0, "拍照/选择图片", w=3)
    ax.annotate("", xy=(3, 17.25), xytext=(6.3, 17.7),
                arrowprops=dict(arrowstyle="-|>", color="#27AE60", lw=1.2))
    ax.text(4.5, 17.5, "拍照", fontsize=7, color="#27AE60", fontproperties=_fp)

    draw_activity(3, 16.2, "图片压缩上传", w=3)
    draw_arrow(3, 16.75, 3, 16.45)

    draw_activity(3, 15.4, "上传至 OSS", w=3)
    draw_arrow(3, 15.95, 3, 15.65)

    draw_activity(3, 14.6, "调用通义 VL 识别", w=3)
    draw_arrow(3, 15.15, 3, 14.85)

    draw_activity(3, 13.8, "获取物品名称列表", w=3)
    draw_arrow(3, 14.35, 3, 14.05)

    # 文字分支 (右侧)
    draw_activity(11, 17.0, "输入文字", w=3)
    ax.annotate("", xy=(11, 17.25), xytext=(7.7, 17.7),
                arrowprops=dict(arrowstyle="-|>", color="#3498DB", lw=1.2))
    ax.text(9, 17.5, "文字", fontsize=7, color="#3498DB", fontproperties=_fp)

    draw_activity(11, 16.2, "防抖 300ms", w=3)
    draw_arrow(11, 16.75, 11, 16.45)

    draw_activity(11, 15.4, "提取物品名称", w=3)
    draw_arrow(11, 15.95, 11, 15.65)

    # 汇合
    draw_arrow(3, 13.55, 7, 13.0)
    draw_arrow(11, 15.15, 7, 13.0)

    # 核心处理流程
    draw_activity(7, 12.7, "名称规范化 (LLM)")
    draw_arrow(7, 12.45, 7, 12.0)

    draw_activity(7, 11.7, "DB 查询 (alias → item)")
    draw_arrow(7, 11.45, 7, 10.9)

    draw_decision(7, 10.6, "命中?", 0.7)

    # 命中分支
    draw_activity(3, 10.0, "返回库中已存详情", w=3)
    ax.annotate("", xy=(3, 10.25), xytext=(6.3, 10.6),
                arrowprops=dict(arrowstyle="-|>", color="#27AE60", lw=1.2))
    ax.text(4.5, 10.4, "是", fontsize=7, color="#27AE60", fontproperties=_fp)

    # 未命中分支
    draw_activity(11, 10.0, "LLM 补全分类详情", w=3)
    ax.annotate("", xy=(11, 10.25), xytext=(7.7, 10.6),
                arrowprops=dict(arrowstyle="-|>", color="#E74C3C", lw=1.2))
    ax.text(9, 10.4, "否", fontsize=7, color="#E74C3C", fontproperties=_fp)

    draw_activity(11, 9.0, "写入 items 表 (verified=false)", w=3.5)
    draw_arrow(11, 9.75, 11, 9.25)

    # 汇合
    draw_arrow(3, 9.75, 7, 9.0)
    draw_arrow(11, 8.75, 7, 9.0)

    # 别名沉淀
    draw_activity(7, 8.5, "别名自动沉淀 (item_aliases)")
    draw_arrow(7, 8.25, 7, 7.7)

    # 展示结果
    draw_activity(7, 7.2, "汇总完整分类信息")
    draw_arrow(7, 6.95, 7, 6.5)

    draw_activity(7, 6.2, "展示给用户（分类+定义+处理方式+投放指导）")
    draw_arrow(7, 5.95, 7, 5.5)

    # 写入历史
    draw_activity(7, 5.2, "写入 histories 表")
    draw_arrow(7, 4.95, 7, 4.5)

    # 结束
    draw_start_end(7, 4.2, "结束", False)

    return save_fig(fig, "activity_recognition.png")


# ══════════════════════════════════════════════════════════════
# 主程序
# ══════════════════════════════════════════════════════════════
if __name__ == "__main__":
    print("开始生成项目文档图表...\n")

    draw_usecase_diagram()
    draw_architecture_diagram()
    draw_functional_structure()
    draw_class_diagram()
    draw_register_activity()
    draw_login_activity()
    draw_recognition_activity()

    print("\n✅ 所有图表生成完成！")
    print(f"输出目录: {OUTPUT_DIR}")
