"""
Funciones utilitarias para el scraper de TripAdvisor
"""
import json
import os
import logging
import random
import asyncio
import time
from config import COMPANION_TYPE_MAPPING, MONTH_MAPPING, FILES

logger = logging.getLogger(__name__)

BASE_URL = "https://www.tripadvisor.com"

HEADERS = {
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'Accept-Encoding': 'gzip, deflate, br',
    'Accept-Language': 'en-US,en;q=0.9,es;q=0.8',
    'Cache-Control': 'no-cache',
    'Connection': 'keep-alive',
    'Pragma': 'no-cache',
    'Sec-Fetch-Dest': 'document',
    'Sec-Fetch-Mode': 'navigate',
    'Sec-Fetch-Site': 'none',
    'Sec-Fetch-User': '?1',
    'Upgrade-Insecure-Requests': '1',
}

def get_headers(referer=None):
    """Genera encabezados HTTP realistas con rotación de user agents"""
    user_agents = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0',
        'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36 Edg/121.0.0.0'
    ]
    
    accept_languages = [
        'en-US,en;q=0.9,es;q=0.8',
        'en-US,en;q=0.9',
        'en-GB,en-US;q=0.9,es;q=0.8',
        'en-US,en;q=0.8,es;q=0.7',
        'en,es;q=0.9',
        'en-US,en;q=0.9,es-ES;q=0.8,es;q=0.7',
        'en-GB,en-US;q=0.9,en;q=0.8'
    ]
    
    headers = {
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Encoding': 'gzip, deflate, br',
        'Accept-Language': random.choice(accept_languages),
        'Cache-Control': 'no-cache',
        'Connection': 'keep-alive',
        'Pragma': 'no-cache',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none' if not referer else 'same-origin',
        'Sec-Fetch-User': '?1',
        'Upgrade-Insecure-Requests': '1',
        'User-Agent': random.choice(user_agents),
        'DNT': '1',
        'Sec-CH-UA': '"Not_A Brand";v="8", "Chromium";v="121", "Google Chrome";v="121"',
        'Sec-CH-UA-Mobile': '?0',
        'Sec-CH-UA-Platform': random.choice(['"Windows"', '"macOS"', '"Linux"'])
    }
    
    if referer:
        headers['Referer'] = referer
    
    if random.random() < 0.6:
        headers['Viewport-Width'] = str(random.choice([1920, 1366, 1440, 1536, 1280, 1680, 2560]))
        headers['Device-Memory'] = str(random.choice([4, 8, 16, 32]))
        headers['Sec-CH-Viewport-Width'] = headers['Viewport-Width']
    
    if random.random() < 0.2:
        headers['Downlink'] = str(random.choice([1.5, 2.0, 10.0, 25.0]))
        headers['ECT'] = random.choice(['3g', '4g'])
    
    return headers

async def smart_sleep(current_page=1, base_delay=None):
    """Gestiona retrasos adaptativos entre requests según el número de página"""
    if base_delay is None:
        base_delay = random.uniform(0.8, 2.5)
    
    if current_page <= 3:
        page_multiplier = 1.0
    elif current_page <= 10:
        page_multiplier = 1.0 + (current_page - 3) * 0.15
    else:
        page_multiplier = 2.0 + (current_page - 10) * 0.1
    
    if random.random() < 0.15:
        jitter = random.uniform(2.0, 4.0)
    elif random.random() < 0.3:
        jitter = random.uniform(0.3, 0.7)
    else:
        jitter = random.uniform(0.8, 1.5)
    
    delay = base_delay * page_multiplier * jitter
    
    delay = min(delay, 8.0)
    
    logger.debug(f"Esperando {delay:.2f}s antes del siguiente request (página {current_page})")
    await asyncio.sleep(delay)

