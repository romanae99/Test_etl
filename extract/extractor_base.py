# =============================================================================
# extract/extractor_yiyit.py
# Extractor específico para la fuente Yiyit (API paginada)
# =============================================================================

import time
import json
import logging
from datetime import datetime
from pathlib import Path

import requests

from extract.extractor_base import BaseExtractor
from config.settings import SOURCE, ETL, RAW_DIR

logger = logging.getLogger("etl")


class YiyitExtractor(BaseExtractor):
    """
    Extrae datos de la API de Yiyit con paginación automática.

    Flujo:
      1. Hace GET al endpoint con parámetros de página
      2. Repite hasta que no haya más páginas
      3. Guarda el JSON crudo en data/raw/ (si ETL.save_raw = True)
      4. Devuelve lista de registros planos
    """

    def __init__(self):
        super().__init__(source_name="Yiyit API")
        self.base_url  = SOURCE["base_url"]
        self.endpoint  = SOURCE["endpoint"]
        self.api_key   = SOURCE["api_key"]
        self.timeout   = SOURCE["timeout"]
        self.page_size = SOURCE["page_size"]
        self.session   = self._build_session()

    # ------------------------------------------------------------------
    # Implementación del método abstracto
    # ------------------------------------------------------------------

    def extract(self) -> list[dict]:
        all_records: list[dict] = []
        page = 1

        while True:
            logger.debug(f"  Fetching página {page} (size={self.page_size})")
            batch = self._fetch_page(page)

            if not batch:
                logger.debug("  Sin más registros, finalizando paginación")
                break

            all_records.extend(batch)
            logger.debug(f"  Acumulados: {len(all_records)} registros")

            if len(batch) < self.page_size:
                break  # última página (incompleta)

            page += 1

        if ETL["save_raw"]:
            self._save_raw(all_records)

        return all_records

    # ------------------------------------------------------------------
    # Métodos privados
    # ------------------------------------------------------------------

    def _build_session(self) -> requests.Session:
        session = requests.Session()
        session.headers.update({
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type":  "application/json",
            "Accept":        "application/json",
        })
        return session

    def _fetch_page(self, page: int) -> list[dict]:
        """Llama a la API y devuelve la lista de registros de esa página."""
        url = f"{self.base_url}{self.endpoint}"
        params = {"page": page, "per_page": self.page_size}

        for attempt in range(1, ETL["retry_attempts"] + 1):
            try:
                response = self.session.get(url, params=params, timeout=self.timeout)
                response.raise_for_status()
                payload = response.json()

                # Adaptamos según la estructura real de la API
                # Yiyit puede devolver: {"data": [...]} o directamente [...]
                if isinstance(payload, list):
                    return payload
                return payload.get("data", payload.get("results", []))

            except requests.exceptions.HTTPError as e:
                logger.warning(f"  HTTP {e.response.status_code} en intento {attempt}: {e}")
            except requests.exceptions.ConnectionError as e:
                logger.warning(f"  Error de conexión en intento {attempt}: {e}")
            except requests.exceptions.Timeout:
                logger.warning(f"  Timeout en intento {attempt}")

            if attempt < ETL["retry_attempts"]:
                wait = ETL["retry_delay"] * attempt
                logger.debug(f"  Esperando {wait}s antes de reintentar...")
                time.sleep(wait)

        raise RuntimeError(f"No se pudo obtener la página {page} tras {ETL['retry_attempts']} intentos")

    def _save_raw(self, records: list[dict]) -> None:
        """Guarda los datos crudos en data/raw/ como JSON con timestamp."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = RAW_DIR / f"yiyit_raw_{timestamp}.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=2)
        logger.debug(f"  Datos crudos guardados → {filepath}")