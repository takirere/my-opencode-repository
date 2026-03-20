from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.care_plan import router as care_plan_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.graph import router as graph_router
from app.api.v1.health import router as health_router
from app.api.v1.mailbox import router as mailbox_router
from app.api.v1.media import router as media_router
from app.api.v1.projector import router as projector_router
from app.api.v1.system import router as system_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(media_router)
api_router.include_router(dashboard_router)
api_router.include_router(care_plan_router)
api_router.include_router(graph_router)
api_router.include_router(projector_router)
api_router.include_router(mailbox_router)
api_router.include_router(system_router)
