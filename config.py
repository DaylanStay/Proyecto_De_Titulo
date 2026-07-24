import logging

# Configuración de la aplicación
LOGGING_CONFIG = {
    'level': logging.INFO,
    'format': '%(asctime)s - %(levelname)s - %(message)s'
}

REQUEST_CONFIG = {
    'max_requests_per_session': 3,  
    'max_retries': 30,  
    'timeout': 90,
    'base_delay_range': (15, 30), 
    'error_delay_range': (45, 90),  
    'consecutive_403_delay_range': (30, 60), 
    'heavy_403_delay_range': (90, 180), 
    'max_consecutive_403': 2,
    'session_restart_delay_range': (120, 240),
    'proxy_rotation_threshold': 2,
    'exponential_backoff_base': 2.0, 
    'max_backoff_delay': 600 
}

# Configuración de scraping
SCRAPING_CONFIG = {
    'max_reviews_per_attraction': None,
    'max_empty_pages': 1,
    'reviews_per_page': 10,
    'attractions_per_page': 30,
    'auto_save_attractions_threshold': 30,
    'auto_save_reviews_threshold': 10
}

# Rutas de archivos
FILES = {
    'regions': 'regions.json',
    'consolidated_data': 'consolidated_data.json',
    'csv_export': 'peru_attractions_consolidated.csv',
    'excel_export': 'peru_attractions_consolidated.xlsx'
}

HEADERS_CONFIG = {
    'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'accept_encoding': 'gzip, deflate, br, zstd',  
    'connection': 'keep-alive',
    'upgrade_insecure_requests': '1',
    'sec_fetch_dest': 'document',
    'sec_fetch_mode': 'navigate',
    'sec_fetch_site': 'none',
    'sec_fetch_user': '?1',
    'cache_control': 'max-age=0',
    'dnt': '1',  
    'pragma': 'no-cache', 
    'accept_languages': [
        'en-US,en;q=0.9,es;q=0.8',
        'en-GB,en;q=0.9,es;q=0.8,fr;q=0.7',
        'en-US,en;q=0.8,es;q=0.7,fr;q=0.6',
        'en,es;q=0.9,fr;q=0.8',
        'en-US,en;q=0.9',
        'en-GB,en;q=0.8,es;q=0.7',
        'en;q=0.9,es;q=0.8,de;q=0.7'
    ],
    'user_agents': [
        # Chrome en Windows
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
        # Chrome en macOS
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        # Safari en macOS
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15',
        # Firefox en Windows
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
        # Edge en Windows
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36 Edg/121.0.0.0',
        # Chrome en Linux
        'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36'
    ],
    'referers': [
        'https://www.google.com/',
        'https://www.google.com/search?q=tripadvisor',
        'https://www.bing.com/',
        'https://duckduckgo.com/',
        'https://www.tripadvisor.com/',
        'https://www.tripadvisor.com/Tourism',
        'https://www.tripadvisor.com/Attractions',
        'https://search.yahoo.com/',
        ''
    ],
    'viewport_widths': [1920, 1366, 1440, 1536, 1280, 1600, 2560],
    'device_memory_options': [4, 8, 16, 32],
    'hardware_concurrency_options': [4, 8, 12, 16],
    'screen_resolutions': [
        '1920x1080', '1366x768', '1440x900', '1536x864', 
        '1280x720', '1600x900', '2560x1440'
    ]
}

# Mapeo de idiomas
COMPANION_TYPE_MAPPING = {
    # Español a inglés
    'familia': 'Family',
    'amigos': 'Friends', 
    'pareja': 'Couple',
    'solo': 'Solo',
    'negocio': 'Business',
    'negocios': 'Business',
    'trabajo': 'Business',
    'parejas': 'Couple',
    'familias': 'Family',
    'en familia': 'Family',
    'con amigos': 'Friends',
    'en pareja': 'Couple',
    'viaje de negocios': 'Business',
    # Inglés
    'family': 'Family',
    'friends': 'Friends',
    'couple': 'Couple',
    'solo': 'Solo',
    'business': 'Business',
    'couples': 'Couple',
    'families': 'Family'
}

MONTH_MAPPING = {
    # Español a inglés
    'ene': 'Jan', 'enero': 'Jan',
    'feb': 'Feb', 'febrero': 'Feb',
    'mar': 'Mar', 'marzo': 'Mar',
    'abr': 'Apr', 'abril': 'Apr',
    'may': 'May', 'mayo': 'May',
    'jun': 'Jun', 'junio': 'Jun',
    'jul': 'Jul', 'julio': 'Jul',
    'ago': 'Aug', 'agosto': 'Aug',
    'sep': 'Sep', 'septiembre': 'Sep',
    'oct': 'Oct', 'octubre': 'Oct',
    'nov': 'Nov', 'noviembre': 'Nov',
    'dic': 'Dec', 'diciembre': 'Dec',
    # Inglés
    'jan': 'Jan', 'january': 'Jan',
    'feb': 'Feb', 'february': 'Feb',
    'mar': 'Mar', 'march': 'Mar',
    'apr': 'Apr', 'april': 'Apr',
    'may': 'May',
    'jun': 'Jun', 'june': 'Jun',
    'jul': 'Jul', 'july': 'Jul',
    'aug': 'Aug', 'august': 'Aug',
    'sep': 'Sep', 'september': 'Sep',
    'oct': 'Oct', 'october': 'Oct',
    'nov': 'Nov', 'november': 'Nov',
    'dec': 'Dec', 'december': 'Dec'
}

PLACE_TYPE_KEYWORDS = {
    'points of interest': 'Point of Interest',
    'landmarks': 'Point of Interest', 
    'punto de interés': 'Point of Interest',
    'puntos de interés': 'Point of Interest',
    'museo': 'Museum',
    'museum': 'Museum', 
    'parque': 'Park',
    'park': 'Park',
    'iglesia': 'Church',
    'church': 'Church',
    'cathedral': 'Cathedral',
    'catedral': 'Cathedral',
    'plaza': 'Square',
    'mercado': 'Market',
    'market': 'Market',
    'teatro': 'Theater',
    'theater': 'Theater',
    'playa': 'Beach',
    'beach': 'Beach',
    'centro': 'Center',
    'center': 'Center',
    'barrio': 'Neighborhood',
    'neighborhood': 'Neighborhood',
    'ruinas': 'Ruins',
    'ruins': 'Ruins',
    'huaca': 'Archaeological Site',
    'archaeological': 'Archaeological Site',
    'sitio arqueológico': 'Archaeological Site',
    'basilica': 'Basilica',
    'basílica': 'Basilica',
    'convento': 'Convent',
    'convent': 'Convent',
    'palacio': 'Palace',
    'palace': 'Palace'
}
