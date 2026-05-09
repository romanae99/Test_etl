# =============================================================================
# config/logging_config.py
# Configuración de logging: fichero + consola con colores
# =============================================================================

import logging
import sys
from datetime import datetime
from pathlib import Path
from config.settings import LOG_DIR


def setup_logging(name: str = "etl") -> logging.Logger:
    """
    Configura y devuelve un logger con salida a consola y fichero.
    
    - Consola: nivel INFO con colores
    - Fichero:  nivel DEBUG con timestamp en el nombre
    """
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    if logger.handlers:
        return logger  # evitar handlers duplicados

    formatter_file = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(module)-20s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    formatter_console = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%H:%M:%S",
    )

    # --- Handler: fichero ---
    log_file = LOG_DIR / f"etl_{datetime.now():%Y%m%d_%H%M%S}.log"
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter_file)

    # --- Handler: consola con colores ANSI ---
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(_ColorFormatter(formatter_console))

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    logger.info(f"Logger iniciado → {log_file}")
    return logger


class _ColorFormatter(logging.Formatter):
    """Añade colores ANSI a los niveles de log en consola."""

    COLORS = {
        "DEBUG":    "\033[36m",   # cyan
        "INFO":     "\033[32m",   # verde
        "WARNING":  "\033[33m",   # amarillo
        "ERROR":    "\033[31m",   # rojo
        "CRITICAL": "\033[35m",   # magenta
    }
    RESET = "\033[0m"

    def __init__(self, base_formatter: logging.Formatter):
        super().__init__()
        self._base = base_formatter

    def format(self, record: logging.LogRecord) -> str:
        color = self.COLORS.get(record.levelname, "")
        message = self._base.format(record)
        return f"{color}{message}{self.RESET}"