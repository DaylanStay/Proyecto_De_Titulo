import asyncio
import random
import logging
from typing import List, Dict, Optional
import httpx
from fake_useragent import UserAgent
from extractors import AttractionsExtractor, ReviewsExtractor
from utils import (
    convert_url_to_spanish, convert_url_to_english,
    is_empty_reviews_page, remove_duplicate_reviews, get_next_page_url
)
from config import SCRAPING_CONFIG

logger = logging.getLogger(__name__)

def run_async(coro):
    """Ejecuta una corrutina manejando correctamente el event loop"""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            return asyncio.create_task(coro)
        else:
            return loop.run_until_complete(coro)
    except RuntimeError:
        loop = asyncio.new_event_loop()
        try:
            asyncio.set_event_loop(loop)
            return loop.run_until_complete(coro)
        finally:
            try:
                loop.run_until_complete(loop.shutdown_asyncgens())
            except Exception:
                pass
            if not loop.is_running():
                loop.close()

def _build_base_headers(ua: str) -> Dict[str, str]:
    return {
        "User-Agent": ua,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "es-ES,es;q=0.8,en-US;q=0.5,en;q=0.3",
        "Accept-Encoding": "gzip, deflate",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
    }

def _random_accept_language() -> str:
    return random.choice([
        'es-ES,es;q=0.8,en-US;q=0.5,en;q=0.3',
        'es-PE,es;q=0.9,en;q=0.8',
        'es-MX,es;q=0.9,en-US;q=0.8,en;q=0.7',
        'es;q=0.9,en;q=0.8'
    ])

