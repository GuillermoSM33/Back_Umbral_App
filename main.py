from fastapi import FastAPI
from Api.v1.routers import auth_router, user_router, event_router, stats_router, guide_router, notification_router, user_admin_router, comment_router

app = FastAPI(title="Game Backend API", version="1.0")

app.include_router(auth_router.router, prefix="/api/v1/auth", tags=["Auth"])
app.include_router(user_router.router, prefix="/api/v1/users", tags=["Users"])
app.include_router(user_admin_router.router, prefix="/api/v1/admin/users", tags=["Admin Users"])
app.include_router(event_router.router, prefix="/api/v1/events", tags=["Events"])
app.include_router(stats_router.router, prefix="/api/v1/stats", tags=["Stats"])
app.include_router(guide_router.router, prefix="/api/v1/guides", tags=["Guides"])
app.include_router(comment_router.router, prefix="/api/v1/comments", tags=["Comments"])
app.include_router(notification_router.router, prefix="/api/v1/notifications", tags=["Notifications"])

@app.get("/")
def root():
    return {"message": "Welcome to the Game Backend API"}
