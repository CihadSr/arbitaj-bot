from pathlib import Path

from loguru import logger


def setup_logging(log_file: str) -> None:
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    logger.remove()
    logger.add(
        log_file,
        rotation="10 MB",
        retention="14 days",
        level="INFO",
        encoding="utf-8",
        enqueue=True,
        backtrace=False,
        diagnose=False,
    )
    logger.add(
        lambda msg: print(msg, end=""),
        level="INFO",
        colorize=True,
        format="<green>{time:HH:mm:ss}</green> <level>{level: <8}</level> {message}",
    )


def get_logger():
    return logger
