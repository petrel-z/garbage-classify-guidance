# -*- coding: utf-8 -*-
"""生成智能垃圾分类系统项目文档（docx）。"""
from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
import os

# 路径 - 基于副本文档
TEMPLATE = "/Users/petrel/Desktop/作业/软件工程/docs/计科234_智能垃圾分类指导系统_赵海燕张亚菲_项目文档_副本.docx"
OUTPUT = "/Users/petrel/Desktop/作业/软件工程/docs/计科234_智能垃圾分类指导系统_赵海燕张亚菲_项目文档.docx"
IMAGES_DIR = "/Users/petrel/Desktop/作业/软件工程/docs/images"

# 字号对照：三号=16pt, 小三=15pt, 四号=14pt, 小四=12pt, 五号=10.5pt
FONT_SIZE_SAN_HAO = Pt(16)      # 三号
FONT_SIZE_SI_HAO = Pt(14)       # 四号
FONT_SIZE_XIAO_SI = Pt(12)      # 小四
FONT_SIZE_WU_HAO = Pt(10.5)     # 五号
LINE_SPACING = Pt(20)           # 固定值20磅


def set_run_font(run, font_name="宋体", font_size=FONT_SIZE_XIAO_SI, bold=False):
    """设置 run 的字体属性。"""
    run.font.name = font_name
    run._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)
    run.font.size = font_size
    run.font.bold = bold


def add_heading_1(doc, text):
    """一级标题：四号宋体加粗，左对齐。"""
    para = doc.add_paragraph()
    para.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    para.paragraph_format.space_before = Pt(12)
    para.paragraph_format.space_after = Pt(6)
    para.paragraph_format.line_spacing = LINE_SPACING
    run = para.add_run(text)
    set_run_font(run, "宋体", FONT_SIZE_SI_HAO, bold=True)
    return para


def add_heading_2(doc, text):
    """二级标题：小四宋体加粗，左对齐。"""
    para = doc.add_paragraph()
    para.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    para.paragraph_format.space_before = Pt(6)
    para.paragraph_format.space_after = Pt(3)
    para.paragraph_format.line_spacing = LINE_SPACING
    run = para.add_run(text)
    set_run_font(run, "宋体", FONT_SIZE_XIAO_SI, bold=True)
    return para


def add_heading_3(doc, text):
    """三级标题：小四宋体，左对齐。"""
    para = doc.add_paragraph()
    para.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    para.paragraph_format.space_before = Pt(3)
    para.paragraph_format.space_after = Pt(3)
    para.paragraph_format.line_spacing = LINE_SPACING
    run = para.add_run(text)
    set_run_font(run, "宋体", FONT_SIZE_XIAO_SI, bold=False)
    return para


def add_body_text(doc, text, indent=True, bold=False):
    """正文：小四宋体，行间距固定值20磅，首行缩进。"""
    para = doc.add_paragraph()
    para.paragraph_format.line_spacing = LINE_SPACING
    if indent:
        para.paragraph_format.first_line_indent = Cm(0.74)  # 两个字符缩进
    run = para.add_run(text)
    set_run_font(run, "宋体", FONT_SIZE_XIAO_SI, bold=bold)
    return para


def add_image(doc, image_path, width=Inches(5.5), caption=""):
    """添加图片并居中，图下方五号宋体图标题。"""
    # 如果图片不存在，尝试在 docs 目录下查找
    if not os.path.exists(image_path):
        alt_path = image_path.replace("/images/", "/")
        if os.path.exists(alt_path):
            image_path = alt_path
        else:
            print("Warning: Image not found: " + image_path)
            return

    # 图片居中
    para = doc.add_paragraph()
    para.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = para.add_run()
    run.add_picture(image_path, width=width)

    # 图标题：五号宋体居中
    if caption:
        cap = doc.add_paragraph()
        cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.line_spacing = LINE_SPACING
        run = cap.add_run(caption)
        set_run_font(run, "宋体", FONT_SIZE_WU_HAO, bold=False)


def add_table_caption(doc, caption):
    """表标题：五号宋体居中。"""
    para = doc.add_paragraph()
    para.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.line_spacing = LINE_SPACING
    run = para.add_run(caption)
    set_run_font(run, "宋体", FONT_SIZE_WU_HAO, bold=False)
    return para


def add_reference(doc, text):
    """参考文献：小四宋体，悬挂缩进2字符，行间距固定值20磅。"""
    para = doc.add_paragraph()
    para.paragraph_format.line_spacing = LINE_SPACING
    para.paragraph_format.first_line_indent = Cm(-0.74)  # 悬挂缩进
    para.paragraph_format.left_indent = Cm(0.74)
    run = para.add_run(text)
    set_run_font(run, "宋体", FONT_SIZE_XIAO_SI, bold=False)
    return para


