"""前台识别 API（M7 联调前使用 mock 数据）。"""
from fastapi import APIRouter, Depends, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db, CurrentUser
from app.repositories import history_repo

router = APIRouter(prefix="/recognize", tags=["前台识别"])


# Mock 分类数据
MOCK_CATEGORIES = {
    "recyclable": {
        "category_name": "可回收物",
        "category_color": "#2D6A4F",
        "definition": "可再生循环利用的废弃物",
        "processing_method": "清洁干燥后投入可回收物桶",
        "disposal_notes": "请保持清洁，避免污染",
    },
    "hazardous": {
        "category_name": "有害垃圾",
        "category_color": "#E63946",
        "definition": "对人体健康或自然环境造成危害的废弃物",
        "processing_method": "密封后投入有害垃圾桶",
        "disposal_notes": "请勿混入其他垃圾",
    },
    "wet": {
        "category_name": "厨余垃圾",
        "category_color": "#8B5E3C",
        "definition": "易腐烂的有机废弃物",
        "processing_method": "沥干水分后投入厨余垃圾桶",
        "disposal_notes": "请勿混入塑料袋",
    },
    "dry": {
        "category_name": "其他垃圾",
        "category_color": "#6C757D",
        "definition": "除以上三类外的其他废弃物",
        "processing_method": "投入其他垃圾桶",
        "disposal_notes": "请尽量减少产生",
    },
}

# Mock 识别结果
MOCK_ITEMS = [
    {"name": "塑料瓶", "category_code": "recyclable", "confidence": 0.95},
    {"name": "苹果核", "category_code": "wet", "confidence": 0.92},
    {"name": "电池", "category_code": "hazardous", "confidence": 0.88},
    {"name": "纸巾", "category_code": "dry", "confidence": 0.85},
]


def _build_mock_response(items: list[dict], query_text: str = None, image_url: str = None) -> dict:
    """构建 mock 响应。"""
    result_items = []
    for item in items:
        cat = MOCK_CATEGORIES[item["category_code"]]
        result_items.append({
            "name": item["name"],
            "category_code": item["category_code"],
            "category_name": cat["category_name"],
            "category_color": cat["category_color"],
            "definition": cat["definition"],
            "processing_method": cat["processing_method"],
            "disposal_notes": cat["disposal_notes"],
            "confidence": item["confidence"],
            "source": "db_hit",
        })

    return {
        "code": 2000,
        "message": "ok",
        "data": {
            "items": result_items,
            "query_text": query_text,
            "image_url": image_url,
        },
    }


@router.post("/image", response_model=dict)
async def recognize_image(
    file: UploadFile = File(...),
    city_id: int = Form(...),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """拍照识别（mock）。M7 联调时替换为真实实现。"""
    # Mock 返回前 2 个物品
    mock_items = MOCK_ITEMS[:2]
    response = _build_mock_response(mock_items, image_url=f"mock://uploads/{file.filename}")

    # 写入历史记录
    history_repo.create(
        db,
        user_id=current_user.id,
        query_type="photo",
        image_url=response["data"]["image_url"],
        result_json=response["data"],
    )

    return response


@router.post("/text", response_model=dict)
def recognize_text(
    query_text: str = Form(...),
    city_id: int = Form(...),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """文字查询（mock）。M7 联调时替换为真实实现。"""
    # 根据输入匹配 mock 数据
    matched = None
    for item in MOCK_ITEMS:
        if item["name"] in query_text or query_text in item["name"]:
            matched = item
            break

    if not matched:
        # 默认返回第一个
        matched = MOCK_ITEMS[0]

    response = _build_mock_response([matched], query_text=query_text)

    # 写入历史记录
    history_repo.create(
        db,
        user_id=current_user.id,
        query_type="text",
        query_text=query_text,
        result_json=response["data"],
    )

    return response
