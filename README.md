# Scraper y Analizador de Turismo - TripAdvisor Perú

Un proyecto de investigación para la extracción, consolidación y análisis cuantitativo de datos turísticos de TripAdvisor, enfocado específicamente en las regiones de Perú.

## Características

- **Scraping Asíncrono**: Implementación de alto rendimiento usando `httpx` y `asyncio` para la recolección veloz de datos.
- **Gestión Inteligente de Peticiones**: Sistema de *retries*, *backoff* exponencial y rotación de *User-Agents* para minimizar bloqueos (403/429).
- [cite_start]**Extracción Bilingüe**: Capacidad para detectar y extraer reseñas tanto en español como en inglés, unificando duplicados.
- **Análisis Cuantitativo**: Módulo integrado para generar estadísticas descriptivas, correlaciones, regresiones lineales y detección de tópicos en comentarios.
- **Persistencia de Datos**: Sistema de guardado incremental en JSON consolidado para evitar pérdida de datos.
- **Exportación Flexible**: Generación de reportes finales en Excel (.xlsx) y CSV organizados por región.

## Tecnologías

- **Python 3.10+**
- **Httpx** - Cliente HTTP asíncrono moderno.
- [cite_start]**BeautifulSoup4** - Parsing y extracción de HTML.
- **Pandas & NumPy** - Manipulación y análisis de datos.
- **SciPy** - Cálculos estadísticos avanzados y regresiones.
- **XlsxWriter** - Exportación de reportes a Excel con formato.
- **Fake-UserAgent** - Rotación de identidades de navegador.

## Instalación

### 1. Descargar el proyecto

### 2. Crear entorno virtual
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/macOS
python3 -m venv venv
source venv/bin/activate
```

### Instalar dependencias
```bash
pip install -r requirements.txt
```

Nota: Asegúrate de que el archivo regions.json exista en el directorio raíz con la configuración de las regiones a analizar.

## Uso

Para ejecutar la aplicación el punto de entrada es el archivo main.py, que inicia la interfaz de menú interactivo en consola:
```bash
python main.py
```

## Flujo de trabajo principal

- **Selección de Región** - Elige una región cargada desde regions.json.
- **Extracción de Atracciones** - Selecciona la opción para escanear todas las atracciones disponibles en la región.
- **Extracción de Reseñas** - Descarga los comentarios para las atracciones capturadas.
- **Análisis Cuantitativo** - Ejecuta la opción del menú para generar el reporte estadístico.
- **Exportación** - Genera archivos en la carpeta /data (peru_attractions_consolidated.xlsx y CSVs individuales).

## Estructura del proyecto
```bash
tripadvisor-scraper/
├── src/
├── main.py                  # Orquestador principal y bucle del menú
├── scraper.py               # Lógica de scraping asíncrono y manejo de clientes
├── extractors.py            # Clases para parseo de HTML (Atracciones y Reseñas) 
├── quantitative_analyzer.py # Módulo de análisis estadístico
├── data_manager.py          # Gestión de I/O, deduplicación y exportación
├── menu_interface.py        # Interfaz de línea de comandos (CLI)
├── utils.py                 # Utilidades, headers y normalización de datos 
├── config.py                # Configuración global (Delays, User-Agents, Constantes) 
├── requirements.txt         # Lista de dependencias
├── regions.json             # Entrada de datos: regiones y URLs base
└── data/                    # Salida de datos (JSON consolidado, Excel, CSV)
```

## Capacidades de Análisis
El script de análisis cuantitativo genera información sobre:

- Estadísticas: Medias, medianas, desviación estándar de ratings y conteos.
- Correlaciones: Relación entre número de reseñas vs. rating, o contribuciones vs. rating.
- Análisis Temporal: Tendencias de visitas por mes y año.
- Minería de Tópicos: Detección de palabras clave (e.g., "Seguridad", "Precio", "Naturaleza") en los comentarios.
- Geografía: Estimación de proporción de turistas locales vs. extranjeros.

## Limitaciones

- El código se proporciona "tal cual" sin garantías.
- El autores no se responsabilizan por bloqueos de IP o acciones legales derivadas del uso indebido.
- Debido a las modificaciones constantes de la seguridad del sitio TripAdvisor, es posible que la extracción deje de funcionar y requiera una actualización de los selectores utilizados para la extracción de atracciones y reseñas.
- Al momento de generar un reporte cuantitativo, este puede tomar más de 20 minutos, debido al tamaño del archivo a trabajar.
- Un uso constante genera bloqueos, a tal punto de quedar inutilizable.

## Autor
- Dylan Estay