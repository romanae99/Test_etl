# =============================================================================
# transform/validator.py
# Validación de calidad: campos obligatorios, rangos, completitud
# =============================================================================

import json
import logging
from datetime import datetime
from config.settings import QUALITY, REJECTED_DIR

logger = logging.getLogger("etl")


class Validator:
    """
    Separa los registros válidos de los rechazados aplicando reglas de calidad.

    Reglas configuradas en settings.QUALITY:
      - required_fields: campos que no pueden ser None
      - min_completeness: porcentaje mínimo de campos no nulos
      - price_range: rango válido de precio

    Los rechazados se guardan en data/rejected/ para revisión.
    """

    REQUIRED   = QUALITY["required_fields"]
    MIN_COMP   = QUALITY["min_completeness"]
    PRICE_MIN, PRICE_MAX = QUALITY["price_range"]

    def validate(self, records: list[dict]) -> tuple[list[dict], list[dict]]:
        logger.info(f"[TRANSFORM] Validando {len(records)} registros")
        valid, rejected = [], []

        for record in records:
            errors = self._check(record)
            if errors:
                rejected.append({**record, "_errors": errors})
            else:
                valid.append(record)

        logger.info(f"[TRANSFORM] ✓ Válidos: {len(valid)} | Rechazados: {len(rejected)}")

        if rejected:
            self._save_rejected(rejected)

        return valid, rejected

    # ------------------------------------------------------------------

    def _check(self, r: dict) -> list[str]:
        errors = []

        # 1. Campos obligatorios
        for field in self.REQUIRED:
            if r.get(field) is None or str(r.get(field, "")).strip() == "":
                errors.append(f"Campo obligatorio vacío: '{field}'")

        # 2. Completitud mínima
        total = len(r)
        non_null = sum(1 for v in r.values() if v is not None and str(v).strip() != "")
        completeness = non_null / total if total > 0 else 0
        if completeness < self.MIN_COMP:
            errors.append(
                f"Completitud insuficiente: {completeness:.0%} < {self.MIN_COMP:.0%}"
            )

        # 3. Rango de precio
        precio = r.get("precio")
        if precio is not None:
            try:
                precio = float(precio)
                if not (self.PRICE_MIN <= precio <= self.PRICE_MAX):
                    errors.append(
                        f"Precio fuera de rango: {precio} "
                        f"(esperado {self.PRICE_MIN}–{self.PRICE_MAX})"
                    )
            except (ValueError, TypeError):
                errors.append(f"Precio no numérico: '{precio}'")

        # 4. ID duplicado dentro del batch (detección simple)
        # (la deduplicación completa se hace en el loader contra la BD)

        return errors

    def _save_rejected(self, rejected: list[dict]) -> None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = REJECTED_DIR / f"rejected_{timestamp}.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(rejected, f, ensure_ascii=False, indent=2, default=str)
        logger.warning(f"[TRANSFORM] Rechazados guardados → {filepath}")