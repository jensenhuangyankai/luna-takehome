"""
Centralized logger configuration for the FastAPI app.
"""
from __future__ import annotations

import logging
from logging import Logger


def get_logger(name: str) -> Logger:
    """
    Create or return a module-scoped logger with sane defaults.
    """
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "[%(levelname)s] %(asctime)s %(name)s - %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


logger = get_logger("app")

