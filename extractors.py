import re
import logging
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from config import PLACE_TYPE_KEYWORDS
from utils import normalize_companion_type, normalize_date

logger = logging.getLogger(__name__)

class AttractionsExtractor:
    """Extrae datos de atracciones desde páginas HTML de TripAdvisor"""
    
    @staticmethod
    def extract_attractions_from_html(html_content, base_url):
        """Extrae atracciones desde el contenido HTML"""
        soup = BeautifulSoup(html_content, 'html.parser')
        attractions = []
        
        main_selectors = [
            'div[data-automation="cardWrapper"]',
            'div[class*="listItem"]',
            'div[class*="attraction"]',
            'article',
            'div[class*="card"]'
        ]
        
        attraction_elements = []
        for selector in main_selectors:
            elements = soup.select(selector)
            if elements:
                logger.info(f"Encontrados {len(elements)} elementos con el selector: {selector}")
                for element in elements:
                    if AttractionsExtractor._is_attraction_element(element):
                        attraction_elements.append(element)
                break
        
        logger.info(f"Total de elementos válidos de atracción: {len(attraction_elements)}")
        
        for i, element in enumerate(attraction_elements):
            try:
                attraction_data = AttractionsExtractor._extract_attraction_data(element, base_url, i+1)
                if attraction_data and attraction_data['attraction_name']:
                    attractions.append(attraction_data)
                    logger.info(f"Extraído: {attraction_data['attraction_name']}")
            except Exception as e:
                logger.error(f"Error al extraer datos del elemento {i+1}: {str(e)}")
        
        return attractions
    
    @staticmethod
    def _is_attraction_element(element):
        """Verifica si el elemento contiene datos de atracción"""
        indicators = [
            element.select_one('a[href*="/Attraction_Review"]'),
            element.select_one('a[href*="/Activity_Review"]'),
            element.select_one('[class*="title"]'),
            element.select_one('h1, h2, h3, h4'),
            element.select_one('[class*="rating"]'),
            element.select_one('[class*="review"]')
        ]
        return any(indicators)
    
    @staticmethod
    def _extract_attraction_data(element, base_url, position):
        """Extrae los datos de un elemento de atracción individual"""
        attraction = {
            'attraction_name': '',
            'url': '',
            'reviews': [],
            'position': position,
            'place_type': '',
            'rating': 0.0,
            'reviews_count': 0
        }
        
        AttractionsExtractor._extract_name_and_url(element, attraction, base_url)
        
        if attraction['attraction_name']:
            position_match = re.match(r'^(\d+)\.(.+)', attraction['attraction_name'])
            if position_match:
                attraction['position'] = int(position_match.group(1))
                attraction['attraction_name'] = position_match.group(2).strip()
        
        AttractionsExtractor._extract_rating(element, attraction)
        AttractionsExtractor._extract_reviews_count(element, attraction)
        AttractionsExtractor._extract_place_type(element, attraction)
        
        return attraction if attraction['attraction_name'] else None
    
    @staticmethod
    def _extract_name_and_url(element, attraction, base_url):
        """Extrae el nombre y la URL de la atracción"""
        name_selectors = [
            'a[href*="/Attraction_Review"]',
            'a[href*="/Activity_Review"]', 
            'a[href*="/Restaurant_Review"]',
            'h3 a', 'h2 a', 'h1 a',
            '[data-automation="cardWrapper"] a',
            'a[class*="title"]',
            'a'
        ]
        
        for selector in name_selectors:
            name_elements = element.select(selector)
            
            for name_element in name_elements:
                name_candidates = [
                    name_element.get_text(strip=True),
                    name_element.get('title', '').strip(),
                    name_element.get('aria-label', '').strip()
                ]
                
                for name_text in name_candidates:
                    if name_text and len(name_text) > 2 and len(name_text) < 200:
                        if any(c.isalpha() for c in name_text):
                            attraction['attraction_name'] = name_text
                            href = name_element.get('href', '')
                            if href:
                                attraction['url'] = urljoin(base_url, href)
                            break
                
                if attraction['attraction_name']:
                    break
            
            if attraction['attraction_name']:
                break
    
    @staticmethod
    def _extract_rating(element, attraction):
        """Extrae la calificación de la atracción"""
        rating_selectors = [
            'div[data-automation="bubbleRatingValue"] span',
            'div[data-automation="bubbleRatingValue"]',
            '[data-automation="bubbleRatingValue"] span',
            '[data-automation="bubbleRatingValue"]',
        ]
        
        for selector in rating_selectors:
            rating_elements = element.select(selector)
            
            for rating_element in rating_elements:
                rating_text = rating_element.get_text(strip=True)
                if rating_text:
                    try:
                        rating_value = float(rating_text)
                        if 0 <= rating_value <= 5:
                            attraction['rating'] = rating_value
                            break
                    except ValueError:
                        pass
            
            if attraction['rating'] > 0:
                break
    
    @staticmethod
    def _extract_reviews_count(element, attraction):
        """Extrae la cantidad de reseñas de la atracción"""
        reviews_count_selectors = [
            'div[data-automation="bubbleReviewCount"] span',
            'div[data-automation="bubbleReviewCount"]',
            '[data-automation="bubbleReviewCount"] span',
            '[data-automation="bubbleReviewCount"]',
        ]
        
        for selector in reviews_count_selectors:
            review_elements = element.select(selector)
            
            for review_element in review_elements:
                review_text = review_element.get_text(strip=True)
                if review_text:
                    clean_text = review_text.replace('(', '').replace(')', '').replace(',', '').strip()
                    
                    try:
                        if clean_text.isdigit():
                            count = int(clean_text)
                            if 1 <= count <= 100000:
                                attraction['reviews_count'] = count
                                break
                    except ValueError:
                        pass
                    
                    review_patterns = [
                        r'(\d{1,3}(?:[,\.]\d{3})*)',
                        r'(\d+)',
                    ]
                    
                    for pattern in review_patterns:
                        review_match = re.search(pattern, clean_text)
                        if review_match:
                            count_str = review_match.group(1).replace(',', '').replace('.', '')
                            try:
                                count = int(count_str)
                                if 1 <= count <= 100000:
                                    attraction['reviews_count'] = count
                                    break
                            except ValueError:
                                continue
                    
                    if attraction['reviews_count'] > 0:
                        break
            
            if attraction['reviews_count'] > 0:
                break
    
    @staticmethod
    def _extract_place_type(element, attraction):
        """Extrae el tipo de lugar de la atracción"""
        place_type_selectors = [
            'span[class*="biGQs"] span',
            'span[class*="avBIb"]',
            '[class*="category"]',
            'span'
        ]
        
        for selector in place_type_selectors:
            type_elements = element.select(selector)
            for type_element in type_elements:
                type_text = type_element.get_text(strip=True).lower()
                if type_text and len(type_text) < 100:
                    for keyword, place_type in PLACE_TYPE_KEYWORDS.items():
                        if keyword in type_text:
                            attraction['place_type'] = place_type
                            break
                if attraction['place_type']:
                    break
            if attraction['place_type']:
                break
        
        if not attraction['place_type'] and attraction['attraction_name']:
            name_lower = attraction['attraction_name'].lower()
            for keyword, place_type in PLACE_TYPE_KEYWORDS.items():
                if keyword in name_lower:
                    attraction['place_type'] = place_type
                    break
        
        if not attraction['place_type']:
            attraction['place_type'] = 'Atracción'