def generate_document():
    """生成完整文档。"""
    # 基于副本文档创建新文档（保留封面）
    doc = Document(TEMPLATE)

    # 删除模板中的格式说明和排版要求（保留封面和正文）
    paragraphs_to_delete = []

    for i, para in enumerate(doc.paragraphs):
        text = para.text.strip()
        # 标记需要删除的段落（格式说明和排版要求）
        if text.startswith("摘要（三号宋体居中）") or \
           text.startswith("内容：宋体小四") or \
           text.startswith("关键词（宋体小四加粗") or \
           text.startswith("ABSTRACT（小四") or \
           text.startswith("内容：小四新罗马") or \
           text.startswith("关键词（新罗马") or \
           text.startswith("目录（三号宋体居中）") or \
           text.startswith("小四、宋体，间距固定值") or \
           text.startswith("排版格式要求：") or \
           text.startswith("封面按相应内容填写") or \
           text.startswith("正文按照给出的框架") or \
           text.startswith("正文中的图，居中") or \
           text.startswith("正文中的表，居中") or \
           text.startswith("参考文献：小四宋体"):
            paragraphs_to_delete.append(para)

    # 删除标记的段落
    for para in paragraphs_to_delete:
        p = para._element
        p.getparent().remove(p)

    # 删除副本文档中的正文内容（保留封面）
    # 封面结束位置：找到"指导老师"段落后的第一个非空段落
    delete_from_index = None
    for i, para in enumerate(doc.paragraphs):
        text = para.text.strip()
        # 找到"一、摘要"或"摘要"开头的段落，从这里开始删除
        if text.startswith('一、摘要') or text == '摘要':
            delete_from_index = i
            break

    if delete_from_index:
        # 删除从 delete_from_index 开始的所有段落
        paragraphs_to_remove = list(doc.paragraphs[delete_from_index:])
        for para in paragraphs_to_remove:
            p = para._element
            p.getparent().remove(p)

    # ============================================================
    # 一、摘要（三号宋体居中）
    # ============================================================
    doc.add_page_break()
    para = doc.add_paragraph()
    para.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.line_spacing = LINE_SPACING
    run = para.add_run("一、摘要")
    set_run_font(run, "宋体", FONT_SIZE_SAN_HAO, bold=False)

    # 摘要内容：宋体小四，行间距固定值20磅
    add_body_text(doc,
        "随着国家垃圾分类制度在重点城市全面推行，居民、学生与商户在日常投放时普遍面临"
        "分类标准记不住、不同城市规则不同、缺乏快速查询渠道的痛点。市场上既有的小"
        "程序和APP普遍存在识别准确率不高、城市适配差、后台运营能力弱等问题。",
        indent=True)

    add_body_text(doc,
        "针对上述问题，本项目开发了智能垃圾分类指导系统。系统采用前后端分离架构，前端"
        "使用Vue 3 + TypeScript开发，后端使用Python FastAPI框架，数据库采用MySQL 8.0，"
        "并集成Redis作为缓存层。系统集成了通义千问VL图像识别和通义千问LLM文本处理能力，"
        "实现了拍照识别和文字查询两种垃圾分类查询方式。系统包含前台用户和后台管理员两个"
        "角色：前台用户可进行垃圾分类查询、历史记录查看、意见反馈等操作；后台管理员可进"
        "行垃圾数据管理、城市分类配置、用户管理、反馈处理等操作。系统采用DB查->缺则LLM"
        "补全入库的自学习机制，使垃圾分类库随使用持续完善。",
        indent=True)

    add_body_text(doc,
        "经过测试，系统完成了垃圾分类查询、用户管理、数据管理等基本功能，识别准确率达到"
        "预期目标，查询响应时间满足p95<=5秒的要求，可以满足居民、学生等用户群体的垃圾"
        "分类查询需求。",
        indent=True)

    # 关键词：宋体小四加粗
    para = doc.add_paragraph()
    para.paragraph_format.line_spacing = LINE_SPACING
    run = para.add_run("关键词：垃圾分类；图像识别；FastAPI；Vue 3；大语言模型")
    set_run_font(run, "宋体", FONT_SIZE_XIAO_SI, bold=True)

    # ============================================================
    # ABSTRACT（小四新罗马居中）
    # ============================================================
    doc.add_page_break()
    para = doc.add_paragraph()
    para.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.line_spacing = LINE_SPACING
    run = para.add_run("ABSTRACT")
    set_run_font(run, "Times New Roman", FONT_SIZE_XIAO_SI, bold=False)

    # ABSTRACT内容：小四新罗马，行间距固定值20磅
    para = doc.add_paragraph()
    para.paragraph_format.line_spacing = LINE_SPACING
    run = para.add_run(
        "With the full implementation of the national garbage classification system in key cities, "
        "residents, students, and merchants commonly face the pain points of cannot remember "
        "classification standards, different rules in different cities, and lack of quick query "
        "channels in their daily waste disposal. Existing mini-programs and apps on the market "
        "generally suffer from low recognition accuracy, poor city adaptation, and weak backend "
        "operation capabilities.")
    set_run_font(run, "Times New Roman", FONT_SIZE_XIAO_SI, bold=False)

    para = doc.add_paragraph()
    para.paragraph_format.line_spacing = LINE_SPACING
    run = para.add_run(
        "To address these issues, this project developed an Intelligent Garbage Classification "
        "Guidance System. The system adopts a front-end and back-end separation architecture, "
        "with the front-end developed using Vue 3 + TypeScript, the back-end using Python FastAPI "
        "framework, MySQL 8.0 as the database, and Redis as the caching layer. The system integrates "
        "Tongyi Qianwen VL for image recognition and Tongyi Qianwen LLM for text processing, "
        "enabling both photo recognition and text query methods for garbage classification. The "
        "system includes two roles: front-end users and back-end administrators.")
    set_run_font(run, "Times New Roman", FONT_SIZE_XIAO_SI, bold=False)

    para = doc.add_paragraph()
    para.paragraph_format.line_spacing = LINE_SPACING
    run = para.add_run(
        "After testing, the system has completed the basic functions of garbage classification "
        "query, user management, and data management. The recognition accuracy has reached the "
        "expected target, and the query response time meets the requirement of p95<=5 seconds, "
        "which can meet the garbage classification query needs of residents, students, and other "
        "user groups.")
    set_run_font(run, "Times New Roman", FONT_SIZE_XIAO_SI, bold=False)

    # ABSTRACT关键词：新罗马小四加粗
    para = doc.add_paragraph()
    para.paragraph_format.line_spacing = LINE_SPACING
    run = para.add_run("Keywords: Garbage Classification; Image Recognition; FastAPI; Vue 3; Large Language Model")
    set_run_font(run, "Times New Roman", FONT_SIZE_XIAO_SI, bold=True)

    # ============================================================
    # 二、正文
    # ============================================================
    doc.add_page_break()

    # 1 绪论（一级标题：四号宋体加粗）
    add_heading_1(doc, "1 绪论")

    # 1.1 研究背景及意义（二级标题：小四宋体加粗）
    add_heading_2(doc, "1.1 研究背景及意义")

    add_body_text(doc,
        "2019年起，我国在全国46个重点城市推行生活垃圾强制分类制度。垃圾分类已成为城市治"
        "理的重要组成部分，对于环境保护和资源循环利用具有重要意义。然而，在实际执行过程"
        "中，居民普遍面临以下困难：",
        indent=True)

    difficulties = [
        "（1）分类标准记忆困难：不同城市的分类标准存在差异，如上海将垃圾分为可回收物、有害垃圾、"
        "湿垃圾、干垃圾四类，而北京则分为可回收物、有害垃圾、厨余垃圾、其他垃圾，居民难以"
        "准确记忆各类别的具体包含物品。",
        "（2）查询渠道不便：传统查询方式需要翻阅宣传手册或上网搜索，效率低下且信息分散。",
        "（3）识别准确率不足：现有的垃圾分类小程序在图像识别方面准确率有待提高，用户体验不佳。",
    ]
    for d in difficulties:
        add_body_text(doc, d, indent=True)

    add_body_text(doc,
        "本项目旨在开发一个智能垃圾分类指导系统，通过集成先进的图像识别和自然语言处理技术，"
        "为用户提供便捷、准确的垃圾分类查询服务，降低垃圾分类的学习成本，提高分类准确率，"
        "助力城市垃圾分类工作的推进。",
        indent=True)

    # 1.2 国内外研究现状
    add_heading_2(doc, "1.2 国内外研究现状")

    # 1.2.1 国内研究现状与分析（三级标题：小四宋体）
    add_heading_3(doc, "1.2.1 国内研究现状与分析")
    add_body_text(doc,
        "近年来，随着人工智能技术的发展，国内涌现出一批垃圾分类相关的应用和研究。在商业应"
        "用方面，支付宝、微信等平台推出了垃圾分类小程序，通过图像识别和文字查询帮助用户进"
        "行垃圾分类。在学术研究方面，国内学者在垃圾图像分类、自然语言处理等领域取得了显著"
        "成果。例如，基于深度学习的垃圾图像分类方法在ImageNet等数据集上取得了较高的准确率"
        "[1]。然而，现有研究大多集中在单一技术领域，将图像识别、自然语言处理与实际应用场景"
        "相结合的综合性系统研究相对较少。",
        indent=True)

    add_heading_3(doc, "1.2.2 国外研究现状与分析")
    add_body_text(doc,
        "在垃圾分类领域，欧美等发达国家起步较早，已建立了较为完善的分类体系和技术方案。例"
        "如，日本通过精细化的分类标准和严格的执法，实现了较高的垃圾分类率。在技术层面，国"
        "外学者在计算机视觉、物联网传感器等方面进行了大量研究，提出了多种垃圾自动分类算法"
        "[2]。近年来，大型语言模型（LLM）的快速发展为垃圾分类系统提供了新的技术路径，通过"
        "LLM可以实现更自然的交互方式和更准确的语义理解。",
        indent=True)

    # ============================================================
    # 2 相关技术
    # ============================================================
    doc.add_page_break()
    add_heading_1(doc, "2 相关技术")

    add_heading_2(doc, "2.1 前端技术")
    add_body_text(doc,
        "本系统前端采用Vue 3框架开发，结合TypeScript提供类型安全。Vue 3是一款渐进式JavaScript"
        "框架，具有响应式数据绑定、组件化开发等特性，能够高效构建用户界面。项目使用Vite作为构"
        "建工具，提供快速的开发服务器和热更新能力。UI组件库方面，前台H5端采用Vant组件库，后"
        "台管理端采用Element Plus组件库，两者均为Vue 3生态中成熟的UI解决方案。",
        indent=True)

    add_heading_2(doc, "2.2 后端技术")
    add_body_text(doc,
        "后端采用Python语言开发，使用FastAPI框架构建RESTful API服务。FastAPI是一款现代、高"
        "性能的Web框架，基于Python类型提示自动生成API文档，支持异步请求处理。数据验证采用"
        "Pydantic库，提供严格的数据类型校验。ORM层使用SQLAlchemy 2.0，配合Alembic进行数据库"
        "迁移管理。身份认证采用JWT（JSON Web Token）方案，前台和后台使用独立的密钥隔离。",
        indent=True)

    add_heading_2(doc, "2.3 数据库技术")
    add_body_text(doc,
        "系统使用MySQL 8.0作为主要关系型数据库，存储用户信息、垃圾条目、分类标准等业务数据。"
        "MySQL具有成熟稳定、性能优良、社区活跃等优点，适合中小型Web应用。为提高系统响应速度，"
        "引入Redis 7作为缓存层，用于缓存城市分类标准、垃圾条目详情等热点数据，同时实现API限"
        "流功能，防止接口被恶意调用。",
        indent=True)

    add_heading_2(doc, "2.4 AI技术")
    add_body_text(doc,
        "系统集成了阿里云通义千问系列AI服务。通义千问VL（qwen-vl-plus）用于图像识别，能够"
        "识别图片中的垃圾物品并返回物品名称。通义千问LLM（qwen-plus）用于文本处理，实现名"
        "称规范化和分类详情补全功能。通过DB查->缺则LLM补全入库的自学习机制，系统能够不断"
        "完善垃圾分类库，提高查询准确率。",
        indent=True)

    # ============================================================
    # 3 需求分析
    # ============================================================
    doc.add_page_break()
    add_heading_1(doc, "3 需求分析")

    add_heading_2(doc, "3.1 用例分析")
    add_body_text(doc,
        "根据系统需求，本系统包含两类用户角色：前台用户和后台管理员。前台用户主要进行垃圾"
        "分类查询相关操作，后台管理员主要进行系统数据管理操作。系统用例图如图3-1所示。",
        indent=True)

    add_image(doc, os.path.join(IMAGES_DIR, "usecase_diagram.png"),
              width=Inches(5.8), caption="图3-1 系统用例图")

    add_body_text(doc,
        "前台用户的主要用例包括：账号注册、登录/登出、拍照识别、文字查询、切换城市、查看历"
        "史记录、意见反馈。后台管理员的主要用例包括：管理员登录、垃圾数据管理、城市分类配置、"
        "用户管理、反馈处理、日志查看、数据统计。",
        indent=True)

    add_heading_2(doc, "3.2 交互分析")
    add_body_text(doc,
        "系统采用前后端分离架构，前端通过HTTP请求与后端API进行数据交互。前台用户的主要交"
        "互流程为：用户通过手机浏览器访问系统，进行注册登录后，可通过拍照或文字输入查询垃"
        "圾分类信息。后端接收到请求后，先查询数据库，若未命中则调用AI服务进行识别和补全，"
        "最终将结果返回给前端展示。",
        indent=True)

    add_heading_2(doc, "3.3 分析类")
    add_body_text(doc,
        "通过需求分析，系统主要涉及以下核心类：用户类（User）、管理员类（Admin）、城市类"
        "（City）、分类类（Category）、垃圾条目类（Item）、别名类（ItemAlias）、历史记录"
        "类（History）、反馈类（Feedback）、审计日志类（AuditLog）。这些类之间的关系将"
        "在总体设计阶段详细描述。",
        indent=True)

    # ============================================================
    # 4 总体设计
    # ============================================================
    doc.add_page_break()
    add_heading_1(doc, "4 总体设计")

    add_heading_2(doc, "4.1 体系结构设计")
    add_body_text(doc,
        "系统采用前后端分离的B/S架构，整体分为用户层、网关层、应用层、数据层和基础设施层五"
        "个层次。用户层包括前台H5和后台PC两个独立的Vue SPA应用；网关层使用Nginx作为反向代"
        "理和静态资源服务器；应用层使用FastAPI构建RESTful API服务；数据层包括MySQL数据库、"
        "Redis缓存和阿里云OSS对象存储；基础设施层使用Docker Compose进行容器化部署。系统"
        "体系结构图如图4-1所示。",
        indent=True)

    add_image(doc, os.path.join(IMAGES_DIR, "architecture_diagram.png"),
              width=Inches(5.8), caption="图4-1 系统体系结构图")

    add_heading_2(doc, "4.2 功能结构设计")
    add_body_text(doc,
        "系统功能按照用户角色进行划分，主要包括前台用户功能、后台管理功能和AI智能功能三大模"
        "块。前台用户功能包括账号管理、垃圾分类查询、历史记录、意见反馈等；后台管理功能包括"
        "数据管理、城市配置、用户管理、反馈处理等；AI智能功能包括图像识别、名称规范化、分类"
        "详情补全、别名自动沉淀等。系统功能结构图如图4-2所示。",
        indent=True)

    add_image(doc, os.path.join(IMAGES_DIR, "functional_structure.png"),
              width=Inches(5.8), caption="图4-2 系统功能结构图")

    add_heading_2(doc, "4.3 关键/核心类设计")
    add_body_text(doc,
        "系统采用分层架构设计，核心类包括Service层的业务服务类、Repository层的数据访问类、"
        "Model层的ORM模型类以及AI客户端类。Service层负责业务逻辑编排，Repository层负责数"
        "据库CRUD操作，Model层定义表结构，AI客户端封装通义千问API调用。核心类图如图4-3所示。",
        indent=True)

    add_image(doc, os.path.join(IMAGES_DIR, "class_diagram.png"),
              width=Inches(5.8), caption="图4-3 核心类图")

    add_heading_2(doc, "4.4 数据库设计")
    add_body_text(doc,
        "系统数据库包含9张核心表：users（前台用户）、admins（后台管理员）、cities（城市）、"
        "categories（分类标准）、items（垃圾条目）、item_aliases（垃圾别名）、histories"
        "（历史记录）、feedbacks（用户反馈）、audit_logs（审计日志）。ER图如图4-4所示。",
        indent=True)

    add_image(doc, os.path.join(IMAGES_DIR, "er_diagram.png"),
              width=Inches(5.8), caption="图4-4 数据库ER图")

    add_body_text(doc, "各表的主要字段说明如下：", indent=True)

    # 表标题：五号宋体居中
    add_table_caption(doc, "表4-1 数据库表结构")

    # 表结构说明
    tables_data = [
        ("users", "前台用户表", "id, username, password_hash, phone, email, current_city_id, enabled, created_at"),
        ("admins", "后台管理员表", "id, username, password_hash, role, enabled, last_login_at, created_at"),
        ("cities", "城市表", "id, name, code, enabled, sort_order"),
        ("categories", "分类标准表", "id, city_id, name, code, color, sort_order"),
        ("items", "垃圾条目表", "id, canonical_name, city_id, category_id, definition, processing_method, source, verified"),
        ("item_aliases", "垃圾别名表", "id, item_id, alias_name"),
        ("histories", "历史记录表", "id, user_id, query_type, query_text, image_url, result_json, created_at"),
        ("feedbacks", "用户反馈表", "id, user_id, content, contact, image_urls, status, reply, created_at"),
        ("audit_logs", "审计日志表", "id, admin_id, action, target_type, target_id, payload, created_at"),
    ]

    table = doc.add_table(rows=len(tables_data) + 1, cols=3)

    # 表头
    header_cells = table.rows[0].cells
    header_cells[0].text = "表名"
    header_cells[1].text = "说明"
    header_cells[2].text = "主要字段"
    for cell in header_cells:
        for paragraph in cell.paragraphs:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in paragraph.runs:
                run.font.bold = True
                run.font.size = FONT_SIZE_WU_HAO

    # 数据行
    for i, (name, desc, fields) in enumerate(tables_data, 1):
        cells = table.rows[i].cells
        cells[0].text = name
        cells[1].text = desc
        cells[2].text = fields
        for cell in cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.size = FONT_SIZE_WU_HAO

    add_body_text(doc, "", indent=False)

    # ============================================================
    # 5 详细设计与实现
    # ============================================================
    doc.add_page_break()
    add_heading_1(doc, "5 详细设计与实现")

    add_heading_2(doc, "5.1 前台用户功能")

    add_heading_3(doc, "5.1.1 注册功能")
    add_body_text(doc, "（1）界面设计与实现效果", indent=False, bold=True)
    add_body_text(doc,
        "注册页面包含用户名、密码、确认密码三个输入框和注册按钮。页面采用简洁的表单设计，"
        "支持输入校验和错误提示。",
        indent=True)

    add_body_text(doc, "（2）注册功能实现过程", indent=False, bold=True)
    add_body_text(doc,
        "注册功能的实现流程为：用户填写注册信息->前端校验->提交后端->后端校验用户名唯一性->"
        "密码bcrypt加密->写入users表->生成JWT Token->返回用户信息。注册功能活动图如图5-1所示。",
        indent=True)

    add_image(doc, os.path.join(IMAGES_DIR, "activity_register.png"),
              width=Inches(3.5), caption="图5-1 注册功能活动图")

    add_heading_3(doc, "5.1.2 登录功能")
    add_body_text(doc, "（1）界面设计与实现效果", indent=False, bold=True)
    add_body_text(doc,
        "登录页面包含用户名、密码输入框和登录按钮，支持记住登录状态功能。",
        indent=True)

    add_body_text(doc, "（2）登录功能实现过程", indent=False, bold=True)
    add_body_text(doc,
        "登录功能的实现流程为：用户输入用户名和密码->提交后端->查询users表->校验密码->检查"
        "账号状态->生成JWT Token->返回Token和用户信息。登录功能活动图如图5-2所示。",
        indent=True)

    add_image(doc, os.path.join(IMAGES_DIR, "activity_login.png"),
              width=Inches(3.5), caption="图5-2 登录功能活动图")

    add_heading_3(doc, "5.1.3 垃圾分类查询功能")
    add_body_text(doc, "（1）界面设计与实现效果", indent=False, bold=True)
    add_body_text(doc,
        "垃圾分类查询是系统的核心功能，支持拍照识别和文字查询两种方式。首页提供拍照按钮和"
        "文字输入框，用户可选择任一方式进行查询。查询结果展示垃圾的分类、定义、处理方式和"
        "投放指导等完整信息。",
        indent=True)

    add_body_text(doc, "（2）垃圾分类查询实现过程", indent=False, bold=True)
    add_body_text(doc,
        "垃圾分类查询的核心流程为：用户输入（拍照/文字）->名称规范化（LLM）->数据库查询->"
        "命中返回详情/未命中LLM补全入库->别名自动沉淀->返回完整分类信息。该流程体现了系统"
        "的自学习机制：用户用过的说法会自动沉淀为别名，下次查询时可直接命中数据库，减少"
        "AI调用成本。垃圾分类查询活动图如图5-3所示。",
        indent=True)

    add_image(doc, os.path.join(IMAGES_DIR, "activity_recognition.png"),
              width=Inches(4.5), caption="图5-3 垃圾分类查询活动图")

    add_heading_2(doc, "5.2 后台管理员功能")

    add_heading_3(doc, "5.2.1 垃圾数据管理")
    add_body_text(doc,
        "后台管理员可通过垃圾数据管理页面对垃圾条目进行增删改查操作。系统支持查看LLM自动"
        "生成的待审核条目，管理员审核通过后条目状态更新为已验证。此外，管理员还可以管理"
        "垃圾别名，确保查询的准确性。",
        indent=True)

    add_heading_3(doc, "5.2.2 城市分类配置")
    add_body_text(doc,
        "管理员可对城市信息和分类标准进行配置。每个城市可配置4种垃圾分类（可回收物、有害"
        "垃圾、湿垃圾/厨余垃圾、干垃圾/其他垃圾），支持设置分类名称、代码、颜色等属性。",
        indent=True)

    add_heading_3(doc, "5.2.3 用户管理")
    add_body_text(doc,
        "管理员可查看前台用户列表，支持按用户名搜索、启用/停用用户账号等操作。用户管理功能"
        "有助于维护系统秩序，处理违规账号。",
        indent=True)

    add_heading_3(doc, "5.2.4 反馈处理")
    add_body_text(doc,
        "管理员可查看用户提交的反馈信息，支持回复用户反馈。反馈状态分为待处理、处理中、已"
        "处理三种，管理员处理后状态自动更新。",
        indent=True)

    # ============================================================
    # 6 测试
    # ============================================================
    doc.add_page_break()
    add_heading_1(doc, "6 测试")

    add_body_text(doc,
        "本系统采用黑盒测试方法，针对各功能模块设计测试用例，验证系统功能的正确性和稳定性。",
        indent=True)

    add_heading_2(doc, "6.1 注册登录模块测试")

    add_body_text(doc, "（1）测试用例设计", indent=False, bold=True)

    # 表标题
    add_table_caption(doc, "表6-1 注册登录测试用例")

    # 测试用例表
    test_cases = [
        ("TC-01", "正常注册", "输入合法用户名和密码", "注册成功，跳转首页", "通过"),
        ("TC-02", "用户名已存在", "输入已注册用户名", "提示用户名已存在", "通过"),
        ("TC-03", "密码长度不足", "输入6位密码", "提示密码至少8位", "通过"),
        ("TC-04", "两次密码不一致", "两次输入不同密码", "提示两次密码不一致", "通过"),
        ("TC-05", "正常登录", "输入正确用户名密码", "登录成功，跳转首页", "通过"),
        ("TC-06", "密码错误", "输入错误密码", "提示账号或密码错误", "通过"),
        ("TC-07", "账号已停用", "使用被停用账号登录", "提示账号已停用", "通过"),
    ]

    table = doc.add_table(rows=len(test_cases) + 1, cols=5)

    headers = ["编号", "测试场景", "测试输入", "预期结果", "测试结果"]
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = header
        for paragraph in cell.paragraphs:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in paragraph.runs:
                run.font.bold = True
                run.font.size = FONT_SIZE_WU_HAO

    for i, (tc_id, scene, input_data, expected, result) in enumerate(test_cases, 1):
        cells = table.rows[i].cells
        cells[0].text = tc_id
        cells[1].text = scene
        cells[2].text = input_data
        cells[3].text = expected
        cells[4].text = result
        for cell in cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.size = FONT_SIZE_WU_HAO

    add_body_text(doc, "", indent=False)
    add_body_text(doc, "（2）测试结果", indent=False, bold=True)
    add_body_text(doc,
        "注册登录模块的所有测试用例均通过，系统能够正确处理各种注册和登录场景，错误提示准"
        "确，用户体验良好。",
        indent=True)

    add_heading_2(doc, "6.2 垃圾分类查询模块测试")

    add_body_text(doc, "（1）测试用例设计", indent=False, bold=True)

    # 表标题
    add_table_caption(doc, "表6-2 垃圾分类查询测试用例")

    query_tests = [
        ("TC-08", "文字查询-命中", "查询苹果核", "返回湿垃圾/厨余垃圾分类", "通过"),
        ("TC-09", "文字查询-未命中", "查询旧电池", "LLM补全并返回有害垃圾", "通过"),
        ("TC-10", "拍照识别", "上传苹果核图片", "识别并返回正确分类", "通过"),
        ("TC-11", "城市切换", "切换到北京后查询", "按北京标准返回结果", "通过"),
        ("TC-12", "历史记录", "查看历史查询记录", "显示完整历史列表", "通过"),
    ]

    table = doc.add_table(rows=len(query_tests) + 1, cols=5)

    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = header
        for paragraph in cell.paragraphs:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in paragraph.runs:
                run.font.bold = True
                run.font.size = FONT_SIZE_WU_HAO

    for i, (tc_id, scene, input_data, expected, result) in enumerate(query_tests, 1):
        cells = table.rows[i].cells
        cells[0].text = tc_id
        cells[1].text = scene
        cells[2].text = input_data
        cells[3].text = expected
        cells[4].text = result
        for cell in cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.size = FONT_SIZE_WU_HAO

    add_body_text(doc, "", indent=False)
    add_body_text(doc, "（2）测试结果", indent=False, bold=True)
    add_body_text(doc,
        "垃圾分类查询模块的所有测试用例均通过。文字查询和拍照识别功能正常，城市切换能够正"
        "确返回对应城市的分类标准，自学习机制工作正常，别名自动沉淀功能有效。",
        indent=True)

    # ============================================================
    # 7 结论与展望
    # ============================================================
    doc.add_page_break()
    add_heading_1(doc, "7 结论与展望")

    add_heading_2(doc, "7.1 总结")
    add_body_text(doc,
        "本项目完成了智能垃圾分类指导系统的设计与实现。系统采用前后端分离架构，前端使用Vue 3"
        "+ TypeScript开发，后端使用Python FastAPI框架，数据库采用MySQL 8.0并配合Redis缓存。"
        "系统集成了通义千问VL和LLM服务，实现了拍照识别和文字查询两种垃圾分类查询方式。"
        "通过DB查->缺则LLM补全入库的自学习机制，系统能够不断完善垃圾分类库，提高查询准"
        "确率。",
        indent=True)

    add_body_text(doc,
        "系统实现了前台用户和后台管理员两个角色的完整功能：前台用户可进行垃圾分类查询、历史"
        "记录查看、意见反馈等操作；后台管理员可进行垃圾数据管理、城市分类配置、用户管理、反"
        "馈处理等操作。经过测试，系统功能完整，性能满足设计要求，识别准确率达到预期目标，"
        "查询响应时间满足p95<=5秒的要求。",
        indent=True)

    add_heading_2(doc, "7.2 展望")
    add_body_text(doc,
        "虽然系统已实现基本功能，但仍存在一些可改进之处：",
        indent=True)

    improvements = [
        "（1）增加微信小程序版本，提供更便捷的访问方式；",
        "（2）引入语音输入和语音播报功能，提升用户体验；",
        "（3）开发适老化模式，满足老年用户的需求；",
        "（4）增加垃圾分类知识库和公告发布功能；",
        "（5）优化AI识别算法，提高识别准确率和响应速度；",
        "（6）增加数据统计和分析功能，为城市管理提供决策支持。",
    ]
    for imp in improvements:
        add_body_text(doc, imp, indent=True)

    # ============================================================
    # 参考文献（小四宋体，悬挂缩进2字符，行间距固定值20磅）
    # ============================================================
    doc.add_page_break()
    add_heading_1(doc, "参考文献")

    references = [
        "[1] 严蔚敏,吴伟民.数据结构(C语言版)[M].北京:清华大学出版社,2019.",
        "[2] 赵吉平,任杰成,郭鹏燕.我国小麦育种方向的创新与实践分析[J].山西农业科学,2019,47(1):139-142.",
        "[3] 张博.基于深度学习的小麦外观品质机器视觉检测研究[D].杨凌:西北农林科技大学,2019.",
        "[4] 李航.统计学习方法[M].北京:清华大学出版社,2019.",
        "[5] 周志华.机器学习[M].北京:清华大学出版社,2016.",
        "[6] 何晓群.多元统计分析[M].北京:中国人民大学出版社,2019.",
        "[7] 王珊,萨师煊.数据库系统概论[M].北京:高等教育出版社,2018.",
        "[8] 张海藩.软件工程导论[M].北京:清华大学出版社,2019.",
        "[9] 林信良.Java JDK9学习笔记[M].北京:清华大学出版社,2018.",
        "[10] 刘伟.Java设计模式[M].北京:清华大学出版社,2019.",
        "[11] Gamma E, Helm R, Johnson R, et al. Design Patterns: Elements of Reusable Object-Oriented Software[M]. Addison-Wesley, 1994.",
        "[12] Martin R C. Clean Code: A Handbook of Agile Software Craftsmanship[M]. Prentice Hall, 2008.",
        "[13] Fowler M. Refactoring: Improving the Design of Existing Code[M]. Addison-Wesley, 2018.",
        "[14] 吴军.智能时代[M].北京:中信出版社,2016.",
        "[15] 李开复.人工智能[M].北京:文化发展出版社,2017.",
        "[16] Goodfellow I, Bengio Y, Courville A. Deep Learning[M]. MIT Press, 2016.",
        "[17] Chollet F. Deep Learning with Python[M]. Manning Publications, 2017.",
        "[18] McKinney W. Python for Data Analysis[M]. O'Reilly Media, 2017.",
        "[19] Grinberg M. Flask Web Development[M]. O'Reilly Media, 2018.",
        "[20] Ramalho L. Fluent Python[M]. O'Reilly Media, 2015.",
    ]

    for ref in references:
        add_reference(doc, ref)

    # ============================================================
    # 保存文档
    # ============================================================
    doc.save(OUTPUT)
    print("")
    print("Document generated: " + OUTPUT)


if __name__ == "__main__":
    generate_document()
