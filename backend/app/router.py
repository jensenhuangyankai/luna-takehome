from fastapi import APIRouter, FastAPI

from .routes import (
    agent,
    analytics,
    bookmarks,
    feed,
    friends,
    health,
    interests,
    invitations,
    messages,
    places,
    posts,
    recommendations,
)


def register_routes(app: FastAPI) -> None:
    api_router = APIRouter(prefix="/api")

    api_router.include_router(health.router, tags=["health"])
    api_router.include_router(feed.router, tags=["feed"])
    api_router.include_router(places.router, tags=["places"])
    api_router.include_router(interests.router, tags=["interests"])
    api_router.include_router(bookmarks.router, tags=["bookmarks"])
    api_router.include_router(analytics.router, tags=["analytics"])
    api_router.include_router(recommendations.router, tags=["recommendations"])
    api_router.include_router(invitations.router, tags=["invitations"])
    api_router.include_router(messages.router, tags=["messages"])
    api_router.include_router(friends.router, tags=["friends"])
    api_router.include_router(posts.router, tags=["posts"])
    api_router.include_router(agent.router, tags=["agent"])

    app.include_router(api_router)
