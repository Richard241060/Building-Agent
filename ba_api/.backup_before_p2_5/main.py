"""
BA API Entry Point
"""

import uvicorn
from api.config import get_settings


def main():
    """Main entry point for the BA API"""
    settings = get_settings()

    uvicorn.run(
        "api.server:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
        access_log=True
    )


if __name__ == "__main__":
    main()