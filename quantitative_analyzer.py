import pandas as pd
import numpy as np
import json
import logging
from scipy.stats import linregress, skew, kurtosis
from collections import Counter
import re

logger = logging.getLogger(__name__)

# Funciones helper para formateo Markdown
def format_title(text, level=1):
    """Formatea un título de markdown"""
    return f"\n{'#' * level} {text}\n"

def format_table(df, title=""):
    """Convierte un DataFrame a tabla markdown"""
    if df.empty:
        return f"\n**{title}**\n\nNo hay datos disponibles.\n"
    
    table_md = f"\n**{title}**\n\n" if title else "\n"
    table_md += df.to_markdown(index=True) + "\n"
    return table_md

def format_text(text, bold=False, italic=False):
    """Formatea texto simple"""
    if bold:
        text = f"**{text}**"
    if italic:
        text = f"*{text}*"
    return text + "\n"

def format_list(items):
    """Formatea una lista a markdown"""
    return "\n".join([f"- {item}" for item in items]) + "\n"

def format_code(text):
    """Formatea un bloque de código"""
    return f"\n```\n{text}\n```\n"

# Funciones de análisis
def get_descriptive_stats(series, name):
    """Calcula estadísticas descriptivas para una serie"""
    if series.empty or series.isnull().all():
        return pd.DataFrame(columns=[name])
        
    stats = {
        'Media': series.mean(),
        'Mediana': series.median(),
        'Moda': series.mode().iloc[0] if not series.mode().empty else np.nan,
        'Mínimo': series.min(),
        'Máximo': series.max(),
        'Rango': series.max() - series.min(),
        'Varianza': series.var(),
        'Desv. Estándar': series.std(),
        'Q1 (Percentil 25)': series.quantile(0.25),
        'Q2 (Percentil 50)': series.quantile(0.50),
        'Q3 (Percentil 75)': series.quantile(0.75),
        'IQR (Rango Intercuartil)': series.quantile(0.75) - series.quantile(0.25),
        'Asimetría (Skewness)': series.skew(),
        'Curtosis (Kurtosis)': series.kurtosis()
    }
    return pd.DataFrame.from_dict(stats, orient='index', columns=[name])

def get_percentage_dist(series, title):
    """Calcula la distribución de porcentajes"""
    if series.empty or series.isnull().all():
        return pd.DataFrame(columns=['Porcentaje'])
        
    dist = series.value_counts(normalize=True).mul(100).round(2)
    df = pd.DataFrame(dist)
    df.columns = ['Porcentaje (%)']
    df.index.name = title
    return df

def is_peruvian(location):
    """Estima si una ubicación es peruana"""
    if not isinstance(location, str):
        return False
    location_lower = location.lower()
    
    peruvian_cities = [
        'lima', 'cusco', 'arequipa', 'trujillo', 'chiclayo', 
        'piura', 'iquitos', 'huancayo', 'tacna', 'pucallpa',
        'cajamarca', 'ayacucho', 'puno', 'tarapoto'
    ]
    
    if location_lower.endswith(', peru'):
        return True
    
    for city in peruvian_cities:
        if city in location_lower.split(','):
            return True
            
    return False

