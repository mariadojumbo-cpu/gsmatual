"""
Motor de Busca Unificado GSM v76.0 - INDEPENDENTE
====================================================
Busca editais no NOSSO MongoDB + PNCP API pública.
ZERO dependência de login/senha externo.

Fontes:
1. MongoDB (editais_clone) - Dados clonados do Conlicitação (145k+ editais)
2. PNCP API (pública, sem login) - Tempo real, atualizado
"""

import asyncio
import re
import logging
from typing import List, Dict
from motor.motor_asyncio import AsyncIOMotorDatabase
from datetime import datetime, timezone

from scrapers.pncp_search_client import PNCPSearchClient

logger = logging.getLogger(__name__)


class MotorBuscaUnificado:
    """Motor 100% independente: MongoDB próprio + PNCP pública."""
    
    COLLECTION = "editais_clone"
    
    def __init__(self, db: AsyncIOMotorDatabase, effecti_proxy=None):
        self.db = db
        self.pncp_client = PNCPSearchClient()
        # Effecti mantido como opcional temporário (será removido)
        self.effecti_proxy = effecti_proxy
    
    async def buscar(
        self,
        termo: str,
        pagina: int = 1,
        apenas_saude: bool = False,
        apenas_abertas: bool = False,
        uf: str = None,
        modalidade: str = None,
        limit: int = 50
    ) -> Dict:
        """Busca unificada: nosso MongoDB + PNCP tempo real."""
        
        primeiro_termo = termo.split(',')[0].strip() if ',' in termo else termo
        termos_lista = [t.strip() for t in termo.split(',') if t.strip()] if ',' in termo else [termo]
        
        tasks = {}
        
        # 1. NOSSO MongoDB (dados clonados - independente)
        tasks['mongodb'] = self._buscar_mongodb(termos_lista, uf, modalidade, limit)
        
        # 2. PNCP tempo real (API pública - independente)
        for i, t in enumerate(termos_lista[:3]):
            tasks[f'pncp_{i}'] = self._buscar_pncp(t, pagina)
        
        # 3. Effecti (OPCIONAL temporário)
        if self.effecti_proxy:
            tasks['effecti'] = self._buscar_effecti(termo, limit=500)
        
        # Executar em paralelo
        task_keys = list(tasks.keys())
        results = await asyncio.gather(*tasks.values(), return_exceptions=True)
        
        resultados = []
        total_mongodb = 0
        total_pncp = 0
        total_effecti = 0
        
        for i, key in enumerate(task_keys):
            result = results[i]
            if isinstance(result, dict):
                resultados.extend(result.get('resultados', []))
                if key == 'mongodb':
                    total_mongodb = result.get('total', 0)
                elif key.startswith('pncp'):
                    total_pncp += result.get('total', 0)
                elif key == 'effecti':
                    total_effecti = result.get('total', 0)
        
        # Deduplica + filtra data futura
        resultados = self._deduplicar(resultados)
        resultados = self._filtrar_data_futura(resultados)
        
        if uf:
            resultados = [r for r in resultados if r.get('uf', '').upper() == uf.upper()]
        if modalidade:
            resultados = [r for r in resultados if modalidade.lower() in (r.get('modalidade', '') or '').lower()]
        
        resultados.sort(key=lambda x: x.get('data_publicacao', '') or '', reverse=True)
        
        return {
            'resultados': resultados[:limit],
            'total': len(resultados),
            'pagina': pagina,
            'fontes': {
                'mongodb_proprio': total_mongodb,
                'pncp_tempo_real': total_pncp,
                'effecti_proxy': total_effecti
            }
        }
    
    async def _buscar_mongodb(self, termos: List[str], uf: str = None, modalidade: str = None, limit: int = 50) -> Dict:
        """Busca no NOSSO banco de dados (editais clonados)."""
        try:
            col = self.db[self.COLLECTION]
            
            # Construir query com $text search ou regex para cada termo
            or_conditions = []
            for t in termos:
                regex = re.compile(re.escape(t), re.IGNORECASE)
                or_conditions.append({'objeto': regex})
                or_conditions.append({'itens': regex})
            
            query = {'$or': or_conditions} if or_conditions else {}
            
            if uf:
                query['uf'] = uf.upper()
            
            # Contar total
            total = await col.count_documents(query)
            
            # Buscar com projeção (sem _id)
            cursor = col.find(query, {'_id': 0}).sort('data_publicacao', -1).limit(limit)
            docs = await cursor.to_list(length=limit)
            
            return {
                'resultados': docs,
                'total': total,
                'fonte': 'MONGODB_PROPRIO'
            }
        except Exception as e:
            logger.error(f"Erro busca MongoDB: {e}")
            return {'resultados': [], 'total': 0}
    
    async def _buscar_pncp(self, termo: str, pagina: int) -> Dict:
        """PNCP API pública (sem login)."""
        try:
            return await self.pncp_client.buscar(
                termo=termo, pagina=pagina,
                tipos_documento="edital", max_paginas=5
            )
        except Exception as e:
            logger.error(f"Erro busca PNCP: {e}")
            return {'resultados': [], 'total': 0}
    
    async def _buscar_effecti(self, termo: str, limit: int) -> Dict:
        """Effecti proxy (TEMPORÁRIO)."""
        try:
            if not self.effecti_proxy:
                return {'resultados': [], 'total': 0}
            return await self.effecti_proxy.buscar(termo=termo, limit=limit)
        except Exception as e:
            logger.error(f"Erro busca Effecti: {e}")
            return {'resultados': [], 'total': 0}
    
    def _deduplicar(self, resultados: List[Dict]) -> List[Dict]:
        vistos = set()
        unicos = []
        for r in resultados:
            chave = r.get('numero_controle_pncp') or r.get('id_externo') or r.get('link_portal') or r.get('id_gsm', '')
            if chave and chave not in vistos:
                vistos.add(chave)
                unicos.append(r)
            elif not chave:
                unicos.append(r)
        return unicos
    
    def _filtrar_data_futura(self, resultados: List[Dict]) -> List[Dict]:
        hoje = datetime.now(timezone.utc).strftime('%Y-%m-%d')
        filtrados = []
        for r in resultados:
            data_final = r.get('data_final') or r.get('data_abertura') or ''
            if not data_final:
                filtrados.append(r)
                continue
            try:
                df = str(data_final)
                if '/' in df:
                    parts = df.split(' ')[0].split('/')
                    if len(parts) == 3:
                        df_norm = f"{parts[2]}-{parts[1]}-{parts[0]}"
                    else:
                        df_norm = df
                elif 'T' in df or '-' in df:
                    df_norm = df[:10]
                else:
                    df_norm = df
                if df_norm >= hoje:
                    filtrados.append(r)
            except Exception:
                filtrados.append(r)
        return filtrados
