"""CLI entry."""

from __future__ import annotations

import uvicorn

from redrover_foundation.config import load_settings
from redrover_foundation.http import create_app


def main() -> None:
    settings = load_settings()
    uvicorn.run(create_app(settings), host=settings.listen_host, port=settings.listen_port)


if __name__ == "__main__":
    main()
