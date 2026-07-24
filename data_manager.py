import pandas as pd
import logging
from typing import Dict, List, Any, Optional

from utils import load_consolidated_data, save_consolidated_data
from config import FILES

logger = logging.getLogger(__name__)


class DataManager:
    """Gestiona el almacenamiento y operaciones sobre datos consolidados"""

    def __init__(self):
        self.consolidated_data: List[Dict[str, Any]] = []
        self.consolidated_file = FILES['consolidated_data']
        self.load_consolidated_data()

    # Carga y guardado
    def load_consolidated_data(self):
        """Carga los datos consolidados existentes desde el disco"""
        self.consolidated_data = load_consolidated_data(self.consolidated_file)
        self._ensure_reviews_field()
        self._dedupe_by_url_preserving_order()
        logger.info(f"Cargadas {len(self.consolidated_data)} atracciones desde datos consolidados")

    def save_consolidated_data(self):
        """Guarda los datos consolidados en el disco"""
        self._ensure_reviews_field()
        self._dedupe_by_url_preserving_order()
        logger.info(f"Guardando {len(self.consolidated_data)} atracciones en {self.consolidated_file}")
        try:
            save_consolidated_data(self.consolidated_data, self.consolidated_file)
            logger.info(f"Datos consolidados guardados correctamente en {self.consolidated_file}")
        except Exception as e:
            logger.error(f"Error al guardar datos consolidados: {str(e)}")
            raise

    # Utilidades internas
    def _ensure_reviews_field(self):
        for a in self.consolidated_data:
            a.setdefault('reviews', [])
            a.setdefault('reviews_count', len(a.get('reviews', [])))

    def _dedupe_by_url_preserving_order(self):
        seen = {}
        result = []
        for a in self.consolidated_data:
            url = a.get('url') or ''
            if not url:
                a.setdefault('reviews', [])
                result.append(a)
                continue

            if url not in seen:
                a.setdefault('reviews', [])
                a['reviews_count'] = len(a['reviews'])
                result.append(a)
                seen[url] = a
            else:
                original = seen[url]
                for k, v in a.items():
                    if k == 'reviews':
                        continue
                    if v not in (None, '', [], {}, 0):
                        original[k] = v
                new_reviews = a.get('reviews', [])
                if len(new_reviews) >= len(original.get('reviews', [])):
                    original['reviews'] = new_reviews
                original['reviews_count'] = len(original.get('reviews', []))
        self.consolidated_data = result

    def _find_by_url(self, url: str) -> Optional[Dict[str, Any]]:
        if not url:
            return None
        for a in self.consolidated_data:
            if a.get('url') == url:
                return a
        return None

    def _upsert_by_url(self, new_att: Dict[str, Any]):
        url = new_att.get('url') or ''
        if not url:
            logger.error(f"No se puede insertar atracción sin URL: {new_att.get('attraction_name','DESCONOCIDO')}")
            return

        new_att.setdefault('reviews', [])
        new_att['reviews_count'] = len(new_att['reviews'])

        existing = self._find_by_url(url)
        if existing is None:
            self.consolidated_data.append(new_att)
            logger.info(f"Atracción agregada: {new_att.get('attraction_name','sin nombre')}")
            return

        for k, v in new_att.items():
            if k == 'reviews':
                continue
            if v not in (None, '', [], {}, 0):
                existing[k] = v

        if len(new_att['reviews']) >= len(existing.get('reviews', [])):
            existing['reviews'] = new_att['reviews']
        existing['reviews_count'] = len(existing.get('reviews', []))
        logger.info(f"Atracción actualizada: {existing.get('attraction_name','sin nombre')} ({existing['reviews_count']} reseñas)")

    # Guardado de atracciones
    def save_region_attractions_final(self, region_name: str, all_attractions: List[Dict[str, Any]]):
        if not all_attractions:
            return False
        self.load_consolidated_data()
        for att in all_attractions:
            att['region'] = region_name
            att.setdefault('reviews', [])
            self._upsert_by_url(att)
        self.save_consolidated_data()
        return True

    def save_attractions_incrementally(self, region_name: str, new_attractions: List[Dict[str, Any]]):
        if not new_attractions:
            return False
        self.load_consolidated_data()
        for att in new_attractions:
            att['region'] = region_name
            att.setdefault('reviews', [])
            self._upsert_by_url(att)
        self.save_consolidated_data()
        return True

    # Guardado de reseñas
    def save_attraction_with_reviews_final(self, region_name: str, attraction_name: str, url: str,
                                           final_reviews: List[Dict[str, Any]]):
        self.load_consolidated_data()
        att = {
            'region': region_name,
            'attraction_name': attraction_name,
            'url': url,
            'reviews': final_reviews or []
        }
        self._upsert_by_url(att)
        self.save_consolidated_data()
        return True

    def update_attraction_final_reviews(self, region_name: str, attraction_name: str, url: str,
                                        final_reviews: List[Dict[str, Any]]):
        return self.save_attraction_with_reviews_final(region_name, attraction_name, url, final_reviews)

    def save_reviews_incrementally_by_url(self, url: str, new_reviews: List[Dict[str, Any]]):
        if not url or not new_reviews:
            return False
        self.load_consolidated_data()
        att = self._find_by_url(url)
        if att is None:
            logger.error(f"No se pueden guardar reseñas, URL no encontrada: {url}")
            return False
        att.setdefault('reviews', [])
        existing_ids = {r.get('review_id') for r in att['reviews'] if r.get('review_id')}
        to_add = []
        for r in new_reviews:
            rid = r.get('review_id')
            if rid and rid not in existing_ids:
                to_add.append(r)
                existing_ids.add(rid)
            elif not rid:
                to_add.append(r)
        if to_add:
            att['reviews'].extend(to_add)
            att['reviews_count'] = len(att['reviews'])
            self.save_consolidated_data()
            logger.info(f"Guardadas incrementalmente {len(to_add)} reseñas en {url}")
            return True
        return False

    # Consultas
    def get_region_attractions(self, region_name: str) -> List[Dict[str, Any]]:
        return [a for a in self.consolidated_data if a.get('region') == region_name]

    def get_attractions_continuation_point(self, region_name: str) -> int:
        count = len(self.get_region_attractions(region_name))
        logger.info(f"Encontradas {count} atracciones existentes para {region_name}")
        return count

    def get_reviews_continuation_point(self, attraction_name: str, region_name: str) -> int:
        for a in self.get_region_attractions(region_name):
            if a.get('attraction_name') == attraction_name:
                return len(a.get('reviews', []))
        return 0

    def get_reviews_count_by_url(self, url: str) -> int:
        att = self._find_by_url(url)
        return len(att.get('reviews', [])) if att else 0

    def has_reviews_for_url(self, url: str) -> bool:
        return self.get_reviews_count_by_url(url) > 0

    def get_attractions_count(self) -> int:
        return len(self.consolidated_data)

    def get_reviews_count(self, region_name: str = None) -> int:
        if region_name:
            return sum(len(a.get('reviews', [])) for a in self.get_region_attractions(region_name))
        return sum(len(a.get('reviews', [])) for a in self.consolidated_data)

    # Exportación
    def export_to_formats(self):
        if not self.consolidated_data:
            return False
        try:
            flattened: List[Dict[str, Any]] = []
            for a in self.consolidated_data:
                base = {
                    'region': a.get('region', ''),
                    'attraction_name': a.get('attraction_name', ''),
                    'place_type': a.get('place_type', ''),
                    'rating': a.get('rating', 0.0),
                    'reviews_count': a.get('reviews_count', len(a.get('reviews', [])))
                }
                reviews = a.get('reviews', [])
                if reviews:
                    for r in reviews:
                        row = base.copy()
                        row.update({
                            'username': r.get('username', ''),
                            'review_rating': r.get('rating', 0.0),
                            'review_title': str(r.get('title', '')).strip(),
                            'review_text': str(r.get('review_text', '')).strip(),
                            'user_location': r.get('location', ''),
                            'contributions': r.get('contributions', 0),
                            'visit_date': r.get('visit_date', ''),
                            'written_date': r.get('written_date', ''),
                            'companion_type': r.get('companion_type', ''),
                            'review_language': r.get('language', '')
                        })
                        flattened.append(row)
                else:
                    row = base.copy()
                    row.update({
                        'username': '',
                        'review_rating': 0.0,
                        'review_title': '',
                        'review_text': '',
                        'user_location': '',
                        'contributions': 0,
                        'visit_date': '',
                        'written_date': '',
                        'companion_type': '',
                        'review_language': ''
                    })
                    flattened.append(row)

            df = pd.DataFrame(flattened)

            ordered_cols = [
                'region', 'attraction_name', 'place_type',
                'rating', 'reviews_count', 'username', 'review_rating',
                'review_title', 'review_text', 'user_location', 'contributions',
                'visit_date', 'written_date', 'companion_type', 'review_language'
            ]
            df = df[ordered_cols]

            df = df.map(
                lambda x: ("'" + x) if isinstance(x, str) and x.startswith("=") else x
            )

            import re
            def sanitize_text(value):
                if isinstance(value, str):
                    value = re.sub(r'[\r\n\u2028\u2029]+', ' ', value)
                    return value.strip()
                return value

            df = df.map(sanitize_text)

            export_dir = "data"
            import os, csv
            os.makedirs(export_dir, exist_ok=True)

            for region, region_df in df.groupby("region"):
                region_name = str(region) if region else "SinRegion"
                safe_name = re.sub(r'[:\\/*?[\]]', '', region_name).replace(" ", "_")

                csv_file = os.path.join(export_dir, f"{safe_name}.csv")
                region_df.to_csv(
                    csv_file,
                    index=False,
                    encoding="utf-8-sig",
                    sep=";",
                    quoting=csv.QUOTE_ALL,
                    escapechar='\\'
                )

                xlsx_file = os.path.join(export_dir, f"{safe_name}.xlsx")
                with pd.ExcelWriter(xlsx_file, engine="xlsxwriter") as writer:
                    region_df.to_excel(writer, sheet_name=region_name[:31], index=False)
                    worksheet = writer.sheets[region_name[:31]]

                    for idx, col in enumerate(region_df.columns):
                        col_len = len(col) + 2
                        worksheet.set_column(idx, idx, col_len)

                    worksheet.freeze_panes(1, 0)
                    worksheet.autofilter(0, 0, len(region_df), len(region_df.columns) - 1)

            logger.info("Exportación finalizada: un CSV y un XLSX por región en /data/")
            return True

        except Exception as e:
            logger.error(f"Error al exportar datos: {str(e)}")
            return False


    def clear_region_reviews(self, region_name: str):
        """Elimina todas las reseñas de una región específica"""
        self.load_consolidated_data()
        modified = False
        for a in self.consolidated_data:
            if a.get("region") == region_name:
                if a.get("reviews"):
                    a["reviews"] = []
                    a["reviews_count"] = 0
                    modified = True
        if modified:
            self.save_consolidated_data()
            logger.info(f"Todas las reseñas de la región '{region_name}' fueron eliminadas")
            print(f"\nTodas las reseñas de la región '{region_name}' fueron eliminadas.")
        else:
            print(f"\nLa región '{region_name}' no tenía reseñas para eliminar.")

    def get_statistics(self):
        """Genera estadísticas sobre los datos consolidados"""
        if not self.consolidated_data:
            return None
        
        stats = {
            'total_attractions': len(self.consolidated_data),
            'total_reviews': sum(len(a.get('reviews', [])) for a in self.consolidated_data),
            'regions': {},
            'place_types': {},
            'ratings': {
                'with_rating': 0,
                'without_rating': 0,
                'average': 0.0
            }
        }
        
        total_rating = 0.0
        rating_count = 0
        
        for attraction in self.consolidated_data:
            region = attraction.get('region', 'Unknown')
            stats['regions'][region] = stats['regions'].get(region, 0) + 1
            
            place_type = attraction.get('place_type', 'Unknown')
            stats['place_types'][place_type] = stats['place_types'].get(place_type, 0) + 1
            
            rating = attraction.get('rating', 0.0)
            if rating > 0:
                stats['ratings']['with_rating'] += 1
                total_rating += rating
                rating_count += 1
            else:
                stats['ratings']['without_rating'] += 1
        
        if rating_count > 0:
            stats['ratings']['average'] = total_rating / rating_count
        
        return stats
