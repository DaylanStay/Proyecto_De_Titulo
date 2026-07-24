import logging
from config import LOGGING_CONFIG
from scraper import TripAdvisorScraper
from data_manager import DataManager
from menu_interface import MenuInterface
import quantitative_analyzer 

logging.basicConfig(**LOGGING_CONFIG)
logger = logging.getLogger(__name__)

class InteractiveTripAdvisorScraper:
    """Coordina los componentes principales del scraper interactivo"""
    
    def __init__(self):
        self.data_manager = DataManager()
        self.scraper = TripAdvisorScraper(self.data_manager)
        self.menu = MenuInterface(self.data_manager)
        self.sentiment_analyzer = None 
        
    def run_interactive_menu(self):
        """Ejecuta el menú interactivo principal"""
        try:
            while True:
                self.menu.display_main_menu()
                
                choice = self.menu.get_user_input("\nIngresa tu opción: ")
                if choice is None:
                    break
                
                try:
                    choice_num = int(choice)
                    
                    if choice_num == 0:
                        print("\nCerrando aplicación...")
                        break
                    
                    elif 1 <= choice_num <= len(self.menu.regions):
                        self._handle_region_menu(choice_num - 1)
                    
                    elif choice_num == len(self.menu.regions) + 1:
                        self._handle_scrape_all_regions()
                    
                    elif choice_num == len(self.menu.regions) + 2:
                        self.menu.show_statistics()
                    
                    elif choice_num == len(self.menu.regions) + 3:
                        self.menu.export_consolidated_data()
                    
                    elif choice_num == len(self.menu.regions) + 4:
                        self._handle_quantitative_analysis()
                    
                    else:
                        print("Opción inválida. Intenta de nuevo.")
                        
                except ValueError:
                    print("Por favor ingresa un número válido.")
                except KeyboardInterrupt:
                    print("\n\nOperación cancelada por el usuario.")
                    print("Los datos recopilados se han guardado automáticamente.")
                    break
                except Exception as e:
                    print(f"Error inesperado: {str(e)}")
                    logger.error(f"Error inesperado: {str(e)}")
        
        finally:
            self.cleanup()
    
    def _handle_region_menu(self, region_index):
        """Maneja las operaciones del menú de una región específica"""
        selected_region = self.menu.regions[region_index]
        
        while True:
            self.menu.display_region_menu(selected_region['nombre'])
            
            region_choice = self.menu.get_user_input("\nIngresa tu opción: ")
            if region_choice is None:
                break
            
            try:
                if region_choice == '1':
                    self._handle_extract_attractions(selected_region)
                
                elif region_choice == '2':
                    self._handle_extract_reviews(selected_region)
                
                elif region_choice == '3':
                    self._handle_region_sentiment_analysis(selected_region)
                
                elif region_choice == '4': 
                    confirm = self.menu.get_confirmation(
                        f"¿Seguro que deseas eliminar TODAS las reseñas de {selected_region['nombre']}?"
                    )
                    if confirm:
                        self.data_manager.clear_region_reviews(selected_region['nombre'])
                
                elif region_choice == '5':
                    break 
                
                else:
                    print("Opción inválida. Intenta de nuevo.")
                    
            except ValueError:
                print("Por favor ingresa un número válido.")
            except KeyboardInterrupt:
                print("\n\nOperación cancelada por el usuario.")
                break
    
    def _handle_extract_attractions(self, region):
        """Maneja la extracción de atracciones para una región"""
        print(f"\nIniciando scraping de atracciones: {region['nombre']}")
        print("MODO ILIMITADO: Se extraerán TODAS las atracciones disponibles")
        
        if self.menu.get_confirmation("¿Continuar?"):
            try:
                attractions = self.scraper.scrape_region_unlimited(
                    region['nombre'], 
                    region['url']
                )
                
                if attractions:
                    print(f"\nProceso completado: {len(attractions)} atracciones de {region['nombre']}")
                    print(f"Total consolidado: {self.data_manager.get_attractions_count()} atracciones")
                else:
                    print(f"\nNo se encontraron atracciones en {region['nombre']}")
                    
            except Exception as e:
                logger.error(f"Error al hacer scraping de atracciones para {region['nombre']}: {str(e)}")
                print(f"Error durante el scraping: {str(e)}")

    def _handle_extract_reviews(self, region):
        """Maneja la extracción de reseñas para una región"""
        region_attractions = self.data_manager.get_region_attractions(region['nombre'])
        
        if not region_attractions:
            print(f"\nNo hay atracciones para {region['nombre']}. Primero extrae las atracciones.")
            return

        pending_attractions = [
            a for a in region_attractions
            if not self.data_manager.has_reviews_for_url(a.get("url"))
        ]
        
        if not pending_attractions:
            print(f"\nTodas las atracciones de {region['nombre']} ya tienen reseñas guardadas")
            return
        
        print(f"\nIniciando extracción de reseñas: {region['nombre']}")
        print(f"Se extraerán reseñas de {len(pending_attractions)} atracciones pendientes")

        max_reviews = self.menu.get_max_reviews_input()
        max_reviews_text = str(max_reviews) if max_reviews else "ilimitado"
        
        if self.menu.get_confirmation(f"¿Continuar con máximo {max_reviews_text} reseñas por atracción?"):
            try:
                total_reviews = self.scraper.scrape_reviews_for_region(
                    pending_attractions, 
                    max_reviews
                )
                
                self.data_manager.save_consolidated_data()
                
                print(f"\nExtracción completada: {total_reviews} reseñas nuevas")
                
            except Exception as e:
                logger.error(f"Error al hacer scraping de reseñas para {region['nombre']}: {str(e)}")
                print(f"Error durante la extracción de reseñas: {str(e)}")
    
    def _handle_scrape_all_regions(self):
        """Maneja el scraping de todas las regiones (solo atracciones)"""
        print("\nIniciando scraping de TODAS las regiones (solo atracciones)")
        print("ADVERTENCIA: Esto puede tomar varias horas")
        
        if not self.menu.get_confirmation("¿Continuar?"):
            return
        
        success_count = 0
        total_attractions = 0
        
        for i, region in enumerate(self.menu.regions, 1):
            print(f"\nProcesando región {i}/{len(self.menu.regions)}: {region['nombre']}")
            
            try:
                attractions = self.scraper.scrape_region_unlimited(
                    region['nombre'], 
                    region['url']
                )
                
                if attractions:
                    success_count += 1
                    total_attractions += len(attractions)
                    print(f"{region['nombre']}: {len(attractions)} atracciones")
                else:
                    print(f"{region['nombre']}: No se encontraron atracciones")
                
            except Exception as e:
                logger.error(f"Error al hacer scraping en {region['nombre']}: {str(e)}")
                print(f"Error en {region['nombre']}: {str(e)}")
                continue
        
        print(f"\nProceso completo:")
        print(f"Regiones procesadas exitosamente: {success_count}/{len(self.menu.regions)}")
        print(f"Total de atracciones: {total_attractions}")

    def _handle_quantitative_analysis(self):
        """Ejecuta el análisis cuantitativo de los datos consolidados"""
        print("\nEjecutando análisis cuantitativo...")
        print("Esto puede tardar unos momentos...")
        
        if self.data_manager.get_attractions_count() == 0:
            print("\nNo hay datos consolidados para analizar.")
            print("Por favor, primero escrapea algunas regiones.")
            return
        
        try:
            quantitative_analyzer.run_analysis()
            
            print("\nAnálisis completado exitosamente.")
            print("Reporte guardado en: quantitative_analysis_report.md")
            
        except FileNotFoundError:
            print(f"\nError: No se encontró el archivo de datos ('consolidated_data.json').")
            print("Asegúrate de haber escrapeado y guardado datos primero.")
        except Exception as e:
            logger.error(f"Error durante el análisis cuantitativo: {e}")
            print(f"\nOcurrió un error inesperado durante el análisis: {e}")
    
    def cleanup(self):
        """Limpia los recursos utilizados"""
        try:
            self.scraper.close()
            logger.info("Aplicación cerrada correctamente")
        except Exception as e:
            logger.error(f"Error durante la limpieza: {str(e)}")

def main():
    """Punto de entrada principal de la aplicación"""
    print("="*60)
    print("SCRAPER DE ATRACCIONES DE TRIPADVISOR PERU")
    print("="*60)
    print("Iniciando aplicación...")
    
    try:
        app = InteractiveTripAdvisorScraper()
        app.run_interactive_menu()
    except KeyboardInterrupt:
        print("\n\nAplicación interrumpida por el usuario.")
    except Exception as e:
        logger.error(f"Error fatal: {str(e)}")
        print(f"Error fatal: {str(e)}")
    finally:
        print("\nCerrando aplicación...")

if __name__ == "__main__":
    main()