class ReviewsExtractor:
    """Extrae datos de reseñas desde páginas HTML de TripAdvisor"""
    
    def __init__(self):
        self.region_review_counters = {}
    
    def extract_reviews_from_html(self, html_content, attraction_name, language='English'):
        """Extrae reseñas desde el contenido HTML con detección de idioma"""
        soup = BeautifulSoup(html_content, 'html.parser')
        reviews = []
        
        review_selectors = [
            'div[data-automation="reviewCard"]',
            'div[class*="review-container"]',
            'div[class*="reviewSelector"]',
            'div[class*="Hlmiy"]',
            'div[class*="YibKl"]',
            'article[data-automation]',
            'div[class*="review"][class*="card"]',
            'div[class*="reviewCard"]',
            'div[class*="Review"]',
            'div[data-test-target="reviews-tab"]'
        ]
        
        review_elements = []
        for selector in review_selectors:
            elements = soup.select(selector)
            if elements:
                logger.info(f"Encontrados {len(elements)} elementos potenciales de reseña con: {selector}")
                for element in elements:
                    if self._is_review_element(element):
                        review_elements.append(element)
                if review_elements:
                    break
        
        logger.info(f"Total de elementos válidos de reseña: {len(review_elements)}")
        
        for i, element in enumerate(review_elements):
            try:
                attraction_key = f"{attraction_name}_{language}"
                if attraction_key not in self.region_review_counters:
                    self.region_review_counters[attraction_key] = 0
                self.region_review_counters[attraction_key] += 1
                
                review_data = self._extract_review_data(element, attraction_name, self.region_review_counters[attraction_key], language)
                if review_data and review_data['username']:
                    reviews.append(review_data)
                    logger.info(f"Extraída reseña en {language} de: {review_data['username']}")
            except Exception as e:
                logger.error(f"Error al extraer reseña del elemento {i+1}: {str(e)}")
        
        return reviews
    
    def _is_review_element(self, element):
        """Verifica si el elemento contiene datos de reseña"""
        indicators = [
            element.select_one('a.BMQDV._F.Gv.wSSLS.SwZTJ.FGwzt.ukgoS'),
            element.select_one('div[class*="biGQs"]'),
            element.select_one('svg[data-automation="bubbleRatingImage"]'),
            element.select_one('span[class*="ui_bubble_rating"]'),
            element.select_one('div[class*="JguWG"]'),
            element.select_one('span[class*="teHYY"]'),
            element.select_one('[data-automation="reviewCard"]')
        ]
        return any(indicators)
    
    def _extract_review_data(self, element, attraction_name, position, language='English'):
        """Extrae los datos de un elemento de reseña individual"""
        review = {
            'review_id': f"{attraction_name.replace(' ', '_').replace('/', '_')}_{language}_{position}",
            'username': '',
            'rating': 0.0,
            'title': '',
            'review_text': '',
            'location': '',
            'contributions': 0,
            'visit_date': '',
            'written_date': '',
            'companion_type': '',
            'language': language
        }
        
        self._extract_username(element, review)
        self._extract_rating(element, review)
        self._extract_title(element, review)
        self._extract_review_text(element, review)
        self._extract_location(element, review)
        self._extract_visit_info(element, review)
        self._extract_written_date(element, review)
        self._extract_contributions(element, review, language)
        
        self._apply_default_values(review)
        
        return review if review['username'] else None
    
    def _apply_default_values(self, review):
        """Aplica valores por defecto a campos vacíos"""
        fields_to_check = ['title', 'review_text', 'location', 'visit_date', 'written_date', 'companion_type']
        
        for field in fields_to_check:
            if not review[field] or review[field] == '' or review[field] == 0:
                review[field] = 'NO APLICA'
        
        if review['contributions'] == 0:
            review['contributions'] = 'NO APLICA'
    
    def _extract_username(self, element, review):
        """Extrae el nombre de usuario del elemento de reseña"""
        username_selectors = [
            'a.BMQDV._F.Gv.wSSLS.SwZTJ.FGwzt.ukgoS',
            'a[class*="BMQDV"][class*="ukgoS"]',
            'span.biGQs._P.ezezH a',
            'div.QIHsu a',
            'a[class*="BMQDV"]',
            'a[class*="username"]',
            'div[class*="memberOverlayLink"] a',
            'span[class*="info_text"] a',
            'div[class*="member"] a'
        ]
        
        for selector in username_selectors:
            username_element = element.select_one(selector)
            if username_element:
                username = username_element.get_text(strip=True)
                if username and len(username) > 1:
                    review['username'] = username
                    break
    
    def _extract_rating(self, element, review):
        """Extrae la calificación del elemento de reseña"""
        rating_selectors = [
            'svg[data-automation="bubbleRatingImage"] title',
            'svg.evwcZ title',
            'svg[aria-labelledby] title',
            'svg[class*="bubble"] title',
            'span[class*="ui_bubble_rating bubble_"]',
            'div[class*="rating"] svg title',
            'span[class*="rating"] title',
            'div[data-automation*="rating"] title'
        ]
        
        for selector in rating_selectors:
            rating_element = element.select_one(selector)
            if rating_element:
                title_text = rating_element.get_text(strip=True)
                if ('of 5 bubbles' in title_text or 'bubble' in title_text.lower() or 
                    'de 5 burbujas' in title_text or 'burbuja' in title_text.lower() or
                    'de 5 círculos' in title_text or 'círculo' in title_text.lower()):
                    
                    rating_patterns = [
                        r'(\d+(?:\.\d+)?)\s*of\s*5',
                        r'(\d+(?:\.\d+)?)\s*de\s*5'
                    ]
                    
                    for pattern in rating_patterns:
                        rating_match = re.search(pattern, title_text)
                        if rating_match:
                            try:
                                rating_value = float(rating_match.group(1))
                                if 0 <= rating_value <= 5:
                                    review['rating'] = rating_value
                                    break
                            except ValueError:
                                pass
                    
                    if review['rating'] > 0:
                        break
    
    def _extract_title(self, element, review):
        """Extrae el título del elemento de reseña"""
        title_selectors = [
            'h3.biGQs._P.SewaP.qWPrE.ncFvv.ezezH a span.yCeTE',
            'h3 a span.yCeTE',
            'span.yCeTE',
            'h3 span',
            'div[class*="JguWG"] span',
            'div[class*="reviewTitle"] span',
            'h3[class*="title"] span',
            'div[class*="title"] a span',
            'h3', 'h4'
        ]
        
        for selector in title_selectors:
            title_element = element.select_one(selector)
            if title_element:
                title = title_element.get_text(strip=True)
                if title and len(title) > 3 and len(title) < 200:
                    review['title'] = title
                    break
    
    def _extract_review_text(self, element, review):
        """Extrae el texto de la reseña del elemento"""
        text_selectors = [
            'div.biGQs._P.VImYz.AWdfh span.JguWG span.yCeTE',
            'span.JguWG span.yCeTE',
            'div.fIrGe._T.bgMZj span.JguWG span.yCeTE',
            'span.yCeTE',
            'div[class*="biGQs"][class*="VImYz"] span',
            'div[class*="fIrGe"] span',
            'div[class*="biGQs"] span',
            'div[class*="reviewText"] span',
            'div[class*="entry"] span',
            'div[class*="partial_entry"] span',
            'p[class*="partial_entry"]'
        ]
        
        for selector in text_selectors:
            text_elements = element.select(selector)
            for text_element in text_elements:
                text = text_element.get_text(strip=True)
                if text and len(text) > 20 and len(text) < 5000:
                    metadata_keywords = ['contributions', 'helpful votes', 'wrote a review', 'contribuciones', 'votos útiles', 'escribió una reseña', 'aportes']
                    if not any(word in text.lower() for word in metadata_keywords):
                        if text != review['title']:
                            review['review_text'] = text
                            break
            if review['review_text']:
                break
    
    def _extract_location(self, element, review):
        """Extrae la ubicación del elemento de reseña"""
        location_selectors = [
            'div.vYLts div.biGQs._P.navcl span',
            'div.QIHsu div.biGQs._P.navcl span',
            'div.vYLts:first-child div.biGQs._P.navcl span',
            'div.vYLts div.biGQs._P.navcl',
            'span[class*="location"]',
            'div[class*="userLoc"] span'
        ]
        
        for selector in location_selectors:
            location_elements = element.select(selector)
            for location_element in location_elements:
                location = location_element.get_text(strip=True)
                if (location and 
                    len(location) > 2 and 
                    len(location) < 100 and
                    'contributions' not in location.lower() and
                    'contribuciones' not in location.lower() and
                    'aportes' not in location.lower() and
                    'this review is the subjective opinion' not in location.lower() and
                    'esta reseña es la opinión subjetiva' not in location.lower() and
                    'tripadvisor' not in location.lower() and
                    not re.match(r'^\d+\s+contribution', location) and
                    not re.match(r'^\d+\s+aporte', location) and
                    not location.lower().startswith('written') and
                    not location.lower().startswith('escrito') and
                    (',' in location or any(word in location.lower() for word in ['usa', 'uk', 'canada', 'australia', 'peru', 'chile', 'argentina', 'brazil', 'mexico', 'spain', 'france', 'germany', 'italy']))):
                    review['location'] = location
                    break
            if review['location']:
                break
    
    def _extract_visit_info(self, element, review):
        """Extrae la fecha de visita y el tipo de acompañante"""
        rpec_element = element.select_one('div.RpeCd')
        if rpec_element:
            rpec_text = rpec_element.get_text(strip=True)
            
            visit_patterns = [
                r'^([A-Za-z]{3,}\s+(?:de\s+)?\d{4})\s*•\s*(.+)',
                r'^([A-Za-z]{3,}\s+(?:de\s+)?\d{4})\s*-\s*(.+)',
                r'^([A-Za-z]{3,}\s+(?:de\s+)?\d{4})\s+(.+)'
            ]
            
            for pattern in visit_patterns:
                visit_match = re.match(pattern, rpec_text)
                if visit_match:
                    raw_date = visit_match.group(1)
                    companion = visit_match.group(2).strip()
                    
                    review['visit_date'] = normalize_date(raw_date)
                    review['companion_type'] = normalize_companion_type(companion)
                    break
            
            if not review['visit_date']:
                date_patterns = [
                    r'^([A-Za-z]{3,}\s+(?:de\s+)?\d{4})',
                    r'^([A-Za-z]+\s+\d{4})'
                ]
                
                for pattern in date_patterns:
                    date_match = re.match(pattern, rpec_text)
                    if date_match:
                        raw_date = date_match.group(1)
                        review['visit_date'] = normalize_date(raw_date)
                        break
    
    def _extract_written_date(self, element, review):
        """Extrae la fecha de escritura del elemento de reseña"""
        written_date_elements = element.select('div.TreSq div.biGQs._P.VImYz.ncFvv.navcl')
        for date_element in written_date_elements:
            date_text = date_element.get_text(strip=True)
            
            written_patterns = [
                r'^Written\s+([A-Za-z]+ \d+,?\s+\d{4})',
                r'^Escrita el\s+(\d+\s+de\s+[A-Za-z]+\s+de\s+\d{4})',
                r'^Escrito el\s+(\d+\s+de\s+[A-Za-z]+\s+de\s+\d{4})',
                r'^Escrita\s+([A-Za-z]+ \d+,?\s+\d{4})',
                r'^Escrito\s+([A-Za-z]+ \d+,?\s+\d{4})'
            ]
            
            for pattern in written_patterns:
                written_match = re.match(pattern, date_text)
                if written_match:
                    raw_written_date = written_match.group(1)
                    review['written_date'] = normalize_date(raw_written_date)
                    break
            
            if review['written_date']:
                break
    
    def _extract_contributions(self, element, review, language):
        """Extrae la cantidad de aportes o contribuciones del usuario"""
        
        specific_selectors = [
            'div.vYLts div.biGQs._P.navcl span',
            'div.QIHsu div.biGQs._P.navcl span', 
            'div[class*="userInfo"] span',
            'div[class*="memberInfo"] span',
            'span:-soup-contains("contribution")',
            'span:-soup-contains("aporte")',
            'span:-soup-contains("contribucion")'
        ]
        
        if language == 'Spanish':
            contrib_patterns = [
                r'(\d+)\s+aportes?\b',
                r'(\d+)\s+contribuciones?\b',
                r'(\d+)\s+votos?\s+útiles?\b'
            ]
        else:
            contrib_patterns = [
                r'(\d+)\s+contributions?\b',
                r'(\d+)\s+helpful\s+votes?\b'
            ]
        
        for selector in specific_selectors:
            try:
                contrib_elements = element.select(selector)
                for contrib_element in contrib_elements:
                    contrib_text = contrib_element.get_text(strip=True)
                    
                    if len(contrib_text) > 50:
                        continue
                        
                    exclude_words = ['review', 'reseña', 'opinion', 'experience', 'visit', 'recommend']
                    if any(word in contrib_text.lower() for word in exclude_words):
                        continue
                    
                    for pattern in contrib_patterns:
                        match = re.search(pattern, contrib_text, re.IGNORECASE)
                        if match:
                            try:
                                contrib_count = int(match.group(1))
                                if 0 <= contrib_count <= 50000:
                                    review['contributions'] = contrib_count
                                    return
                            except ValueError:
                                continue
            except Exception:
                continue
        
        user_info_sections = []
        
        user_selectors = ['div.vYLts', 'div.QIHsu', 'div[class*="userInfo"]', 'div[class*="memberInfo"]']
        for selector in user_selectors:
            sections = element.select(selector)
            for section in sections:
                section_text = section.get_text(strip=True)
                if len(section_text) < 200:
                    user_info_sections.append(section_text)
        
        for section_text in user_info_sections:
            for pattern in contrib_patterns:
                match = re.search(pattern, section_text, re.IGNORECASE)
                if match:
                    try:
                        contrib_count = int(match.group(1))
                        if 0 <= contrib_count <= 50000:
                            review['contributions'] = contrib_count
                            return
                    except ValueError:
                        continue
