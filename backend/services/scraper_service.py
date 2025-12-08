from typing import List, Dict, Optional
from scrapers import CearaScraper, EspiritoSantoScraper, SaoPauloScraper
from scrapers.pncp_client import PNCPClient
from scrapers.comprasnet_client import ComprasNetClient
import logging
import asyncio

logger = logging.getLogger(__name__)

class ScraperService:
    """
    Serviço de agregação de scrapers
    
    Implementa busca hierárquica:
    1. PNCP (nacional - estadual/municipal)
    2. ComprasNet/SIASG (federal)
    3. Scrapers estaduais (CE, ES, SP)
    """
    def __init__(self):
        # Scrapers estaduais
        self.scrapers = {
            'CE': CearaScraper(),
            'ES': EspiritoSantoScraper(),
            'SP': SaoPauloScraper()
        }
        
        # Agregadores nacionais (PRIORIDADE)
        self.pncp_client = PNCPClient()
        self.comprasnet_client = ComprasNetClient()
    
    async def buscar_medicamento(self, medicamento: str, estados: List[str] = None, incluir_pncp: bool = True) -> List[Dict]:
        """Busca medicamento em um ou mais estados + PNCP"""
        resultados = []
        
        # PRIORIDADE 1: Buscar no PNCP (dados nacionais)
        if incluir_pncp:
            try:
                logger.info(f"Buscando {medicamento} no PNCP")
                # Executar em thread separada para não bloquear
                loop = asyncio.get_event_loop()
                dados_pncp = await loop.run_in_executor(None, self.pncp_client.buscar_licitacoes_futuras, medicamento)
                resultados.extend(dados_pncp)
                logger.info(f"PNCP retornou {len(dados_pncp)} resultados")
            except Exception as e:
                logger.error(f"Erro ao buscar no PNCP: {str(e)}")
        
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
    
    async def buscar_apenas_pncp(self, medicamento: str = None) -> List[Dict]:
        """Busca apenas no PNCP"""
        try:
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, self.pncp_client.buscar_licitacoes_futuras, medicamento)
        except Exception as e:
            logger.error(f"Erro ao buscar no PNCP: {str(e)}")
            return []
