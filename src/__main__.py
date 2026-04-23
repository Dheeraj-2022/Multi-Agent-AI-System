"""Application entry-point for ``python -m src`` or ``uvicorn``."""

import uvicorn

from src.config import settings


def main() -> None:
    uvicorn.run(
        "src.api.app:app",
        host=settings.api_host,
        port=settings.api_port,
        workers=settings.api_workers,
        reload=False,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