def run_analysis(data_file='consolidated_data.json'):
    """Ejecuta el análisis cuantitativo completo y genera un reporte markdown"""
    logger.info("Iniciando análisis cuantitativo...")
    
    try:
        logger.info(f"Cargando datos desde {data_file}...")
        with open(data_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if not data:
            logger.warning("El archivo de datos está vacío")
            return

        attractions_list = []
        reviews_list = []
        
        for attr in data:
            attr_copy = attr.copy()
            reviews = attr_copy.pop('reviews', [])
            attractions_list.append(attr_copy)
            
            for review in reviews:
                review_copy = review.copy()
                review_copy['attraction_name'] = attr.get('attraction_name')
                review_copy['region'] = attr.get('region')
                review_copy['place_type'] = attr.get('place_type')
                review_copy['attraction_rating'] = attr.get('rating')
                reviews_list.append(review_copy)

        df_attractions = pd.DataFrame(attractions_list)
        df_reviews = pd.DataFrame(reviews_list)
        
        logger.info(f"Datos cargados: {len(df_attractions)} atracciones, {len(df_reviews)} reseñas")

        numeric_cols_attr = ['rating', 'reviews_count', 'position']
        for col in numeric_cols_attr:
            if col in df_attractions.columns:
                df_attractions[col] = pd.to_numeric(df_attractions[col], errors='coerce')

        numeric_cols_review = ['rating', 'contributions']
        for col in numeric_cols_review:
            if col in df_reviews.columns:
                df_reviews[col] = pd.to_numeric(df_reviews[col], errors='coerce')

        if 'rating' in df_reviews.columns:
            df_reviews = df_reviews.rename(columns={'rating': 'review_rating'})

        date_cols = ['visit_date', 'written_date']
        for col in date_cols:
            if col in df_reviews.columns:
                df_reviews[col] = pd.to_datetime(df_reviews[col], errors='coerce', dayfirst=True)
        
        report_lines = [format_title("Reporte de Análisis Cuantitativo - Atracciones de Perú")]
        report_lines.append(format_text(f"Total de Atracciones Analizadas: {len(df_attractions)}"))
        report_lines.append(format_text(f"Total de Reseñas Analizadas: {len(df_reviews)}"))

        report_lines.append(format_title("1. Estadística Descriptiva Básica", 2))
        
        stats_attr_rating = get_descriptive_stats(df_attractions['rating'].dropna(), 'Rating de Atracción')
        stats_attr_reviews = get_descriptive_stats(df_attractions['reviews_count'].dropna(), 'Conteo de Reseñas')
        stats_rev_rating = get_descriptive_stats(df_reviews['review_rating'].dropna(), 'Rating de Reseña')
        stats_rev_contrib = get_descriptive_stats(df_reviews['contributions'].dropna(), 'Contribuciones de Usuario')
        
        df_stats = pd.concat([stats_attr_rating, stats_attr_reviews, stats_rev_rating, stats_rev_contrib], axis=1)
        report_lines.append(format_table(df_stats, "Estadísticas de Variables Numéricas"))

        report_lines.append(format_title("2. Análisis de Ratings por Región", 2))
        
        avg_rating_region = df_attractions.groupby('region')['rating'].mean().round(2).sort_values(ascending=False)
        df_avg_rating = pd.DataFrame(avg_rating_region)
        df_avg_rating.columns = ['Rating Promedio']
        report_lines.append(format_table(df_avg_rating, "Rating Promedio de Atracciones por Región"))

        report_lines.append(format_title("3. Análisis por Categoría", 2))

        report_lines.append(format_table(get_percentage_dist(df_attractions['place_type'], 'Tipo de Lugar'), "Distribución de 'place_type' (General)"))
        df_place_region = df_attractions.groupby('region')['place_type'].value_counts(normalize=True).mul(100).round(2)
        report_lines.append(format_table(df_place_region.to_frame(), "Distribución de 'place_type' (por Región)"))

        df_rating_place = df_attractions.groupby('place_type')['rating'].mean().round(2).sort_values(ascending=False)
        report_lines.append(format_table(df_rating_place.to_frame(), "Rating Promedio por 'place_type' (General)"))
        df_rating_place_region = df_attractions.groupby(['region', 'place_type'])['rating'].mean().round(2)
        report_lines.append(format_table(df_rating_place_region.to_frame(), "Rating Promedio por 'place_type' (por Región)"))

        report_lines.append(format_table(get_percentage_dist(df_reviews['language'], 'Idioma'), "Distribución de Idioma de Reseña (General)"))
        df_lang_region = df_reviews.groupby('region')['language'].value_counts(normalize=True).mul(100).round(2)
        report_lines.append(format_table(df_lang_region.to_frame(), "Distribución de Idioma de Reseña (por Región)"))
        
        report_lines.append(format_table(get_percentage_dist(df_reviews['companion_type'], 'Tipo de Acompañante'), "Distribución de 'companion_type' (General)"))
        df_comp_region = df_reviews.groupby('region')['companion_type'].value_counts(normalize=True).mul(100).round(2)
        report_lines.append(format_table(df_comp_region.to_frame(), "Distribución de 'companion_type' (por Región)"))

        report_lines.append(format_title("4. Análisis Temporal", 2))
        
        df_reviews_temporal = df_reviews.dropna(subset=['written_date', 'visit_date']).copy()
        
        if not df_reviews_temporal.empty:
            df_reviews_temporal['written_year_month'] = df_reviews_temporal['written_date'].dt.to_period('M')
            reviews_time_count = df_reviews_temporal.groupby('written_year_month').size()
            report_lines.append(format_table(reviews_time_count.to_frame('Nº Reseñas'), "Conteo de Reseñas por Mes/Año"))
            
            df_reviews_temporal['written_month'] = df_reviews_temporal['written_date'].dt.month
            rating_trend_month = df_reviews_temporal.groupby('written_month')['review_rating'].mean().round(2)
            report_lines.append(format_table(rating_trend_month.to_frame('Rating Promedio'), "Tendencia del Rating Promedio por Mes (General)"))
            
            rating_trend_region = df_reviews_temporal.groupby(['region', 'written_month'])['review_rating'].mean().round(2)
            report_lines.append(format_table(rating_trend_region.to_frame('Rating Promedio'), "Tendencia del Rating Promedio por Mes (por Región)"))
            
            df_reviews_temporal['review_delay_days'] = (df_reviews_temporal['written_date'] - df_reviews_temporal['visit_date']).dt.days
            valid_delays = df_reviews_temporal[
                (df_reviews_temporal['review_delay_days'] >= 0) & 
                (df_reviews_temporal['review_delay_days'] < 3650)
            ]['review_delay_days']
            
            avg_delay = valid_delays.mean()
            report_lines.append(format_text(f"Retraso promedio entre visita y escritura: {avg_delay:.2f} días"))
            
            seasonality = df_reviews_temporal['written_month'].value_counts().sort_index()
            seasonality.index.name = "Mes"
            report_lines.append(format_table(seasonality.to_frame('Nº Reseñas'), "Estacionalidad (Meses con más reseñas)"))
            
            df_reviews_temporal['written_year'] = df_reviews_temporal['written_date'].dt.year
            rating_over_time = df_reviews_temporal.groupby('written_year')['review_rating'].mean().round(2)
            report_lines.append(format_table(rating_over_time.to_frame('Rating Promedio'), "Rating Promedio por Año"))
        else:
            report_lines.append(format_text("No hay suficientes datos de fecha para análisis temporal"))

        report_lines.append(format_title("5. Comparaciones y Correlaciones", 2))
        
        corr_attr = df_attractions[['rating', 'reviews_count']].corr()
        report_lines.append(format_table(corr_attr, "Matriz de Correlación (Atracciones: Rating vs. Conteo Reseñas)"))
        
        df_reviews_corr = df_reviews.copy()
        if 'visit_date' in df_reviews_corr.columns:
            df_reviews_corr['visit_year'] = df_reviews_corr['visit_date'].dt.year
        
        corr_cols = ['review_rating', 'contributions', 'visit_year']
        corr_cols = [col for col in corr_cols if col in df_reviews_corr.columns]
        
        corr_reviews = df_reviews_corr[corr_cols].corr()
        report_lines.append(format_table(corr_reviews, "Matriz de Correlación (Reseñas: Rating, Contribuciones, Año Visita)"))

        report_lines.append(format_text("Regresiones Lineales:", bold=True))
        
        def run_linregress(x, y, x_name, y_name):
            try:
                clean_data = pd.DataFrame({'x': x, 'y': y}).dropna()
                if len(clean_data) < 2:
                    return f"No hay suficientes datos para regresión entre {y_name} y {x_name}"
                
                res = linregress(clean_data['x'], clean_data['y'])
                return (
                    f"Regresión: {y_name} ~ {x_name}\n"
                    f"  - Pendiente: {res.slope:.4f}\n"
                    f"  - Intercepto: {res.intercept:.4f}\n"
                    f"  - R-value: {res.rvalue:.4f}\n"
                    f"  - R-squared: {res.rvalue**2:.4f}\n"
                    f"  - P-value: {res.pvalue:.4g}\n"
                    f"  - Error estándar: {res.stderr:.4f}"
                )
            except Exception as e:
                return f"Error en regresión {y_name} ~ {x_name}: {e}"

        reg1 = run_linregress(df_attractions['reviews_count'], df_attractions['rating'], 'reviews_count', 'rating')
        reg2 = run_linregress(df_reviews['contributions'], df_reviews['review_rating'], 'contributions', 'review_rating')
        if 'visit_year' in df_reviews_corr.columns:
            reg3 = run_linregress(df_reviews_corr['visit_year'], df_reviews_corr['review_rating'], 'visit_year', 'review_rating')
        else:
            reg3 = "No se pudo calcular regresión con 'visit_year'"

        report_lines.append(format_code(f"{reg1}\n\n{reg2}\n\n{reg3}"))
        
        report_lines.append(format_title("6. Análisis Geográfico y Adicional", 2))
        
        top_locations = df_reviews['location'].value_counts(normalize=True).mul(100).round(2).head(20)
        report_lines.append(format_table(top_locations.to_frame('Porcentaje (%)'), "Top 20 Ubicaciones de Usuarios"))

        crosstab_comp_place = pd.crosstab(df_reviews['companion_type'], df_reviews['place_type'], normalize='index').mul(100).round(1)
        report_lines.append(format_table(crosstab_comp_place, "Relación 'companion_type' vs 'place_type'"))

        df_reviews['is_peruvian'] = df_reviews['location'].apply(is_peruvian)
        geo_dist = df_reviews['is_peruvian'].value_counts()
        geo_dist.index = geo_dist.index.map({True: 'Peruano (Estimado)', False: 'Extranjero (Estimado)'})
        geo_dist_pct = geo_dist / geo_dist.sum() * 100
        
        report_lines.append(format_table(geo_dist_pct.to_frame('Porcentaje (%)'), "Distribución de Reseñas: Peruano vs. Extranjero (Estimado)"))
        report_lines.append(format_text("Nota: La estimación se basa en ubicaciones que terminan en ', Peru' o contienen ciudades peruanas comunes", italic=True))

        report_content = "\n".join(report_lines)
        report_filename = "quantitative_analysis_report.md"
        
        with open(report_filename, 'w', encoding='utf-8') as f:
            f.write(report_content)
            
        logger.info(f"Reporte generado correctamente: {report_filename}")

    except FileNotFoundError:
        logger.error(f"No se encontró el archivo de datos: {data_file}")
        print(f"\nNo se encontró el archivo de datos: {data_file}")
    except Exception as e:
        logger.error(f"Error durante el análisis: {e}", exc_info=True)
        print(f"\nError durante el análisis: {e}")

if __name__ == "__main__":
    run_analysis()
