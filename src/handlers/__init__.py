from aiogram import Router

# Import all routers here
from .onboarding import router as onboarding_router
from .chat import router as chat_router
from .moderation import router as moderation_router
from .reveal import router as reveal_router
from .ghosting import router as ghosting_router

# Combine them into a master handler router if needed, or just export them
# Here we'll export a list of routers to easily register them in main.py
routers = [
    onboarding_router,
    chat_router,
    moderation_router,
    reveal_router,
    ghosting_router,
]