class TripAdvisorScraper:
    MAX_CONCURRENCY = 3
    REVIEWS_PER_PAGE = 10

    def __init__(self, data_manager=None, max_concurrency: int = 3):
        self.ua = UserAgent()
        self._client: Optional[httpx.AsyncClient] = None
        self._stopped = asyncio.Event()
        self._consecutive_403 = 0

        self._request_count = 0
        self._max_requests_per_session = 10

        self._max_concurrency = max(1, min(self.MAX_CONCURRENCY, max_concurrency))
        self._sem = asyncio.Semaphore(self._max_concurrency)

        self.attractions_extractor = AttractionsExtractor()
        self.reviews_extractor = ReviewsExtractor()
        self.data_manager = data_manager

        self._global_backoff = asyncio.Event()
        self._global_backoff.set()

        self._is_closed = False

    # Ciclo de vida del cliente HTTP
    async def _ensure_client(self):
        if self._is_closed:
            raise RuntimeError("Scraper has been closed")
            
        if self._client is None:
            headers = _build_base_headers(self.ua.random)
            self._client = httpx.AsyncClient(
                headers=headers,
                follow_redirects=True,
                timeout=httpx.Timeout(45.0),
                limits=httpx.Limits(
                    max_connections=self._max_concurrency * 2,
                    max_keepalive_connections=self._max_concurrency
                )
            )

    async def _restart_client(self, long_sleep: float = 0.0):
        try:
            if self._client:
                await self._client.aclose()
        except Exception:
            pass
        self._client = None
        self._request_count = 0
        if long_sleep > 0:
            logger.warning(f"Esperando {long_sleep:.0f}s antes de reiniciar cliente...")
            await asyncio.sleep(long_sleep)
        await self._ensure_client()

    # GET con reintentos y backoff
    async def _get_with_retry(self, url: str, max_retries: int = 20) -> Optional[httpx.Response]:
        await self._ensure_client()

        for attempt in range(1, max_retries + 1):
            if self._stopped.is_set():
                logger.info("Cancelando requests por evento de stop")
                return None

            await self._global_backoff.wait()

            try:
                if self._consecutive_403 == 0:
                    delay = random.uniform(2.0, 4.0)
                elif self._consecutive_403 <= 2:
                    delay = random.uniform(6.0, 10.0)
                else:
                    delay = random.uniform(12.0, 18.0)

                await asyncio.sleep(delay)

                if self._request_count >= self._max_requests_per_session:
                    await self._restart_client(long_sleep=random.uniform(5, 10))

                assert self._client is not None
                self._client.headers["User-Agent"] = self.ua.random
                self._client.headers["Accept-Language"] = _random_accept_language()

                resp = await self._client.get(url)
                self._request_count += 1

                if resp.status_code == 200:
                    self._consecutive_403 = 0
                    if hasattr(self, "_global_backoff_count"):
                        self._global_backoff_count = 0
                    return resp

                if resp.status_code == 403:
                    self._consecutive_403 += 1
                    if self._consecutive_403 >= 9:
                        self._consecutive_403 = 0
                        logger.warning("9 errores 403 consecutivos, activando backoff global")

                        self._global_backoff.clear()

                        if not hasattr(self, "_global_backoff_count"):
                            self._global_backoff_count = 0
                        self._global_backoff_count += 1

                        delay_glob = min(3600 * 6, 1200 * (2 ** (self._global_backoff_count - 1)))
                        logger.warning(f"Pausando scraping global por {delay_glob/60:.0f} minutos")

                        async def release_after(delay: float):
                            await asyncio.sleep(delay)
                            await self._restart_client(long_sleep=0)
                            self._global_backoff.set()
                            logger.info("Backoff global terminado, retomando scraping")

                        asyncio.create_task(release_after(delay_glob))
                        continue

                    wait = min(300, (2 ** self._consecutive_403) + random.uniform(1, 3))
                    await self._restart_client()
                    await asyncio.sleep(wait)
                    continue

                await asyncio.sleep(random.uniform(5, 10))

            except httpx.ReadTimeout:
                wait = min(60.0, (2 ** attempt)) + random.uniform(0.5, 1.5)
                logger.warning(f"Timeout, reintentando en {wait:.1f}s...")
                await asyncio.sleep(wait)

            except httpx.HTTPStatusError as e:
                if e.response.status_code in (404, 410):
                    logger.error(f"Página no encontrada: {url}")
                    return None
                await asyncio.sleep(random.uniform(5, 10))

            except Exception as e:
                logger.error(f"Error de red: {e}")
                await asyncio.sleep(random.uniform(8, 14))

        return None

    # Wrapper síncrono
    def get_page_with_retry(self, url: str, max_retries: int = 20) -> Optional[httpx.Response]:
        return run_async(self._get_with_retry(url, max_retries=max_retries))

    # Scraping de atracciones
    async def _scrape_region_unlimited_async(self, region_name: str, base_url: str) -> List[Dict]:
        logger.info(f"Empezando extracción para la región: {region_name}")
        logger.info(f"URL base: {base_url}")

        await self._ensure_client()

        all_attractions: List[Dict] = []

        existing_count = 0
        if self.data_manager:
            existing_count = self.data_manager.get_attractions_continuation_point(region_name)
            if existing_count > 0:
                logger.info(f"Continuando desde {existing_count} atracciones existentes")

        start_page = existing_count // SCRAPING_CONFIG['attractions_per_page']
        page = start_page

        while True:
            url = base_url if page == 0 else get_next_page_url(base_url, page)
            logger.info(f"Extrayendo página {page + 1}: {url}")

            resp = await self._get_with_retry(url)
            if not resp:
                logger.error(f"No se pudo extraer la página {page + 1}, deteniendo scraping para: {region_name}")
                break

            html = resp.text
            attractions = self.attractions_extractor.extract_attractions_from_html(html, url)

            if not attractions:
                logger.info(f"Página {page + 1} cargada pero sin atracciones")
                break

            filtered = [
                a for a in attractions
                if a.get("reviews_count") not in (None, 0, "0", "", "N/A")
            ]
            skipped = len(attractions) - len(filtered)
            if skipped > 0:
                logger.info(f"Omitidas {skipped} atracciones sin reseñas")

            for attraction in filtered:
                attraction['position'] = attraction.get('position', 0)

            all_attractions.extend(filtered)

            logger.info(f"Encontradas {len(filtered)} atracciones en página {page + 1}")
            logger.info(f"Total acumulado: {len(all_attractions)} atracciones")

            page += 1
            await asyncio.sleep(random.uniform(6, 10))

        if all_attractions and self.data_manager:
            logger.info(f"Guardando {len(all_attractions)} atracciones para: {region_name}")
            self.data_manager.save_region_attractions_final(region_name, all_attractions)

        total_count = existing_count + len(all_attractions)
        logger.info(f"Completado scraping para {region_name}: {total_count} atracciones totales")
        return all_attractions

    def scrape_region_unlimited(self, region_name: str, base_url: str) -> List[Dict]:
        return run_async(self._scrape_region_unlimited_async(region_name, base_url))

    # Reseñas bilingües
    async def _extract_reviews_from_attraction_async(self, attraction_url: str, attraction_name: str,
                                                     region_name: str, max_reviews: Optional[int] = None) -> List[Dict]:
        logger.info(f"Extrayendo reseñas bilingües de: {attraction_name}")
        await self._ensure_client()

        all_reviews: List[Dict] = []

        existing_reviews_count = 0
        if self.data_manager:
            existing_reviews_count = self.data_manager.get_reviews_count_by_url(attraction_url)
            if existing_reviews_count > 0:
                logger.info(f"Continuando desde {existing_reviews_count} reseñas existentes")

        spanish_url = convert_url_to_spanish(attraction_url)
        spanish_reviews = await self._extract_reviews_for_language_async(
            spanish_url, attraction_name, region_name, 'Spanish', max_reviews, existing_reviews_count
        )
        all_reviews.extend(spanish_reviews)

        await asyncio.sleep(random.uniform(5, 8))

        english_url = convert_url_to_english(attraction_url)
        english_reviews = await self._extract_reviews_for_language_async(
            english_url, attraction_name, region_name, 'English', max_reviews, existing_reviews_count
        )
        all_reviews.extend(english_reviews)

        original_count = len(all_reviews)
        all_reviews = remove_duplicate_reviews(all_reviews)
        duplicates_removed = original_count - len(all_reviews)
        if duplicates_removed > 0:
            logger.info(f"Eliminadas {duplicates_removed} reseñas duplicadas")

        return all_reviews

    def extract_reviews_from_attraction(self, attraction_url: str, attraction_name: str,
                                        region_name: str, max_reviews: Optional[int] = None) -> List[Dict]:
        return run_async(self._extract_reviews_from_attraction_async(
            attraction_url, attraction_name, region_name, max_reviews
        ))

    # Reseñas por idioma
    async def _extract_reviews_for_language_async(self, base_url: str, attraction_name: str, region_name: str,
                                                  language: str, max_reviews: Optional[int] = None,
                                                  skip_count: int = 0) -> List[Dict]:
        all_reviews: List[Dict] = []

        start_page = skip_count // SCRAPING_CONFIG['reviews_per_page']
        page = start_page
        consecutive_empty_pages = 0
        max_empty_pages = SCRAPING_CONFIG['max_empty_pages']

        while True:
            if page == 0:
                url = base_url
            else:
                if "-Reviews-" in base_url:
                    url = base_url.replace("-Reviews-", f"-Reviews-or{page * SCRAPING_CONFIG['reviews_per_page']}-")
                else:
                    if "?" in base_url:
                        url = f"{base_url}&or{page * SCRAPING_CONFIG['reviews_per_page']}"
                    else:
                        url = f"{base_url}?or{page * SCRAPING_CONFIG['reviews_per_page']}"

            resp = await self._get_with_retry(url)
            if not resp:
                break

            if is_empty_reviews_page(resp.text):
                consecutive_empty_pages += 1
                if consecutive_empty_pages >= max_empty_pages:
                    break
                else:
                    page += 1
                    continue
            else:
                consecutive_empty_pages = 0

            reviews = self.reviews_extractor.extract_reviews_from_html(resp.text, attraction_name, language)
            if not reviews:
                consecutive_empty_pages += 1
                if consecutive_empty_pages >= max_empty_pages:
                    break
            else:
                consecutive_empty_pages = 0
                all_reviews.extend(reviews)
                if max_reviews and len(all_reviews) >= max_reviews:
                    all_reviews = all_reviews[:max_reviews]
                    break

            page += 1
            await asyncio.sleep(random.uniform(3.0, 6.0))

        return all_reviews

    # Scraping de reseñas para una región
    async def _scrape_reviews_for_region_async(self, region_attractions: List[Dict],
                                               max_reviews_per_attraction: int = 50) -> int:
        import gc
        await self._ensure_client()

        total_reviews_extracted = 0

        async def _process_one(idx: int, attraction: Dict):
            nonlocal total_reviews_extracted
            async with self._sem:
                name = attraction.get('attraction_name', f"Atracción {idx+1}")
                region_name = attraction.get('region', '')
                url = attraction.get('url')

                if not url:
                    return

                if self.data_manager and self.data_manager.has_reviews_for_url(url):
                    already = self.data_manager.get_reviews_count_by_url(url)
                    logger.info(f"{name}: ya procesada con {already} reseñas, omitiendo")
                    return

                try:
                    reviews = await self._extract_reviews_from_attraction_async(
                        url, name, region_name, max_reviews_per_attraction
                    )

                    if self.data_manager:
                        self.data_manager.update_attraction_final_reviews(
                            region_name, name, url, reviews
                        )

                    if reviews:
                        total_reviews_extracted += len(reviews)
                except Exception as e:
                    logger.error(f"Error extrayendo reseñas para {name}: {str(e)}")
                finally:
                    if "reviews" in attraction:
                        del attraction["reviews"]
                    gc.collect()
                    await asyncio.sleep(random.uniform(0.4, 0.9))

        tasks = [asyncio.create_task(_process_one(i, att)) for i, att in enumerate(region_attractions)]
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

        return total_reviews_extracted

    def scrape_reviews_for_region(self, region_attractions: List[Dict],
                                  max_reviews_per_attraction: int = 50) -> int:
        return run_async(self._scrape_reviews_for_region_async(region_attractions, max_reviews_per_attraction))

    # Cierre
    def close(self):
        """Cierra el cliente HTTP de forma segura"""
        self._is_closed = True
        
        async def _close_client():
            if self._client:
                try:
                    await self._client.aclose()
                except Exception as e:
                    logger.debug(f"Error cerrando cliente: {e}")
                finally:
                    self._client = None

        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.create_task(_close_client())
            else:
                loop.run_until_complete(_close_client())
        except RuntimeError:
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                loop.run_until_complete(_close_client())
                loop.close()
            except Exception as e:
                logger.debug(f"Error en cierre final: {e}")
        except Exception as e:
            logger.debug(f"Error general en cierre: {e}")
