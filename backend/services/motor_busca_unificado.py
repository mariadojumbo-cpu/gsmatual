"""
Motor de Busca Unificado GSM v75.0
====================================
Sistema INDEPENDENTE de busca em tempo real.

Fontes de dados:
1. PNCP (API pública) - Cobre TODOS os portais por lei (Lei 14.133/2021)
   - Federal: ComprasNet, gov.br/compras, TransfereGov
   - Estaduais: compras.XX.gov.br (todos os 27 estados)
   - Municipais: todas as prefeituras
   - Privados que publicam no PNCP: BLL, BNC, BBMNet, Compras Públicas, etc.
2. Effecti Proxy (OPCIONAL, temporário) - Complementa com portais privados

COBERTURA DOS 53 PORTAIS:
- PNCP cobre ~80% por obrigação legal
- Portais privados (BLL, BNC, BBMNet, etc.) também publicam no PNCP
- Effecti proxy serve como fallback temporário para dados exclusivos
"""

import asyncio
import logging
from typing import List, Dict, Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from datetime import datetime, timezone

from scrapers.pncp_search_client import PNCPSearchClient
from services.conlicitacao_proxy_service import ConlicitacaoProxyService

logger = logging.getLogger(__name__)


class MotorBuscaUnificado:
    """
    Motor de busca independente.
    Primário: PNCP (cobre todos os portais brasileiros por lei)
    Secundário: Conlicitação (145k+ editais, portais privados)
    Opcional: Effecti proxy (temporário)
    """
    
    def __init__(self, db: AsyncIOMotorDatabase, effecti_proxy=None):
        self.db = db
        self.pncp_client = PNCPSearchClient()
        self.conlicitacao = ConlicitacaoProxyService()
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
        """Busca unificada independente."""
        
        # Termos separados por vírgula: PNCP busca primeiro termo, effecti busca todos
        primeiro_termo = termo.split(',')[0].strip() if ',' in termo else termo
        termos_lista = [t.strip() for t in termo.split(',') if t.strip()] if ',' in termo else [termo]
        
        # Construir tasks de busca
        tasks = {}
        
        # PNCP: buscar cada termo individualmente e combinar (para multi-termo)
        termos_pncp = termos_lista[:3]
        for i, t in enumerate(termos_pncp):
            tasks[f'pncp_{i}'] = self._buscar_pncp(t, pagina)
        
        # Conlicitação: fonte independente (145k+ editais)
        tasks['conlicitacao'] = self._buscar_conlicitacao(termo, limit)
        
        # Effecti proxy (OPCIONAL - quando disponível)
        if self.effecti_proxy:
            tasks['effecti'] = self._buscar_effecti(termo, limit=500)
        
        # Executar em paralelo
        task_keys = list(tasks.keys())
        task_values = list(tasks.values())
        results = await asyncio.gather(*task_values, return_exceptions=True)
        
        # Processar resultados
        resultados = []
        total_pncp = 0
        total_effecti = 0
        total_conlicitacao = 0
        
        for i, key in enumerate(task_keys):
            result = results[i]
            if isinstance(result, dict):
                resultados.extend(result.get('resultados', []))
                if key.startswith('pncp'):
                    total_pncp += result.get('total', 0)
                elif key == 'effecti':
                    total_effecti = result.get('total', 0)
                elif key == 'conlicitacao':
                    total_conlicitacao = result.get('total', 0)
        
        # Deduplica
        resultados = self._deduplicar(resultados)
        
        # Filtrar data futura
        resultados = self._filtrar_data_futura(resultados)
        
        # Filtros adicionais
        if apenas_saude:
            resultados = [r for r in resultados if r.get('is_saude')]
        if uf:
            resultados = [r for r in resultados if r.get('uf', '').upper() == uf.upper()]
        if modalidade:
            resultados = [r for r in resultados if modalidade.lower() in (r.get('modalidade', '') or '').lower()]
        
        # Ordenar por data
        resultados.sort(key=lambda x: x.get('data_publicacao', '') or '', reverse=True)
        
        # Limitar
        resultados_paginados = resultados[:limit]
        
        return {
            'resultados': resultados_paginados,
            'total': len(resultados),
            'total_effecti': total_effecti,
            'total_pncp': total_pncp,
            'pagina': pagina,
            'fontes': {
                'pncp_tempo_real': total_pncp,
                'conlicitacao': total_conlicitacao,
                'effecti_proxy': total_effecti
            },
            'independente': self.effecti_proxy is None
        }
    
    async def _buscar_effecti(self, termo: str, limit: int) -> Dict:
        """Busca via proxy Effecti (OPCIONAL)."""
        try:
            if not self.effecti_proxy:
                return {'resultados': [], 'total': 0}
            return await self.effecti_proxy.buscar(termo=termo, limit=limit)
        except Exception as e:
            logger.error(f"Erro busca Effecti: {e}")
            return {'resultados': [], 'total': 0}
    
    async def _buscar_pncp(self, termo: str, pagina: int) -> Dict:
        """Busca em tempo real no PNCP (cobre todos os portais por lei)."""
        try:
            return await self.pncp_client.buscar(
                termo=termo,
                pagina=pagina,
                tipos_documento="edital",
                max_paginas=5
            )
        except Exception as e:
            logger.error(f"Erro busca PNCP: {e}")
            return {'resultados': [], 'total': 0}
    
    async def _buscar_conlicitacao(self, termo: str, limit: int) -> Dict:
        """Busca via Conlicitação (145k+ editais, portais privados)."""
        try:
            return await self.conlicitacao.buscar(termo=termo, limit=limit)
        except Exception as e:
            logger.error(f"Erro busca Conlicitação: {e}")
            return {'resultados': [], 'total': 0}
    
    def _deduplicar(self, resultados: List[Dict]) -> List[Dict]:
        """Remove duplicatas."""
        vistos = set()
        unicos = []
        
        for r in resultados:
            chave = r.get('numero_controle_pncp') or r.get('link_portal') or r.get('id_gsm', '')
            if chave and chave not in vistos:
                vistos.add(chave)
                unicos.append(r)
            elif not chave:
                unicos.append(r)
        
        return unicos
    
    def _filtrar_data_futura(self, resultados: List[Dict]) -> List[Dict]:
        """Só exibir editais com data_final >= hoje."""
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
