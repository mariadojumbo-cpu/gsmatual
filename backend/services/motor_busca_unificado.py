"""
Motor de Busca Unificado GSM v74.0
====================================
Busca em TEMPO REAL nos portais de licitações.

Quando o operador pesquisa, o GSM:
1. Busca em tempo real no PNCP (cobre PNCP + ComprasNet)
2. Busca no cache local (dados já importados de outros portais)
3. Combina e deduplica resultados
4. Retorna dados frescos sempre

Este motor torna o GSM independente de qualquer terceiro.
"""

import asyncio
import logging
from typing import List, Dict, Optional
from motor.motor_asyncio import AsyncIOMotorDatabase

from scrapers.pncp_search_client import PNCPSearchClient
from services.effecti_proxy_service import EffectiProxyService

logger = logging.getLogger(__name__)


class MotorBuscaUnificado:
    """
    Motor de busca que combina:
    1. Effecti Proxy (tempo real - 22+ portais)
    2. PNCP API (tempo real - portal oficial)
    """
    
    def __init__(self, db: AsyncIOMotorDatabase, effecti_proxy: EffectiProxyService = None):
        self.db = db
        self.pncp_client = PNCPSearchClient()
        self.effecti_proxy = effecti_proxy or EffectiProxyService()
    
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
        """
        Busca unificada em tempo real + cache local.
        """
        # Buscar em paralelo: Effecti (22+ portais) + PNCP (API pública)
        # Effecti: buscar com limite alto interno (proxy filtra por data, mas motor re-filtra)
        effecti_task = self._buscar_effecti(termo, limit=500)
        # PNCP: se termo tem vírgulas, buscar apenas primeiro termo (API não suporta multi-termo)
        primeiro_termo = termo.split(',')[0].strip() if ',' in termo else termo
        pncp_task = self._buscar_pncp(primeiro_termo, pagina)
        
        effecti_result, pncp_result = await asyncio.gather(
            effecti_task, pncp_task, return_exceptions=True
        )
        
        # Processar resultados
        resultados = []
        total_effecti = 0
        total_pncp = 0
        
        if isinstance(effecti_result, dict):
            resultados.extend(effecti_result.get('resultados', []))
            total_effecti = effecti_result.get('total', 0)
        
        if isinstance(pncp_result, dict):
            resultados.extend(pncp_result.get('resultados', []))
            total_pncp = pncp_result.get('total', 0)
        
        # Deduplica por numero_controle_pncp ou link
        resultados = self._deduplicar(resultados)
        
        # REGRA EFFECTI: Filtrar apenas editais com data futura (data_final >= hoje)
        resultados = self._filtrar_data_futura(resultados)
        
        # Aplicar filtros
        if apenas_saude:
            resultados = [r for r in resultados if r.get('is_saude')]
        if apenas_abertas:
            resultados = [r for r in resultados if r.get('status') == 'ABERTA']
        if uf:
            resultados = [r for r in resultados if r.get('uf', '').upper() == uf.upper()]
        if modalidade:
            resultados = [r for r in resultados if modalidade.lower() in (r.get('modalidade', '') or '').lower()]
        
        # Ordenar por data (mais recentes primeiro)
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
                'effecti_proxy': total_effecti,
                'pncp_tempo_real': total_pncp
            }
        }
    
    async def _buscar_effecti(self, termo: str, limit: int) -> Dict:
        """Busca via proxy Effecti (22+ portais)."""
        try:
            return await self.effecti_proxy.buscar(termo=termo, limit=limit)
        except Exception as e:
            logger.error(f"Erro busca Effecti: {e}")
            return {'resultados': [], 'total': 0}
    
    async def _buscar_pncp(self, termo: str, pagina: int) -> Dict:
        """Busca em tempo real no PNCP."""
        try:
            return await self.pncp_client.buscar(
                termo=termo,
                pagina=pagina,
                tipos_documento="edital"
            )
        except Exception as e:
            logger.error(f"Erro busca PNCP: {e}")
            return {'resultados': [], 'total': 0}
    
    async def _buscar_local(self, termo: str, pagina: int, limit: int) -> Dict:
        """Busca no cache local (editais_gsm) para portais que não são PNCP."""
        try:
            collection = self.db.editais_gsm
            
            # Regex para busca no objeto
            termos = [t.strip() for t in termo.split(',') if t.strip()]
            regex_parts = [f"(?=.*{t})" for t in termos]
            regex_pattern = ''.join(regex_parts) if len(termos) > 1 else termos[0] if termos else termo
            
            filtro = {
                'objeto': {'$regex': regex_pattern, '$options': 'i'},
                # Excluir PNCP do cache local (já vem em tempo real)
                'portal_captura': {'$not': {'$regex': 'PNCP', '$options': 'i'}}
            }
            
            total = await collection.count_documents(filtro)
            skip = (pagina - 1) * limit
            
            cursor = collection.find(
                filtro,
                {'_id': 0}
            ).sort('data_publicacao', -1).skip(skip).limit(limit)
            
            docs = await cursor.to_list(length=limit)
            
            resultados = []
            for doc in docs:
                # link_portal = página do portal do órgão (como o Effecti faz)
                # link_documento = link direto do PDF/anexo (para quando quiser baixar direto)
                link_portal = doc.get('link_portal', '') or doc.get('link_origem', '')
                link_pdf = doc.get('link_pdf') or ''
                
                resultados.append({
                    'id': doc.get('id_gsm', ''),
                    'id_gsm': doc.get('id_gsm', ''),
                    'id_externo': doc.get('id_externo', ''),
                    'fonte': doc.get('portal_captura', '') or doc.get('fonte', ''),
                    'fonte_origem': doc.get('fonte_origem', 'CACHE_LOCAL'),
                    'portal_captura': doc.get('portal_captura', ''),
                    'objeto': doc.get('objeto', ''),
                    'orgao': doc.get('orgao', ''),
                    'dados_orgao': doc.get('dados_orgao', {}),
                    'estado': doc.get('uf', ''),
                    'uf': doc.get('uf', ''),
                    'municipio': doc.get('municipio', ''),
                    'uasg': doc.get('uasg', ''),
                    'modalidade': doc.get('modalidade', ''),
                    'status': doc.get('status', 'ABERTA'),
                    'data_publicacao': doc.get('data_publicacao', ''),
                    'data_abertura': doc.get('data_abertura', ''),
                    'data_inicial': doc.get('data_inicial', ''),
                    'data_final': doc.get('data_final', ''),
                    'link_documento': link_pdf or link_portal,
                    'link_portal': link_portal,
                    'link_origem': link_portal,
                    'link_edital': link_portal,
                    'numero_processo': doc.get('numero_processo', ''),
                    'numero_licitacao': doc.get('numero_licitacao', ''),
                    'itens_clonados': doc.get('itens_clonados', []),
                    'anexos': doc.get('anexos', []),
                    'is_saude': doc.get('is_saude', False),
                    'valor_total_estimado': doc.get('valor_total_estimado'),
                    'link_status': 'VALIDO'
                })
            
            return {
                'resultados': resultados,
                'total': total
            }
        
        except Exception as e:
            logger.error(f"Erro busca local: {e}")
            return {'resultados': [], 'total': 0}
    
    def _deduplicar(self, resultados: List[Dict]) -> List[Dict]:
        """Remove duplicatas baseado no numero_controle_pncp ou link."""
        vistos = set()
        unicos = []
        
        for r in resultados:
            # Chave de deduplicação
            chave = r.get('numero_controle_pncp') or r.get('link_documento') or r.get('id_gsm', '')
            if chave and chave not in vistos:
                vistos.add(chave)
                unicos.append(r)
            elif not chave:
                unicos.append(r)
        
        return unicos
    
    def _filtrar_data_futura(self, resultados: List[Dict]) -> List[Dict]:
        """
        REGRA EFFECTI: Só exibir editais com data_final >= hoje.
        Editais expirados não aparecem nos resultados.
        """
        from datetime import datetime, timezone
        hoje = datetime.now(timezone.utc).strftime('%Y-%m-%d')
        
        filtrados = []
        for r in resultados:
            data_final = r.get('data_final') or r.get('data_abertura') or ''
            
            if not data_final:
                # Sem data final = incluir (pode ser edital aberto sem prazo)
                filtrados.append(r)
                continue
            
            try:
                # Normalizar formatos de data
                df = str(data_final)
                
                # Formato DD/MM/YYYY HH:MM:SS
                if '/' in df:
                    parts = df.split(' ')[0].split('/')
                    if len(parts) == 3:
                        df_norm = f"{parts[2]}-{parts[1]}-{parts[0]}"
                    else:
                        df_norm = df
                # Formato ISO: YYYY-MM-DD...
                elif 'T' in df or '-' in df:
                    df_norm = df[:10]
                else:
                    df_norm = df
                
                if df_norm >= hoje:
                    filtrados.append(r)
            except Exception:
                # Em caso de erro no parse, incluir
                filtrados.append(r)
        
        return filtrados
