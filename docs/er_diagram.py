"""生成智能垃圾分类系统 ER 图（PNG）—— 分层布局，避免线交叉。"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch
import matplotlib.font_manager as fm

# ── 中文字体 ──────────────────────────────────────────────
_font_path = "/System/Library/Fonts/STHeiti Medium.ttc"
_fp = fm.FontProperties(fname=_font_path)
_fp_bold = fm.FontProperties(fname=_font_path, weight="bold")
_fp_title = fm.FontProperties(fname=_font_path, size=18, weight="bold")
_fp_sub = fm.FontProperties(fname=_font_path, size=10)

# ── 全局设置 ──────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(24, 18))
ax.set_xlim(0, 24)
ax.set_ylim(0, 18)
ax.axis("off")
fig.patch.set_facecolor("#FAFBFC")
ax.set_facecolor("#FAFBFC")

# 颜色
TABLE_BG = "#FFFFFF"
PK_COLOR = "#FFF3CD"
FK_COLOR = "#D1ECF1"
LINE_COLOR = "#6C757D"
TEXT_COLOR = "#212529"
HEADER_TEXT = "#FFFFFF"


def draw_table(x, y, name, columns, header_color="#4A90D9", width=4.5):
    """绘制一个表。columns: [(列名, 类型, 标记), ...]  标记: 'PK'/'FK'/''"""
    row_h = 0.38
    table_h = 0.5 + len(columns) * row_h

    # 表头
    header = FancyBboxPatch(
        (x, y - 0.45), width, 0.45,
        boxstyle="round,pad=0.02", linewidth=1,
        edgecolor=header_color, facecolor=header_color
    )
    ax.add_patch(header)
    ax.text(x + width / 2, y - 0.22, name,
            ha="center", va="center", fontproperties=_fp_bold,
            fontsize=11, color=HEADER_TEXT)

    # 表体
    body = FancyBboxPatch(
        (x, y - table_h), width, table_h - 0.45,
        boxstyle="round,pad=0.02", linewidth=1.2,
        edgecolor=header_color, facecolor=TABLE_BG
    )
    ax.add_patch(body)

    # 列
    for i, (col_name, col_type, mark) in enumerate(columns):
        cy = y - 0.55 - i * row_h
        # 背景色
        if mark == "PK":
            bg = PK_COLOR
        elif mark == "FK":
            bg = FK_COLOR
        else:
            bg = TABLE_BG
        if bg != TABLE_BG:
            rect = FancyBboxPatch(
                (x + 0.05, cy - row_h + 0.05), width - 0.1, row_h - 0.05,
                boxstyle="round,pad=0.01", linewidth=0, facecolor=bg
            )
            ax.add_patch(rect)

        # PK/FK 标记
        prefix = ""
        if mark == "PK":
            prefix = "PK "
        elif mark == "FK":
            prefix = "FK "

        ax.text(x + 0.15, cy - row_h / 2 + 0.02, f"{prefix}{col_name}",
                ha="left", va="center", fontsize=8, color=TEXT_COLOR,
                family="monospace", fontweight="bold" if mark == "PK" else "normal")
        ax.text(x + width - 0.15, cy - row_h / 2 + 0.02, col_type,
                ha="right", va="center", fontsize=7.5, color="#888",
                family="monospace")

    return (x, y, width, table_h)


def draw_relation(x1, y1, w1, h1, x2, y2, w2, h2, label="", style="solid"):
    """在两个表之间画关系线，使用正交路径避免交叉。"""
    # 计算表的中心
    cx1, cy1 = x1 + w1 / 2, y1 - h1 / 2
    cx2, cy2 = x2 + w2 / 2, y2 - h2 / 2

    # 确定连接点（从表的边缘出发）
    # 优先选择距离最近的边
    if abs(cx1 - cx2) > abs(cy1 - cy2):
        # 水平距离更大，从左右边连接
        if cx1 < cx2:
            sx, sy = x1 + w1, cy1
            ex, ey = x2, cy2
        else:
            sx, sy = x1, cy1
            ex, ey = x2 + w2, cy2
    else:
        # 垂直距离更大，从上下边连接
        if cy1 > cy2:
            sx, sy = cx1, y1 - h1
            ex, ey = cx2, y2
        else:
            sx, sy = cx1, y1
            ex, ey = cx2, y2 - h2

    ls = "-" if style == "solid" else "--"

    # 使用正交路径（折线）而不是直线
    # 判断是否需要折线
    if abs(sx - ex) > 0.5 and abs(sy - ey) > 0.5:
        # 需要折线：先水平再垂直，或先垂直再水平
        # 选择更短的路径
        mid_x = (sx + ex) / 2
        mid_y = (sy + ey) / 2

        # 绘制折线
        ax.plot([sx, mid_x], [sy, sy], color=LINE_COLOR, lw=1.3, ls=ls)
        ax.plot([mid_x, mid_x], [sy, ey], color=LINE_COLOR, lw=1.3, ls=ls)
        ax.plot([mid_x, ex], [ey, ey], color=LINE_COLOR, lw=1.3, ls=ls)

        # 箭头
        ax.annotate("", xy=(ex, ey), xytext=(mid_x, ey),
                    arrowprops=dict(arrowstyle="-|>", color=LINE_COLOR, lw=1.3, ls=ls))
    else:
        # 直线连接
        ax.annotate("", xy=(ex, ey), xytext=(sx, sy),
                    arrowprops=dict(arrowstyle="-|>", color=LINE_COLOR, lw=1.3, ls=ls))

    if label:
        # 标签位置在线的中点
        mx = (sx + ex) / 2
        my = (sy + ey) / 2
        ax.text(mx + 0.15, my + 0.2, label, fontsize=7, color="#E74C3C",
                ha="center", va="center", fontproperties=_fp,
                style="italic",
                bbox=dict(boxstyle="round,pad=0.15", facecolor="white",
                          edgecolor="#E74C3C", alpha=0.9))


# ── 分层布局 ──────────────────────────────────────────────
# 第 1 层（顶部）：cities —— 核心维度表
# 第 2 层：users / categories / items —— 直接依赖 cities
# 第 3 层：admins / item_aliases / histories / feedbacks / audit_logs

tables = {}

# ── 第 1 层：cities（顶部中间）────────────────────────────
tables["cities"] = draw_table(9.5, 17.0, "cities", [
    ("id", "INT", "PK"),
    ("name", "VARCHAR(32)", ""),
    ("code", "VARCHAR(16)", ""),
    ("enabled", "BOOLEAN", ""),
    ("sort_order", "INT", ""),
])

# ── 第 2 层：users / categories / items ────────────────────
tables["users"] = draw_table(1.5, 13.0, "users", [
    ("id", "INT", "PK"),
    ("username", "VARCHAR(64)", ""),
    ("password_hash", "VARCHAR(128)", ""),
    ("phone", "VARCHAR(20)", ""),
    ("email", "VARCHAR(128)", ""),
    ("current_city_id", "INT", "FK"),
    ("enabled", "BOOLEAN", ""),
    ("created_at", "DATETIME", ""),
])

tables["categories"] = draw_table(9.5, 13.0, "categories", [
    ("id", "INT", "PK"),
    ("city_id", "INT", "FK"),
    ("name", "VARCHAR(32)", ""),
    ("code", "VARCHAR(16)", ""),
    ("color", "VARCHAR(16)", ""),
    ("sort_order", "INT", ""),
])

tables["items"] = draw_table(17.5, 13.0, "items", [
    ("id", "INT", "PK"),
    ("canonical_name", "VARCHAR(64)", ""),
    ("city_id", "INT", "FK"),
    ("category_id", "INT", "FK"),
    ("definition", "TEXT", ""),
    ("processing_method", "TEXT", ""),
    ("disposal_notes", "TEXT", ""),
    ("source", "VARCHAR(16)", ""),
    ("verified", "BOOLEAN", ""),
    ("created_at", "DATETIME", ""),
    ("updated_at", "DATETIME", ""),
], width=4.8)

# ── 第 3 层：其余表 ────────────────────────────────────────
tables["admins"] = draw_table(1.5, 8.0, "admins", [
    ("id", "INT", "PK"),
    ("username", "VARCHAR(64)", ""),
    ("password_hash", "VARCHAR(128)", ""),
    ("role", "VARCHAR(32)", ""),
    ("enabled", "BOOLEAN", ""),
    ("last_login_at", "DATETIME", ""),
    ("created_at", "DATETIME", ""),
])

tables["histories"] = draw_table(5.5, 4.5, "histories", [
    ("id", "INT", "PK"),
    ("user_id", "INT", "FK"),
    ("query_type", "VARCHAR(16)", ""),
    ("query_text", "VARCHAR(128)", ""),
    ("image_url", "VARCHAR(255)", ""),
    ("result_json", "JSON", ""),
    ("created_at", "DATETIME", ""),
])

tables["feedbacks"] = draw_table(10.0, 8.0, "feedbacks", [
    ("id", "INT", "PK"),
    ("user_id", "INT", "FK"),
    ("content", "TEXT", ""),
    ("contact", "VARCHAR(128)", ""),
    ("image_urls", "JSON", ""),
    ("status", "VARCHAR(16)", ""),
    ("reply", "TEXT", ""),
    ("reply_at", "DATETIME", ""),
    ("replied_by_admin_id", "INT", "FK"),
    ("created_at", "DATETIME", ""),
], width=4.8)

tables["item_aliases"] = draw_table(17.5, 8.0, "item_aliases", [
    ("id", "INT", "PK"),
    ("item_id", "INT", "FK"),
    ("alias_name", "VARCHAR(64)", ""),
])

tables["audit_logs"] = draw_table(17.5, 4.5, "audit_logs", [
    ("id", "INT", "PK"),
    ("admin_id", "INT", "FK"),
    ("action", "VARCHAR(32)", ""),
    ("target_type", "VARCHAR(32)", ""),
    ("target_id", "INT", ""),
    ("payload", "JSON", ""),
    ("created_at", "DATETIME", ""),
])


# ── 画关系线（按层级顺序）────────────────────────────────
# 第 2 层 → 第 1 层
draw_relation(*tables["users"], *tables["cities"], "N:1")
draw_relation(*tables["categories"], *tables["cities"], "N:1")
draw_relation(*tables["items"], *tables["cities"], "N:1")

# 第 2 层内部
draw_relation(*tables["items"], *tables["categories"], "N:1")

# 第 3 层 → 第 2 层
draw_relation(*tables["item_aliases"], *tables["items"], "N:1")
draw_relation(*tables["histories"], *tables["users"], "N:1")
draw_relation(*tables["feedbacks"], *tables["users"], "N:1")
draw_relation(*tables["feedbacks"], *tables["admins"], "N:1")
draw_relation(*tables["audit_logs"], *tables["admins"], "N:1")


# ── 标题 ──────────────────────────────────────────────────
ax.text(12, 17.8, "智能垃圾分类指导系统 — ER 图",
        ha="center", va="center", fontproperties=_fp_title, color="#2C3E50")
ax.text(12, 17.45, "9 Tables  ·  Garbage Classification System",
        ha="center", va="center", fontproperties=_fp_sub, color="#7F8C8D")

# ── 图例 ──────────────────────────────────────────────────
legend_y = 2.0
legend_x = 1.0
ax.add_patch(FancyBboxPatch((legend_x, legend_y - 0.3), 1.2, 0.3,
             boxstyle="round,pad=0.02", facecolor=PK_COLOR, edgecolor="#AAA"))
ax.text(legend_x + 0.6, legend_y - 0.15, "PK", ha="center", va="center",
        fontsize=8, color=TEXT_COLOR, fontweight="bold")
ax.text(legend_x + 1.5, legend_y - 0.15, "= 主键 (Primary Key)", va="center",
        fontsize=8, color=TEXT_COLOR, fontproperties=_fp)

ax.add_patch(FancyBboxPatch((legend_x + 5.0, legend_y - 0.3), 1.2, 0.3,
             boxstyle="round,pad=0.02", facecolor=FK_COLOR, edgecolor="#AAA"))
ax.text(legend_x + 5.6, legend_y - 0.15, "FK", ha="center", va="center",
        fontsize=8, color=TEXT_COLOR, fontweight="bold")
ax.text(legend_x + 6.9, legend_y - 0.15, "= 外键 (Foreign Key)", va="center",
        fontsize=8, color=TEXT_COLOR, fontproperties=_fp)

ax.annotate("", xy=(legend_x + 10.5, legend_y - 0.15),
            xytext=(legend_x + 9.0, legend_y - 0.15),
            arrowprops=dict(arrowstyle="-|>", color=LINE_COLOR, lw=1.3))
ax.text(legend_x + 10.8, legend_y - 0.15, "= 关系 (N:1)", va="center",
        fontsize=8, color=TEXT_COLOR, fontproperties=_fp)

# ── 保存 ──────────────────────────────────────────────────
output = "/Users/petrel/Desktop/作业/软件工程/docs/er_diagram.png"
plt.savefig(output, dpi=180, bbox_inches="tight", pad_inches=0.5,
            facecolor=fig.get_facecolor())
plt.close()
print(f"ER 图已生成: {output}")
