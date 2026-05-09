# =============================================================================
# transform/normalizer.py
# Normalización: renombrado de columnas, estructura final uniforme
# =============================================================================

import logging
from config.settings import TRANSFORM

logger = logging.getLogger("etl")


# Mapeo de nombres de campo: origen → destino
# Ajusta según los campos reales que devuelve Yiyit
FIELD_MAP = {
    # Yiyit API field  →  nombre en BD destino
    "id":              "id_producto",
    "name":            "nombre",
    "title":           "nombre",          # alias común
    "description":     "descripcion",
    "desc":            "descripcion",
    "price":           "precio",
    "precio":          "precio",
    "category":        "categoria",
    "cat":             "categoria",
    "brand":           "marca",
    "stock":           "stock",
    "quantity":        "stock",
    "sku":             "sku",
    "reference":       "sku",
    "image_url":       "url_imagen",
    "img":             "url_imagen",
    "created_at":      "fecha_creacion",
    "updated_at":      "fecha_actualizacion",
    "active":          "activo",
    "enabled":         "activo",
    "status":          "estado",
}

# Campos que queremos en el registro final (y su valor por defecto si no existen)
SCHEMA = {
    "id_producto":          None,
    "nombre":               None,
    "descripcion":          None,
    "precio":               0.0,
    "categoria":            "Sin categoría",
    "marca":                None,
    "stock":                0,
    "sku":                  None,
    "url_imagen":           None,
    "fecha_creacion":       None,
    "fecha_actualizacion":  None,
    "activo":               True,
    "estado":               "activo",
}


class Normalizer:
    """
    Transforma la estructura de cada registro al esquema final:
      1. Renombra campos según FIELD_MAP
      2. Descarta campos desconocidos
      3. Rellena campos faltantes con defaults del SCHEMA
      4. Aplica conversiones de tipo por campo
    """

    def normalize(self, records: list[dict]) -> list[dict]:
        logger.info(f"[TRANSFORM] Normalizando {len(records)} registros")
        normalized = [self._normalize_record(r) for r in records]
        logger.info("[TRANSFORM] ✓ Normalización completada")
        return normalized

    def _normalize_record(self, record: dict) -> dict:
        # 1. Renombrar campos
        renamed: dict = {}
        for original_key, value in record.items():
            target_key = FIELD_MAP.get(original_key.lower())
            if target_key and target_key not in renamed:  # primer match gana
                renamed[target_key] = value

        # 2. Aplicar schema (defaults para los que faltan)
        result = {}
        for field, default in SCHEMA.items():
            result[field] = renamed.get(field, default)

        # 3. Conversiones de tipo
        result = self._coerce_types(result)

        return result

    def _coerce_types(self, r: dict) -> dict:
        # precio → float
        if r["precio"] is not None:
            try:
                r["precio"] = float(r["precio"])
            except (ValueError, TypeError):
                r["precio"] = 0.0

        # stock → int
        if r["stock"] is not None:
            try:
                r["stock"] = int(r["stock"])
            except (ValueError, TypeError):
                r["stock"] = 0

        # activo → bool
        if isinstance(r["activo"], str):
            r["activo"] = r["activo"].lower() in ("true", "1", "yes", "si", "activo")

        # estado → string lowercase
        if r["estado"] is not None:
            r["estado"] = str(r["estado"]).lower().strip()

        return r