def load_regions():
    """Carga las regiones desde el archivo JSON de configuración"""
    try:
        with open(FILES['regions'], 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        logger.error("No se encontró el archivo regions.json")
        return []

def load_consolidated_data(file_path):
    """Carga los datos consolidados desde el archivo especificado"""
    if os.path.exists(file_path):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            logger.info(f"Cargadas {len(data)} atracciones desde archivo consolidado")
            return data
        except Exception as e:
            logger.error(f"Error al cargar datos consolidados: {str(e)}")
            return []
    return []

def save_consolidated_data(data, file_path):
    """Guarda los datos consolidados en el archivo especificado"""
    logger.info(f"Guardando {len(data)} atracciones en: {file_path}")
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        if os.path.exists(file_path):
            file_size = os.path.getsize(file_path)
            logger.info(f"Guardadas {len(data)} atracciones correctamente (tamaño: {file_size} bytes)")
        else:
            logger.error(f"El archivo {file_path} no fue creado correctamente")
            
    except Exception as e:
        logger.error(f"Error al guardar datos consolidados en {file_path}: {str(e)}")
        raise

def convert_url_to_spanish(url):
    """Convierte una URL de TripAdvisor .com a .cl para contenido en español"""
    return url.replace('tripadvisor.com', 'tripadvisor.cl')

def convert_url_to_english(url):
    """Convierte una URL de TripAdvisor .cl a .com para contenido en inglés"""
    return url.replace('tripadvisor.cl', 'tripadvisor.com')

def normalize_companion_type(companion_type):
    """Normaliza el tipo de acompañante de español a inglés"""
    if not companion_type:
        return ''
    
    companion_lower = companion_type.lower().strip()
    return COMPANION_TYPE_MAPPING.get(companion_lower, companion_type)

def normalize_date(date_str):
    """Normaliza fechas al formato DD/MM/AAAA desde español o inglés"""
    if not date_str:
        return ''
    
    date_lower = date_str.lower().strip()
    
    for spanish_month, english_month in MONTH_MAPPING.items():
        if spanish_month in date_lower:
            date_lower = date_lower.replace(spanish_month, english_month.lower())
    
    import re
    from datetime import datetime
    
    # Patrón: "4 De Jul De 2025" -> "04/07/2025"
    pattern1 = r'(\d{1,2})\s+de\s+([a-z]{3,})\s+de\s+(\d{4})'
    match1 = re.search(pattern1, date_lower)
    if match1:
        day = int(match1.group(1))
        month_name = match1.group(2)
        year = int(match1.group(3))
        
        month_map = {
            'jan': 1, 'january': 1, 'enero': 1,
            'feb': 2, 'february': 2, 'febrero': 2,
            'mar': 3, 'march': 3, 'marzo': 3,
            'apr': 4, 'april': 4, 'abril': 4,
            'may': 5, 'mayo': 5,
            'jun': 6, 'june': 6, 'junio': 6,
            'jul': 7, 'july': 7, 'julio': 7,
            'aug': 8, 'august': 8, 'agosto': 8,
            'sep': 9, 'september': 9, 'septiembre': 9,
            'oct': 10, 'october': 10, 'octubre': 10,
            'nov': 11, 'november': 11, 'noviembre': 11,
            'dec': 12, 'december': 12, 'diciembre': 12
        }
        
        month_num = month_map.get(month_name, 1)
        return f"{day:02d}/{month_num:02d}/{year}"
    
    # Patrón: "Jul 29, 2014" -> "29/07/2014"
    pattern2 = r'([a-z]{3,})\s+(\d{1,2}),?\s+(\d{4})'
    match2 = re.search(pattern2, date_lower)
    if match2:
        month_name = match2.group(1)
        day = int(match2.group(2))
        year = int(match2.group(3))
        
        month_map = {
            'jan': 1, 'january': 1, 'enero': 1,
            'feb': 2, 'february': 2, 'febrero': 2,
            'mar': 3, 'march': 3, 'marzo': 3,
            'apr': 4, 'april': 4, 'abril': 4,
            'may': 5, 'mayo': 5,
            'jun': 6, 'june': 6, 'junio': 6,
            'jul': 7, 'july': 7, 'julio': 7,
            'aug': 8, 'august': 8, 'agosto': 8,
            'sep': 9, 'september': 9, 'septiembre': 9,
            'oct': 10, 'october': 10, 'octubre': 10,
            'nov': 11, 'november': 11, 'noviembre': 11,
            'dec': 12, 'december': 12, 'diciembre': 12
        }
        
        month_num = month_map.get(month_name, 1)
        return f"{day:02d}/{month_num:02d}/{year}"
    
    # Patrón: "Jul De 2025" -> "01/07/2025"
    pattern3 = r'([a-z]{3,})\s+de\s+(\d{4})'
    match3 = re.search(pattern3, date_lower)
    if match3:
        month_name = match3.group(1)
        year = int(match3.group(2))
        
        month_map = {
            'jan': 1, 'january': 1, 'enero': 1,
            'feb': 2, 'february': 2, 'febrero': 2,
            'mar': 3, 'march': 3, 'marzo': 3,
            'apr': 4, 'april': 4, 'abril': 4,
            'may': 5, 'mayo': 5,
            'jun': 6, 'june': 6, 'junio': 6,
            'jul': 7, 'july': 7, 'julio': 7,
            'aug': 8, 'august': 8, 'agosto': 8,
            'sep': 9, 'september': 9, 'septiembre': 9,
            'oct': 10, 'october': 10, 'octubre': 10,
            'nov': 11, 'november': 11, 'noviembre': 11,
            'dec': 12, 'december': 12, 'diciembre': 12
        }
        
        month_num = month_map.get(month_name, 1)
        return f"01/{month_num:02d}/{year}"
    
    # Patrón: "Jul 2014" -> "01/07/2014"
    pattern4 = r'([a-z]{3,})\s+(\d{4})'
    match4 = re.search(pattern4, date_lower)
    if match4:
        month_name = match4.group(1)
        year = int(match4.group(2))
        
        month_map = {
            'jan': 1, 'january': 1,
            'feb': 2, 'february': 2,
            'mar': 3, 'march': 3,
            'apr': 4, 'april': 4,
            'may': 5,
            'jun': 6, 'june': 6,
            'jul': 7, 'july': 7,
            'aug': 8, 'august': 8,
            'sep': 9, 'september': 9,
            'oct': 10, 'october': 10,
            'nov': 11, 'november': 11,
            'dec': 12, 'december': 12
        }
        
        month_num = month_map.get(month_name, 1)
        return f"01/{month_num:02d}/{year}"
    
    return date_str

def detect_language_from_url(url):
    """Detecta el idioma basándose en el dominio de la URL"""
    if 'tripadvisor.cl' in url:
        return 'Spanish'
    elif 'tripadvisor.com' in url:
        return 'English'
    else:
        return 'Unknown'

def get_next_page_url(current_url, page_number):
    """Genera la URL de la siguiente página modificando el parámetro de offset"""
    offset = page_number * 30
    if f"oa{offset-30}" in current_url:
        return current_url.replace(f"oa{offset-30}", f"oa{offset}")
    elif "oa0" in current_url:
        return current_url.replace("oa0", f"oa{offset}")
    else:
        if "?" in current_url:
            return f"{current_url}&oa{offset}"
        else:
            return f"{current_url}?oa{offset}"

def is_empty_reviews_page(html_content):
    """Verifica si la página indica que no hay reseñas disponibles"""
    empty_indicators = [
        "No results found",
        "Try removing a filter",
        "changing your search", 
        "clear all to read reviews",
        "No hay resultados",
        "Intenta quitar un filtro",
        "cambiar tu búsqueda",
        "No se encontró ningún resultado",
        "Prueba eliminar un filtro",
        "modificar tu búsqueda",
        "eliminar todo para leer opiniones"
    ]
    
    html_lower = html_content.lower()
    return any(indicator.lower() in html_lower for indicator in empty_indicators)

def remove_duplicate_reviews(reviews):
    """Elimina reseñas duplicadas, priorizando contenido en español"""
    seen_reviews = {}
    unique_reviews = []
    
    for review in reviews:
        review_text = review.get('review_text', '')[:100]
        username = review.get('username', '')
        date = review.get('date', '')
        language = review.get('language', 'English')
        
        review_signature = (
            username.lower().strip(),
            review_text.lower().strip(),
            date.lower().strip()
        )
        
        if (review_signature not in seen_reviews or 
            (language == 'Spanish' and seen_reviews[review_signature]['language'] == 'English')):
            seen_reviews[review_signature] = review
        else:
            logger.debug(f"Reseña duplicada encontrada para el usuario: {username}")
    
    seen_usernames = set()
    for review in seen_reviews.values():
        username = review.get('username', '').lower().strip()
        if username and username not in seen_usernames:
            seen_usernames.add(username)
            unique_reviews.append(review)
        else:
            logger.debug(f"Usuario duplicado encontrado: {review.get('username', '')}")
    
    return unique_reviews
