from typing import List, Dict
from scrapers import CearaScraper, EspiritoSantoScraper, SaoPauloScraper
import logging

logger = logging.getLogger(__name__)

class ScraperService:
    def __init__(self):
        self.scrapers = {
            'CE': CearaScraper(),
            'ES': EspiritoSantoScraper(),
            'SP': SaoPauloScraper()
        }
    
    async def buscar_medicamento(self, medicamento: str, estados: List[str] = None) -> List[Dict]:
        """Busca medicamento em um ou mais estados"""
        resultados = []
        
        # Se não especificou estados, buscar nos 3 com scraping real
        if not estados:
            estados = ['CE', 'ES', 'SP']
        
        for estado in estados:
            if estado in self.scrapers:
                try:
                    logger.info(f"Buscando {medicamento} em {estado}")
                    dados = await self.scrapers[estado].scrape(medicamento)
                    resultados.extend(dados)
                except Exception as e:
                    logger.error(f"Erro ao buscar em {estado}: {str(e)}")
        
        return resultados
    
    async def refresh_estado(self, estado: str, medicamento: str) -> List[Dict]:
        """Força refresh de um estado específico"""
        if estado in self.scrapers:
            return await self.scrapers[estado].scrape(medicamento)
        return []
