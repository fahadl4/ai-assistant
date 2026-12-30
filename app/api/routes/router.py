
from fastapi import APIRouter

from app.api.routes import (
    auth,
    conversations,
    documents,
    permissions,
    rag,
    users,
)

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(permissions.router)
api_router.include_router(documents.router)
api_router.include_router(rag.router)
api_router.include_router(conversations.router)
