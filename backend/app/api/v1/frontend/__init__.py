"""前台用户 API 包。"""
from fastapi import APIRouter

from .auth import router as auth_router
from .city import router as city_router
from .recognize import router as recognize_router
from .history import router as history_router
from .feedback import router as feedback_router

router = APIRouter(prefix="/api/v1/frontend")

router.include_router(auth_router)
router.include_router(city_router)
router.include_router(recognize_router)
router.include_router(history_router)
router.include_router(feedback_router)
