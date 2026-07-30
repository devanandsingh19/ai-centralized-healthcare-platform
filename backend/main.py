"""
Application entry point.

Run with:
    uvicorn main:app --reload
or:
    python main.py
"""

import uvicorn

from app.core.application import create_application

app = create_application()

if __name__ == "__main__":
    from app.config import get_settings

    settings = get_settings()
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        workers=settings.workers,
    )
