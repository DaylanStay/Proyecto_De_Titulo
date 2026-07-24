import logging
from utils import load_regions

logger = logging.getLogger(__name__)

class MenuInterface:
    """Gestiona la visualización de menús interactivos y la entrada del usuario"""
    
    def __init__(self, data_manager):
        self.data_manager = data_manager
        self.regions = load_regions()
    
    def display_main_menu(self):
        """Muestra el menú principal para la selección de región"""
        print("\n" + "="*60)
        print("SCRAPER DE ATRACCIONES DE PERU - TRIPADVISOR")
        print("="*60)
        print(f"Datos consolidados actuales: {self.data_manager.get_attractions_count()} atracciones y {self.data_manager.get_reviews_count()} reseñas")
        print("\nSelecciona una región:")
        print("-" * 40)
        
        for i, region in enumerate(self.regions, 1):
            scraped_count = len(self.data_manager.get_region_attractions(region['nombre']))
            reviews_count = self.data_manager.get_reviews_count(region['nombre'])
            
            status_parts = []
            if scraped_count > 0:
                status_parts.append(f"{scraped_count} atracciones")
            if reviews_count > 0:
                status_parts.append(f"{reviews_count} reseñas")
            
            status = f"({', '.join(status_parts)})" if status_parts else "(sin datos)"
            print(f"{i:2d}. {region['nombre']} {status}")
        
        print(f"{len(self.regions) + 1:2d}. Scrapear TODAS las regiones (solo atracciones)")
        print(f"{len(self.regions) + 2:2d}. Ver estadísticas de datos consolidados")
        print(f"{len(self.regions) + 3:2d}. Exportar datos consolidados")
        print(f"{len(self.regions) + 4:2d}. Realizar análisis cuantitativo")
        print(" 0. Salir")
        print("-" * 40)

    def display_region_menu(self, region_name):
        """Muestra el menú para una región específica"""
        region_attractions = self.data_manager.get_region_attractions(region_name)
        reviews_count = self.data_manager.get_reviews_count(region_name)
        
        print(f"\n" + "="*50)
        print(f"REGION: {region_name}")
        print("="*50)
        print(f"Atracciones: {len(region_attractions)}")
        print(f"Reseñas: {reviews_count}")
        print("\n¿Qué deseas hacer?")
        print("-" * 30)
        print("1. Extraer atracciones")
        print("2. Extraer reseñas" + (" (disponible)" if region_attractions else " (primero extrae atracciones)"))
        print("4. Eliminar todas las reseñas de la región") 
        print("5. Volver al menú principal")                  
        print("-" * 30)

    def show_statistics(self):
        """Muestra estadísticas de los datos consolidados"""
        stats = self.data_manager.get_statistics()
        
        if not stats:
            print("\nNo hay datos consolidados disponibles.")
            return
        
        print("\n" + "="*50)
        print("ESTADISTICAS DE DATOS CONSOLIDADOS")
        print("="*50)
        
        print(f"Total de atracciones: {stats['total_attractions']}")
        print(f"Total de reseñas: {stats['total_reviews']}")
        
        print(f"\nPor región:")
        for region, count in sorted(stats['regions'].items()):
            print(f"  - {region}: {count} atracciones")
        
        print(f"\nPor tipo de lugar:")
        for place_type, count in sorted(stats['place_types'].items(), key=lambda x: x[1], reverse=True):
            print(f"  - {place_type}: {count} atracciones")
        
        if stats['ratings']['with_rating'] > 0:
            print(f"\nRatings:")
            print(f"  - Promedio: {stats['ratings']['average']:.2f}")
            print(f"  - Atracciones con rating: {stats['ratings']['with_rating']}")
            print(f"  - Sin rating: {stats['ratings']['without_rating']}")
    
    def export_consolidated_data(self):
        """Exporta los datos consolidados a diferentes formatos"""
        if self.data_manager.get_attractions_count() == 0:
            print("\nNo hay datos consolidados para exportar.")
            return
        
        if self.data_manager.export_to_formats():
            print(f"Excel: peru_attractions_consolidated.xlsx")
            print(f"\nExportados {self.data_manager.get_attractions_count()} atracciones en 3 formatos.")
        else:
            print("\nError exportando datos.")
    
    def get_user_input(self, prompt):
        """Obtiene la entrada del usuario con manejo de errores"""
        try:
            return input(prompt).strip()
        except KeyboardInterrupt:
            print("\n\nOperación cancelada por el usuario.")
            return None
    
    def get_confirmation(self, message):
        """Solicita confirmación sí/no al usuario"""
        confirm = self.get_user_input(f"{message} (s/n): ")
        return confirm and confirm.lower() in ['s', 'si', 'y', 'yes']
    
    def get_max_reviews_input(self):
        """Solicita al usuario el máximo de reseñas por atracción"""
        max_reviews = self.get_user_input("¿Máximo de reseñas por atracción? (Enter para ilimitado): ")
        try:
            return int(max_reviews) if max_reviews else None
        except ValueError:
            return None
