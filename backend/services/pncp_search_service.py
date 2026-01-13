"""
PNCP Search Service - Busca Direta na API PNCP
===============================================

🎯 OBJETIVO: Buscar editais diretamente na API PNCP e resolver até arquivos

Este serviço é usado quando os dados locais não são suficientes.
Replica o comportamento do Effecti de buscar no PNCP e resolver links.
"""

import asyncio
import logging
import re
from typing import Dict, List, Optional
import aiohttp
from datetime import datetime, timezone

from services.pncp_resolver_service import get_pncp_resolver

logger = logging.getLogger(__name__)


class PNCPSearchService:
    """
    Serviço para busca direta na API PNCP com resolução de arquivos.
    """
    
    PNCP_SEARCH_URL = "https://pncp.gov.br/api/search/"
    REQUEST_TIMEOUT = 30
    
    def __init__(self):
        self._session: Optional[aiohttp.ClientSession] = None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Obtém ou cria sessão HTTP"""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self.REQUEST_TIMEOUT)
            self._session = aiohttp.ClientSession(timeout=timeout)
        return self._session
    
    async def close(self):
        """Fecha sessão HTTP"""
        if self._session and not self._session.closed:
            await self._session.close()
    
    async def buscar(
        self,
        termo: str,
        limite: int = 50,
        apenas_ativas: bool = True
    ) -> List[Dict]:
        """
        Busca editais na API PNCP.
        
        Args:
            termo: Termo de busca
            limite: Máximo de resultados
            apenas_ativas: Se True, filtra apenas editais com data futura
            
        Returns:
            Lista de editais normalizados
        """
        session = await self._get_session()
        
        params = {
            "q": termo,
            "tipos_documento": "edital",
            "ordenacao": "-data",
            "pagina": 1,
            "tam_pagina": min(limite, 100)  # API limita em 100
        }
        
        try:
            async with session.get(self.PNCP_SEARCH_URL, params=params) as resp:
                if resp.status != 200:
                    logger.error(f"Erro na busca PNCP: status {resp.status}")
                    return []
                
                data = await resp.json()
                items = data.get('items', [])
                
                logger.info(f"🔍 [PNCP-SEARCH] '{termo}': {data.get('total', 0)} total, {len(items)} retornados")
                
                # Normalizar resultados
                editais = []
                agora = datetime.now(timezone.utc)
                
                for item in items:
                    edital = self._normalizar_item(item)
                    
                    # Filtrar por data se necessário
                    if apenas_ativas:
                        data_fim = edital.get('data_abertura') or edital.get('data_fim_vigencia')
                        if data_fim:
                            try:
                                if isinstance(data_fim, str):
                                    data_fim = datetime.fromisoformat(data_fim.replace('Z', '+00:00'))
                                if data_fim.tzinfo is None:
                                    data_fim = data_fim.replace(tzinfo=timezone.utc)
                                
                                if data_fim < agora:
                                    continue  # Edital encerrado
                            except:
                                pass
                    
                    editais.append(edital)
                
                return editais
                
        except asyncio.TimeoutError:
            logger.error(f"Timeout na busca PNCP: '{termo}'")
            return []
        except Exception as e:
            logger.error(f"Erro na busca PNCP: {e}")
            return []
    
    def _normalizar_item(self, item: Dict) -> Dict:
        """
        Normaliza item da API PNCP para formato padrão.
        """
        # Extrair dados para resolução
        item_url = item.get('item_url', '')
        cnpj = ''
        ano = ''
        sequencial = ''
        
        if item_url:
            # /compras/43863467000178/2025/11
            match = re.search(r'/compras/(\d+)/(\d+)/(\d+)', item_url)
            if match:
                cnpj = match.group(1)
                ano = match.group(2)
                sequencial = match.group(3)
        
        # Fallback para campos diretos
        if not cnpj:
            cnpj = item.get('orgao_cnpj', '')
        if not ano:
            ano = str(item.get('ano', ''))
        if not sequencial:
            sequencial = str(item.get('numero_sequencial', ''))
        
        return {
            "id_externo": item.get('id', ''),
            "objeto": item.get('description', item.get('title', '')),
            "orgao": item.get('orgao_nome', ''),
            "orgao_cnpj": cnpj,
            "ano": ano,
            "numero_sequencial": sequencial,
            "item_url": item_url,
            "numero_controle_pncp": item.get('numero_controle_pncp', ''),
            "uf": item.get('uf', ''),
            "municipio": item.get('municipio_nome', ''),
            "esfera": item.get('esfera_nome', ''),
            "modalidade": item.get('modalidade_licitacao_nome', ''),
            "situacao": item.get('situacao_nome', ''),
            "data_publicacao": item.get('data_publicacao_pncp', ''),
            "data_abertura": item.get('data_fim_vigencia', ''),
            "data_fim_vigencia": item.get('data_fim_vigencia', ''),
            "fonte": "PNCP_API",
            "is_saude": True,  # Assumir saúde por padrão
            "link_pncp": f"https://pncp.gov.br{item_url}" if item_url else '',
            # Campos para resolução
            "_pncp_cnpj": cnpj,
            "_pncp_ano": ano,
            "_pncp_sequencial": sequencial,
        }
    
    async def buscar_e_resolver(
        self,
        termo: str,
        limite: int = 50,
        apenas_ativas: bool = True
    ) -> List[Dict]:
        """
        Busca editais na API PNCP e resolve links até arquivos.
        
        Esta é a função principal que replica o comportamento do Effecti:
        1. Busca no PNCP
        2. Resolve cada edital até seus arquivos E itens REAIS
        3. Filtra itens que correspondem ao termo de busca
        4. Descarta editais sem arquivos
        
        Args:
            termo: Termo de busca
            limite: Máximo de resultados
            apenas_ativas: Se True, filtra apenas editais ativos
            
        Returns:
            Lista de editais com links funcionais e itens REAIS correspondentes
        """
        # 1. Buscar no PNCP
        editais = await self.buscar(termo, limite * 2, apenas_ativas)  # Buscar mais para ter margem
        
        if not editais:
            return []
        
        # 2. Resolver links até arquivos E buscar itens REAIS
        pncp_resolver = get_pncp_resolver()
        editais_resolvidos = await pncp_resolver.resolver_lote(editais, max_concurrent=10)
        
        # 3. Filtrar apenas funcionais E fazer matching de itens com o termo
        editais_funcionais = []
        termo_lower = termo.lower()
        termos = [t.strip() for t in termo_lower.split() if len(t.strip()) > 2]
        
        # 🆕 v4.4: Incluir o termo original completo na lista de busca
        if termo_lower not in termos:
            termos.insert(0, termo_lower)
        
        for edital in editais_resolvidos:
            if not (edital.get('link_status') == 'VALIDO' and edital.get('link_edital')):
                continue
            
            # 🔴 v4.4 MATA-LIXO RADICAL: Verificar se o termo existe no objeto OU itens
            objeto = (edital.get('objeto') or '').lower()
            tem_match_objeto = any(t in objeto for t in termos)
            
            # ✅ MATCHING DE ITENS REAIS COM O TERMO (PADRÃO EFFECTI)
            itens_edital = edital.get('itens_edital', [])
            itens_correspondentes = []
            tem_match_itens = False
            
            for item in itens_edital:
                descricao = item.get('descricao', '').lower()
                
                # Verificar se algum termo da busca está na descrição do item
                for t in termos:
                    if t in descricao:
                        tem_match_itens = True
                        # Item corresponde ao termo
                        itens_correspondentes.append({
                            "numero_item": item.get('numero_item', 0),
                            "descricao": item.get('descricao', ''),
                            "quantidade": item.get('quantidade', 0),
                            "unidade": item.get('unidade', ''),
                            "valor_unitario": item.get('valor_unitario', 0),
                            "valor_total": item.get('valor_total', 0),
                            "termo_match": t,
                            "confirmado_no_item": True,  # 🆕 v4.4: Flag de confirmação
                            "fonte": "EDITAL_REAL"  # ✅ Indica que é do edital, não inferido
                        })
                        break  # Não duplicar se múltiplos termos correspondem
            
            # 🔴 v4.4 MATA-LIXO RADICAL: DESCARTAR se não houver match no objeto NEM nos itens
            if not (tem_match_objeto or tem_match_itens):
                logger.debug(f"🔴 [PNCP-MATA-LIXO] Descartado: {edital.get('orgao', '?')[:30]} - sem match para '{termo}'")
                continue
            
            # Adicionar itens correspondentes ao edital
            edital['itens_correspondentes'] = itens_correspondentes
            edital['total_itens_match'] = len(itens_correspondentes)
            
            editais_funcionais.append(edital)
        
        logger.info(f"✅ [PNCP-SEARCH] '{termo}': {len(editais)} encontrados → {len(editais_funcionais)} com arquivos e itens")
        
        return editais_funcionais[:limite]


# Singleton
_pncp_search: Optional[PNCPSearchService] = None


def get_pncp_search() -> PNCPSearchService:
    """Obtém instância singleton do serviço de busca PNCP"""
    global _pncp_search
    if _pncp_search is None:
        _pncp_search = PNCPSearchService()
    return _pncp_search
