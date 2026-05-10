from __future__ import annotations

import logging
import sys


def setup_logging(level: str = "INFO", log_file: str | None = None) -> None:
    fmt = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    h: list[logging.Handler] = [logging.StreamHandler(sys.stdout)]
    if log_file:
        h.append(logging.FileHandler(log_file, encoding="utf-8"))
    logging.basicConfig(
        level=level.upper(),
        format=fmt,
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=h,
    )
