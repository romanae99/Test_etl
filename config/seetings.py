# =============================================================================
# config/settings.py
# Configuración central del proyecto ETL
# =============================================================================

import os
from pathlib import Path

# --- Rutas base ---
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
REJECTED_DIR = DATA_DIR / "rejected"
LOG_DIR = BASE_DIR / "logs"

# Crear directorios si no existen
for directory in [RAW_DIR, PROCESSED_DIR, REJECTED_DIR, LOG_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# --- Fuente de datos (Yiyit / API / CSV / etc.) ---
SOURCE = {
    "type": "api",                          # "api" | "csv" | "database"
    "base_url": "https://api.yiyit.com/v1", # URL base de la API
    "endpoint": "/products",               # Endpoint específico
    "api_key": os.getenv("YIYIT_API_KEY", "TU_API_KEY_AQUI"),
    "timeout": 30,                         # segundos
    "page_size": 100,                      # registros por página
}

# --- Destino (base de datos de carga) ---
DATABASE = {
    "engine": "postgresql",                # "postgresql" | "mysql" | "sqlite"
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", 5432)),
    "name": os.getenv("DB_NAME", "etl_db"),
    "user": os.getenv("DB_USER", "etl_user"),
    "password": os.getenv("DB_PASSWORD", ""),
    "schema": "public",
    "table": "productos",
}

# --- Parámetros de transformación ---
TRANSFORM = {
    "encoding": "utf-8",
    "date_format": "%Y-%m-%d",
    "decimal_separator": ".",
    "null_values": ["", "N/A", "NULL", "null", "None", "-"],
    "max_string_length": 500,
}

# --- Control de calidad ---
QUALITY = {
    "min_completeness": 0.80,   # al menos 80% de campos rellenos
    "required_fields": ["id", "nombre", "precio"],
    "price_range": (0, 99999),  # rango válido de precios
}

# --- Comportamiento del ETL ---
ETL = {
    "batch_size": 500,          # registros por lote al cargar
    "retry_attempts": 3,        # reintentos en caso de error
    "retry_delay": 5,           # segundos entre reintentos
    "save_raw": True,           # guardar siempre los datos crudos
    "mode": "upsert",           # "insert" | "upsert" | "replace"
}