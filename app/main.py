"""FastAPI application factory and router registration."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import models.category  # noqa: F401 - register ORM metadata
import models.expense  # noqa: F401
import models.user  # noqa: F401
from core.config import get_settings
from core.exceptions import register_exception_handlers
from routers.auth import auth_router
from routers.category import category_router
from routers.chat import chat_router
from routers.expense import expense_router
from routers.user import user_router


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(title=settings.app_title)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_exception_handlers(application)

    for router in (
        auth_router,
        user_router,
        category_router,
        expense_router,
        chat_router,
    ):
        application.include_router(router)

    @application.get("/", tags=["Health"])
    def root() -> dict[str, str]:
        return {"status": "ok", "service": settings.app_title}

    return application


app = create_app()
