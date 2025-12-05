from abc import ABC, abstractmethod
from typing import List, Dict
import time
import random
from bs4 import BeautifulSoup
import requests
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class BaseScraper(ABC):
    def __init__(self, estado: str):
        self.estado = estado
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
    
    def _delay(self, min_seconds: float = 1.0, max_seconds: float = 3.0):
        """Rate limiting com delay aleatório"""
        time.sleep(random.uniform(min_seconds, max_seconds))
    
    def _extract_tags(self, text: str) -> List[str]:
        """Extrai tags baseado em palavras-chave"""
        text_lower = text.lower()
        tags = []
        
        # Alto custo
        if any(keyword in text_lower for keyword in [
            'alto custo', 'componente especializado', 'ceaf'
        ]):
            tags.append('alto_custo')
        
        # Importado
        if any(keyword in text_lower for keyword in [
            'importado', 'importação'
        ]):
            tags.append('importado')
        
        # Judicial
        if any(keyword in text_lower for keyword in [
            'judicial', 'ação judicial', 'determinação judicial', 
            'liminar', 'mandado de segurança'
        ]):
            tags.append('judicial')
        
        return tags
    
    @abstractmethod
    async def scrape(self, medicamento: str) -> List[Dict]:
        """Método abstrato para implementação do scraping"""
        pass
