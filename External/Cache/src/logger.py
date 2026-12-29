import copy
import logging
import os
import sys
from typing import ClassVar, TextIO, override
 
 
class CustomFormatter(logging.Formatter):
    """Logging formatter that colors only the [LEVEL] tag."""
 
    GREY: ClassVar[str] = "\x1b[38;20m"
    BLUE: ClassVar[str] = "\x1b[34m"
    YELLOW: ClassVar[str] = "\x1b[33;20m"
    RED: ClassVar[str] = "\x1b[31;20m"
    BOLD_RED: ClassVar[str] = "\x1b[31;1m"
    BOLD_WHITE: ClassVar[str] = "\x1b[1m"
    RESET: ClassVar[str] = "\x1b[0m"
 
    DEFAULT_FORMAT: ClassVar[str] = (
        "%(tag)s (%(asctime)s) %(name)s: %(message)s " + BOLD_WHITE + "(%(filename)s:%(lineno)d)" + RESET
    )
 
    COLORS: ClassVar[dict[int, str]] = {
        logging.DEBUG: GREY,
        logging.INFO: BLUE,
        logging.WARNING: YELLOW,
        logging.ERROR: RED,
        logging.CRITICAL: BOLD_RED,
    }
 
    def __init__(
        self,
        fmt: str = DEFAULT_FORMAT,
        datefmt: str | None = None,
        *,
        stream: TextIO | None = None,
        use_color: bool | None = None,
    ) -> None:
        super().__init__(fmt, datefmt)
        if use_color is None:
            use_color = self._supports_color(stream or sys.stderr)
        self.use_color = use_color
 
    @staticmethod
    def _supports_color(stream: TextIO) -> bool:
        if os.environ.get("NO_COLOR"):
            return False
        if os.environ.get("FORCE_COLOR"):
            return True
        return hasattr(stream, "isatty") and stream.isatty()
 
    @override
    def formatMessage(self, record: logging.LogRecord) -> str:
        name = "WARN" if record.levelno == logging.WARNING else record.levelname
        tag = f"[{name}]"
        color = self.COLORS.get(record.levelno)
        if self.use_color and color is not None:
            tag = f"{color}{tag}{self.RESET}"
        # Copy so other handlers don't see this handler's color codes
        record = copy.copy(record)
        record.tag = tag
        return super().formatMessage(record) + self.RESET


def setup_logging(level: int = logging.DEBUG) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(CustomFormatter(stream=handler.stream))
    logging.basicConfig(level=level, handlers=[handler])


if __name__ == "__main__":
    handler = logging.StreamHandler()
    handler.setFormatter(CustomFormatter(stream=handler.stream))

    logger = logging.getLogger("my_app")
    logger.setLevel(logging.DEBUG)
    logger.addHandler(handler)

    logger.debug("debug message")
    logger.info("info message")
    logger.warning("warning message")
    logger.error("error message")
    logger.critical("critical message")