# =============================================================================
# transform/cleaner.py
# Limpieza de datos: nulos, tipos, strings, fechas
# =============================================================================

import logging
import re
from datetime import datetime
from config.settings import TRANSFORM

logger = logging.getLogger("etl")


class Cleaner:
    """
    Limpia y estandariza los registros extraídos antes de validarlos.

    Operaciones:
      - Reemplaza valores nulos conocidos por None
      - Elimina espacios y caracteres extraños en strings
      - Normaliza precios a float
      - Normaliza fechas al formato configurado
      - Trunca strings demasiado largos
    """

    NULL_VALUES = set(TRANSFORM["null_values"])
    DATE_FORMAT = TRANSFORM["date_format"]
    MAX_LEN     = TRANSFORM["max_string_length"]

    # Formatos de fecha que intentamos parsear automáticamente
    DATE_FORMATS_IN = [
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%m/%d/%Y",
    ]

    def clean(self, records: list[dict]) -> list[dict]:
        logger.info(f"[TRANSFORM] Iniciando limpieza de {len(records)} registros")
        cleaned = [self._clean_record(r) for r in records]
        logger.info(f"[TRANSFORM] ✓ Limpieza completada")
        return cleaned

    # ------------------------------------------------------------------

    def _clean_record(self, record: dict) -> dict:
        return {key: self._clean_value(key, value) for key, value in record.items()}

    def _clean_value(self, key: str, value):
        # 1. Nulos explícitos
        if value is None or str(value).strip() in self.NULL_VALUES:
            return None

        # 2. Strings
        if isinstance(value, str):
            value = self._clean_string(value)
            # Intentar parsear si el campo parece fecha
            if self._looks_like_date(key, value):
                parsed = self._parse_date(value)
                if parsed:
                    return parsed
            return value

        # 3. Numérico representado como string (e.g. "12.50 €")
        if isinstance(value, str) and self._looks_like_price(key):
            return self._parse_price(value)

        return value

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _clean_string(self, s: str) -> str:
        s = s.strip()
        s = re.sub(r"\s+", " ", s)           # colapsar espacios múltiples
        s = s.replace("\u00a0", " ")          # non-breaking space
        if len(s) > self.MAX_LEN:
            logger.debug(f"  String truncado a {self.MAX_LEN} chars")
            s = s[: self.MAX_LEN]
        return s if s else None

    def _looks_like_date(self, key: str, value: str) -> bool:
        date_keywords = ("fecha", "date", "created", "updated", "at", "time")
        return any(kw in key.lower() for kw in date_keywords)

    def _looks_like_price(self, key: str) -> bool:
        price_keywords = ("precio", "price", "coste", "cost", "importe", "amount")
        return any(kw in key.lower() for kw in price_keywords)

    def _parse_date(self, value: str) -> str | None:
        for fmt in self.DATE_FORMATS_IN:
            try:
                return datetime.strptime(value, fmt).strftime(self.DATE_FORMAT)
            except ValueError:
                continue
        logger.debug(f"  No se pudo parsear la fecha: '{value}'")
        return value  # devolvemos el original si no parsea

    def _parse_price(self, value) -> float | None:
        try:
            clean = re.sub(r"[^\d.,]", "", str(value))
            clean = clean.replace(",", ".")
            return float(clean)
        except ValueError:
            return None