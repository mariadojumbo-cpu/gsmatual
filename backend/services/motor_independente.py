"""
Motor de Busca GSM v78.0 - 100% INDEPENDENTE
==============================================
Busca LIVE usando APENAS APIs públicas do governo:
  1. PNCP (Portal Nacional de Contratações Públicas) - busca + download PDF
  2. Compras.gov.br - dados federais complementares

ZERO dependência de Conlicitação ou qualquer terceiro.
PDFs baixados DIRETO do PNCP (API oficial do governo).

Portais cobertos: TODOS que publicam no PNCP por força de lei
(BLL, BNC, ComprasNet, Compras Públicas, Licitanet, BBMNet, etc.)
"""

import re
import asyncio
import logging
import aiohttp
import hashlib
from typing import Dict, List, Optional
from datetime import datetime, timezone, timedelta

logger = logging.getLogger(__name__)

PNCP_SEARCH = "https://pncp.gov.br/api/search/"
PNCP_API = "https://pncp.gov.br/pncp-api/v1"
COMPRAS_GOV = "https://dadosabertos.compras.gov.br"


class MotorBuscaIndependente:
    """Motor 100% independente - PNCP + Compras.gov.br."""

    def __init__(self):
        self.timeout = aiohttp.ClientTimeout(total=25)

    async def buscar(
        self,
        termo: str,
        pagina: int = 1,
        uf: str = None,
        modalidade: str = None,
        limit: int = 50,
        **kwargs
    ) -> Dict:
        termos = [t.strip() for t in termo.split(',') if t.strip()][:3]

        tasks = {}
        for i, t in enumerate(termos):
            tasks[f'pncp_{i}'] = self._buscar_pncp(t, pagina)
            tasks[f'compras_{i}'] = self._buscar_compras_gov(t, pagina)

        keys = list(tasks.keys())
        results = await asyncio.gather(*tasks.values(), return_exceptions=True)

        todos = []
        total_pncp = 0
        total_compras = 0

        for i, k in enumerate(keys):
            r = results[i]
            if isinstance(r, dict):
                todos.extend(r.get('resultados', []))
                if k.startswith('pncp'):
                    total_pncp += r.get('total', 0)
                elif k.startswith('compras'):
                    total_compras += r.get('total', 0)
            elif isinstance(r, Exception):
                logger.error(f"Motor {k}: {r}")

        todos = self._dedup(todos)

        if uf:
            todos = [r for r in todos if (r.get('uf') or '').upper() == uf.upper()]
        if modalidade:
            todos = [r for r in todos if modalidade.lower() in (r.get('modalidade') or '').lower()]

        todos.sort(key=lambda x: x.get('data_publicacao') or '', reverse=True)

        return {
            'resultados': todos[:limit],
            'total': len(todos),
            'pagina': pagina,
            'fontes': {
                'pncp_gov_br': total_pncp,
                'compras_gov_br': total_compras
            }
        }

    # ─── PNCP (fonte principal) ───────────────────────────
    async def _buscar_pncp(self, termo: str, pagina: int) -> Dict:
        resultados = []
        total = 0
        try:
            async with aiohttp.ClientSession(timeout=self.timeout) as s:
                # Buscar 15 páginas para capturar editais recentes
                # (PNCP ordena por relevância, não por data)
                for pg in range(1, 16):
                    params = {
                        'q': termo,
                        'tipos_documento': 'edital',
                        'pagina': pg
                    }
                    async with s.get(PNCP_SEARCH, params=params) as r:
                        if r.status != 200:
                            break
                        data = await r.json()
                        items = data.get('items', [])
                        if pg == pagina:
                            total = data.get('total', 0)
                        if not items:
                            break
                        for item in items:
                            mapped = self._map_pncp(item)
                            if mapped:
                                resultados.append(mapped)
        except Exception as e:
            logger.error(f"PNCP busca '{termo}': {e}")
        return {'resultados': resultados, 'total': total}

    def _map_pncp(self, item: Dict) -> Optional[Dict]:
        try:
            agora = datetime.now()

            # Filtrar editais vencidos
            data_fim = item.get('data_fim_vigencia') or ''
            data_pub = item.get('data_publicacao_pncp') or ''

            if data_fim:
                try:
                    fim = datetime.fromisoformat(data_fim.replace('Z', '+00:00'))
                    if fim.replace(tzinfo=None) < agora - timedelta(days=1):
                        return None  # Prazo vencido
                except (ValueError, TypeError):
                    pass
            elif data_pub:
                # Sem data final: filtrar se publicado há mais de 90 dias
                try:
                    pub = datetime.fromisoformat(data_pub.replace('Z', '+00:00'))
                    if pub.replace(tzinfo=None) < agora - timedelta(days=90):
                        return None  # Muito antigo, provavelmente vencido
                except (ValueError, TypeError):
                    pass

            item_url = item.get('item_url', '')
            cnpj = item.get('orgao_cnpj', '')
            orgao = item.get('orgao_nome', '')
            unidade = item.get('unidade_nome', '')
            uf = item.get('uf', '')
            municipio = item.get('municipio_nome', '')
            objeto = (item.get('description', '') or item.get('title', '')).upper()
            numero_pncp = item.get('numero_controle_pncp', '')

            # Extrair ano e sequencial da URL: /compras/{cnpj}/{ano}/{seq}
            ano, seq = '', ''
            if item_url:
                parts = item_url.strip('/').split('/')
                if len(parts) >= 3:
                    ano = parts[-2]
                    seq = parts[-1]

            # URL da página do edital no PNCP (com botão de download)
            link_pagina = f"https://pncp.gov.br/app/editais/{cnpj}/{ano}/{seq}" if (cnpj and ano and seq) else ''

            # Download via NOSSO proxy (evita aba em branco)
            link_download = f"/api/editais/download/{cnpj}/{ano}/{seq}" if (cnpj and ano and seq) else ''

            id_gsm = hashlib.md5(f"PNCP-{numero_pncp}".encode()).hexdigest() if numero_pncp else ''

            return {
                'id': id_gsm,
                'id_gsm': id_gsm,
                'id_externo': numero_pncp,
                'numero_controle_pncp': numero_pncp,
                'fonte': 'PNCP',
                'portal_captura': f"PNCP ({uf})" if uf else 'PNCP',
                'objeto': objeto,
                'orgao': unidade or orgao,
                'uf': uf,
                'municipio': municipio,
                'modalidade': item.get('modalidade_licitacao_nome', ''),
                'data_publicacao': item.get('data_publicacao_pncp', ''),
                'data_abertura': item.get('data_inicio_vigencia', ''),
                'data_final': item.get('data_fim_vigencia', ''),
                'valor_estimado': item.get('valor_global', 0),
                # LINKS 100% INDEPENDENTES - direto do governo
                'link_portal': link_pagina,
                'link_pdf': link_download,
                'link_edital': link_pagina,
                # Metadados para download
                '_pncp_cnpj': cnpj,
                '_pncp_ano': ano,
                '_pncp_seq': seq,
                'itens': '',
                'ativo': True
            }
        except Exception as e:
            logger.error(f"PNCP map: {e}")
            return None

    # ─── COMPRAS.GOV.BR (complementar) ────────────────────
    async def _buscar_compras_gov(self, termo: str, pagina: int) -> Dict:
        resultados = []
        total = 0
        try:
            async with aiohttp.ClientSession(timeout=self.timeout) as s:
                # Buscar contratações PNCP/14.133
                params = {
                    'pagina': pagina,
                    'tamanhoPagina': 20,
                    'objeto': termo
                }
                url = f"{COMPRAS_GOV}/modulo-contratacoes/1_consultarContratacoes_PNCP_14133"
                async with s.get(url, params=params) as r:
                    if r.status == 200:
                        data = await r.json()
                        items = data.get('resultado', [])
                        total = data.get('totalRegistros', len(items))
                        for item in items:
                            mapped = self._map_compras_gov(item)
                            if mapped:
                                resultados.append(mapped)
        except Exception as e:
            logger.error(f"Compras.gov busca '{termo}': {e}")
        return {'resultados': resultados, 'total': total}

    def _map_compras_gov(self, item: Dict) -> Optional[Dict]:
        try:
            agora = datetime.now()
            # Filtrar vencidos
            data_enc = item.get('data_encerramento_proposta') or ''
            data_pub = item.get('data_publicacao_pncp') or ''

            if data_enc:
                try:
                    enc = datetime.fromisoformat(data_enc.replace('Z', '+00:00'))
                    if enc.replace(tzinfo=None) < agora - timedelta(days=1):
                        return None
                except (ValueError, TypeError):
                    pass
            elif data_pub:
                try:
                    pub = datetime.fromisoformat(data_pub.replace('Z', '+00:00'))
                    if pub.replace(tzinfo=None) < agora - timedelta(days=90):
                        return None
                except (ValueError, TypeError):
                    pass

            cnpj = item.get('cnpj_orgao', '') or item.get('cnpj', '')
            ano = str(item.get('ano', ''))
            seq = str(item.get('numero_sequencial', ''))
            objeto = (item.get('objeto_compra', '') or '').upper()
            orgao = item.get('nome_orgao', '') or item.get('nome_unidade', '')
            uf = item.get('sigla_uf', '')

            link_pagina = f"https://pncp.gov.br/app/editais/{cnpj}/{ano}/{seq}" if (cnpj and ano and seq) else ''
            link_download = f"/api/editais/download/{cnpj}/{ano}/{seq}" if (cnpj and ano and seq) else ''

            id_gsm = hashlib.md5(f"CGOV-{cnpj}-{ano}-{seq}".encode()).hexdigest()

            return {
                'id': id_gsm,
                'id_gsm': id_gsm,
                'id_externo': f"{cnpj}-{ano}-{seq}",
                'fonte': 'COMPRAS_GOV',
                'portal_captura': f"Compras.gov ({uf})" if uf else 'Compras.gov',
                'objeto': objeto,
                'orgao': orgao,
                'uf': uf,
                'municipio': item.get('nome_municipio', ''),
                'modalidade': item.get('modalidade_nome', ''),
                'data_publicacao': item.get('data_publicacao_pncp', ''),
                'data_abertura': item.get('data_abertura_proposta', ''),
                'data_final': item.get('data_encerramento_proposta', ''),
                'valor_estimado': item.get('valor_global', 0),
                'link_portal': link_pagina,
                'link_pdf': link_download,
                'link_edital': link_pagina,
                '_pncp_cnpj': cnpj,
                '_pncp_ano': ano,
                '_pncp_seq': seq,
                'itens': '',
                'ativo': True
            }
        except Exception as e:
            logger.error(f"Compras.gov map: {e}")
            return None

    # ─── HELPERS ──────────────────────────────────────────
    @staticmethod
    def _dedup(items: List[Dict]) -> List[Dict]:
        seen = set()
        out = []
        for r in items:
            key = r.get('numero_controle_pncp') or r.get('id_externo') or r.get('link_portal') or ''
            if key and key in seen:
                continue
            if key:
                seen.add(key)
            out.append(r)
        return out

    async def listar_arquivos(self, cnpj: str, ano: str, seq: str) -> List[Dict]:
        """Lista todos os arquivos/documentos de um edital no PNCP."""
        try:
            url = f"{PNCP_API}/orgaos/{cnpj}/compras/{ano}/{seq}/arquivos"
            async with aiohttp.ClientSession(timeout=self.timeout) as s:
                async with s.get(url) as r:
                    if r.status == 200:
                        data = await r.json()
                        return [{
                            'seq': arq.get('sequencialDocumento', 1),
                            'titulo': arq.get('titulo', ''),
                            'tipo': arq.get('tipoDocumentoNome', ''),
                            'url': arq.get('url', f"{PNCP_API}/orgaos/{cnpj}/compras/{ano}/{seq}/arquivos/{arq.get('sequencialDocumento', 1)}")
                        } for arq in (data if isinstance(data, list) else [])]
        except Exception as e:
            logger.error(f"PNCP listar_arquivos: {e}")
        return []

    async def buscar_itens(self, cnpj: str, ano: str, seq: str) -> List[Dict]:
        """Busca TODOS os itens de uma contratação no PNCP."""
        try:
            url = f"{PNCP_API}/orgaos/{cnpj}/compras/{ano}/{seq}/itens"
            async with aiohttp.ClientSession(timeout=self.timeout) as s:
                async with s.get(url, params={'tamanhoPagina': 500}) as r:
                    if r.status == 200:
                        data = await r.json()
                        return [{
                            'numero': str(it.get('numeroItem', idx + 1)),
                            'descricao': it.get('descricao', ''),
                            'quantidade': str(it.get('quantidade', '')),
                            'unidade': it.get('unidadeMedida', ''),
                            'valor_unitario': it.get('valorUnitarioEstimado'),
                            'valor_total': it.get('valorTotal')
                        } for idx, it in enumerate(data if isinstance(data, list) else [])]
        except Exception as e:
            logger.error(f"PNCP buscar_itens: {e}")
        return []
