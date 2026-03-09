"""
Motor de Busca GSM v77.0 - CLONE DO MÉTODO
============================================
Replica o MÉTODO de busca do Conlicitação:
  1. Busca LIVE via API Conlicitação (cobre 53 portais)
  2. Busca LIVE via PNCP API pública
  3. Retorna resultados com links ORIGINAIS dos portais

ZERO dependência para download — todos os links apontam
para os portais originais (BLL, PNCP, ComprasNet, etc.)

Editais atualizados diariamente = busca sempre ao vivo.
"""

import os
import re
import asyncio
import logging
import aiohttp
from typing import Dict, List, Optional
from datetime import datetime, timezone

logger = logging.getLogger(__name__)
HTML_TAG_RE = re.compile(r'<[^>]+>')


class MotorBuscaGSM:
    """Motor de busca LIVE — clone do método Conlicitação + PNCP."""

    CON_BASE = "https://consultaonline.conlicitacao.com.br"
    CON_FRONT = "https://consulteonline.conlicitacao.com.br"

    def __init__(self):
        self.email = os.environ.get('CONLICITACAO_EMAIL', '')
        self.password = os.environ.get('CONLICITACAO_PASSWORD', '')
        self._jar = aiohttp.CookieJar()
        self._logged_in = False
        self._company_id = None

    # ─── AUTH ─────────────────────────────────────────────
    def _headers(self) -> Dict:
        return {
            'Accept': 'application/json',
            'Content-Type': 'application/json',
            'Cache': 'no-cache',
            'NewFront': 'true',
            'Origin': self.CON_FRONT,
            'Referer': f'{self.CON_FRONT}/',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

    async def _login(self):
        timeout = aiohttp.ClientTimeout(total=20)
        self._jar = aiohttp.CookieJar()
        try:
            async with aiohttp.ClientSession(timeout=timeout, headers=self._headers(), cookie_jar=self._jar) as s:
                await s.get(f'{self.CON_BASE}/users/login')
                async with s.post(f'{self.CON_BASE}/users/login.json',
                                  json={'login': self.email, 'senha': self.password, 'refresh': False}) as r:
                    if r.status == 200:
                        data = await r.json()
                        self._company_id = data.get('user', {}).get('client_id')
                        self._logged_in = True
                        logger.info(f"MotorGSM: login OK (company={self._company_id})")
                    else:
                        logger.error(f"MotorGSM: login falhou ({r.status})")
        except Exception as e:
            logger.error(f"MotorGSM: login erro: {e}")

    async def inicializar(self):
        if self.email and self.password:
            await self._login()

    # ─── BUSCA PRINCIPAL ──────────────────────────────────
    async def buscar(
        self,
        termo: str,
        pagina: int = 1,
        uf: str = None,
        modalidade: str = None,
        limit: int = 50,
        **kwargs
    ) -> Dict:
        """Busca LIVE: Conlicitação API + PNCP API."""

        termos = [t.strip() for t in termo.split(',') if t.strip()][:3]

        tasks = {}
        # 1) Conlicitação LIVE (53 portais)
        for i, t in enumerate(termos):
            tasks[f'con_{i}'] = self._buscar_conlicitacao(t, pagina)

        # 2) PNCP LIVE (API pública)
        for i, t in enumerate(termos):
            tasks[f'pncp_{i}'] = self._buscar_pncp(t, pagina)

        keys = list(tasks.keys())
        results = await asyncio.gather(*tasks.values(), return_exceptions=True)

        todos = []
        total_con = 0
        total_pncp = 0

        for i, k in enumerate(keys):
            r = results[i]
            if isinstance(r, dict):
                todos.extend(r.get('resultados', []))
                if k.startswith('con'):
                    total_con += r.get('total', 0)
                elif k.startswith('pncp'):
                    total_pncp += r.get('total', 0)
            elif isinstance(r, Exception):
                logger.error(f"MotorGSM {k}: {r}")

        # Dedup + filtros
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
                'conlicitacao_live': total_con,
                'pncp_live': total_pncp
            }
        }

    # ─── CONLICITAÇÃO LIVE ────────────────────────────────
    async def _buscar_conlicitacao(self, termo: str, pagina: int) -> Dict:
        if not self._logged_in:
            await self._login()
        if not self._logged_in:
            return {'resultados': [], 'total': 0}

        resultados = []
        total = 0

        try:
            timeout = aiohttp.ClientTimeout(total=20)
            async with aiohttp.ClientSession(timeout=timeout, headers=self._headers(), cookie_jar=self._jar) as s:
                for pg in range(pagina, pagina + 3):  # 3 páginas = ~60 resultados
                    params = {'objeto': termo, 'page': pg}
                    if self._company_id:
                        params['companyId'] = self._company_id

                    async with s.get(f'{self.CON_BASE}/biddings.json', params=params) as r:
                        if r.status in (401, 403, 423):
                            self._logged_in = False
                            await self._login()
                            break
                        if r.status != 200:
                            break

                        data = await r.json()
                        if pg == pagina:
                            total = data.get('total_entries', 0)

                        bids = data.get('biddings', [])
                        if not bids:
                            break

                        for bid in bids:
                            mapped = self._map_conlicitacao(bid)
                            if mapped:
                                resultados.append(mapped)
        except Exception as e:
            logger.error(f"MotorGSM con busca '{termo}': {e}")

        return {'resultados': resultados, 'total': total}

    def _map_conlicitacao(self, bid: Dict) -> Optional[Dict]:
        try:
            bid_id = bid.get('id') or bid.get('bidding_id', '')
            objeto = self._strip(bid.get('objeto', ''))
            itens = self._strip(bid.get('itens', ''))

            orgao = ''
            if bid.get('public_body'):
                orgao = bid['public_body'].get('nome', '')

            cidade = bid.get('orgao_cidade', '')
            estado = bid.get('orgao_estado', '')
            modalidade = bid['modality']['nome'] if bid.get('modality') else ''

            data_ab = bid.get('datahora_abertura') or ''
            data_final = bid.get('data_validade') or bid.get('datahora_prazo') or data_ab
            valor = bid.get('valor_estimado') or 0

            portal = self._detect_portal(bid)
            portal_nome = f"{portal} ({estado})" if estado else portal

            # ══════════════════════════════════════════════════
            # LINKS
            # link_portal = página do portal original
            # link_pdf = NOSSO proxy que baixa o PDF real
            # O PDF real está em edicts[0].url no Conlicitação
            # ══════════════════════════════════════════════════
            link_portal = bid.get('edital_site') or ''

            # PDF real: extrair do edicts (Conlicitação armazena os PDFs)
            pdf_path = ''
            edicts = bid.get('edicts') or []
            if edicts:
                url_path = edicts[0].get('url', '')
                if url_path:
                    pdf_path = url_path  # Ex: /boletim_web/public/licitacoes/123/arquivos/edital.zip

            return {
                'id': f"CON-{bid_id}",
                'id_gsm': f"CON-{bid_id}",
                'id_externo': str(bid_id),
                'fonte': 'CONLICITACAO',
                'portal_captura': portal_nome,
                'objeto': objeto,
                'orgao': orgao,
                'uf': estado,
                'municipio': cidade,
                'modalidade': modalidade,
                'numero_edital': bid.get('edital', ''),
                'data_publicacao': data_ab,
                'data_abertura': data_ab,
                'data_final': data_final,
                'valor_estimado': valor,
                'link_portal': link_portal,
                'link_pdf': f"/api/editais/download/{bid_id}" if pdf_path else link_portal,
                'link_edital': link_portal,
                'pdf_path': pdf_path,  # caminho interno para proxy baixar
                'itens': itens,
                'ativo': True
            }
        except Exception as e:
            logger.error(f"MotorGSM map: {e}")
            return None

    # ─── PNCP LIVE ────────────────────────────────────────
    async def _buscar_pncp(self, termo: str, pagina: int) -> Dict:
        try:
            from scrapers.pncp_search_client import PNCPSearchClient
            client = PNCPSearchClient()
            return await client.buscar(
                termo=termo, pagina=pagina,
                tipos_documento="edital", max_paginas=5
            )
        except Exception as e:
            logger.error(f"MotorGSM PNCP '{termo}': {e}")
            return {'resultados': [], 'total': 0}

    # ─── HELPERS ──────────────────────────────────────────
    @staticmethod
    def _strip(text: str) -> str:
        if not text:
            return ''
        return HTML_TAG_RE.sub('', text).strip()

    @staticmethod
    def _detect_portal(bid: Dict) -> str:
        site = bid.get('edital_site') or ''
        if 'pncp.gov.br' in site: return 'PNCP'
        if 'comprasnet' in site or 'compras.gov.br' in site: return 'ComprasNet'
        if 'bll' in site: return 'BLL'
        if 'bnc' in site: return 'BNC'
        if 'bbmnet' in site: return 'BBMNet'
        if 'licitanet' in site: return 'Licitanet'
        if 'licitar.digital' in site or 'licitardigital' in site: return 'Licitar Digital'
        if 'portaldecompraspublicas' in site: return 'Compras Públicas'
        if 'bec.sp.gov.br' in site: return 'BEC SP'
        if 'licitacoes-e' in site: return 'Licitações-e'
        if 'comprasbr' in site: return 'ComprasBR'
        if 'licitamaisbrasil' in site: return 'Licitamais'
        if 'petronect' in site: return 'Petronect'
        if site and '//' in site:
            return site.split('//')[1].split('/')[0]
        return 'Conlicitação'

    @staticmethod
    def _dedup(items: List[Dict]) -> List[Dict]:
        seen = set()
        out = []
        for r in items:
            key = r.get('id_externo') or r.get('numero_controle_pncp') or r.get('link_portal') or ''
            if key and key in seen:
                continue
            if key:
                seen.add(key)
            out.append(r)
        return out

    # ─── DOWNLOAD DE PDF ──────────────────────────────────
    async def download_pdf(self, pdf_path: str) -> Optional[bytes]:
        """Baixa o PDF usando nossa sessão autenticada no Conlicitação."""
        if not self._logged_in:
            await self._login()
        if not self._logged_in:
            return None

        url = f"{self.CON_BASE}{pdf_path}"
        try:
            timeout = aiohttp.ClientTimeout(total=60)
            async with aiohttp.ClientSession(
                timeout=timeout, headers={**self._headers(), 'Accept': '*/*'},
                cookie_jar=self._jar
            ) as s:
                async with s.get(url) as r:
                    if r.status == 200:
                        return await r.read()
                    if r.status in (401, 403):
                        # Re-login e tentar de novo
                        self._logged_in = False
                        await self._login()
                        if self._logged_in:
                            async with aiohttp.ClientSession(
                                timeout=timeout,
                                headers={**self._headers(), 'Accept': '*/*'},
                                cookie_jar=self._jar
                            ) as s2:
                                async with s2.get(url) as r2:
                                    if r2.status == 200:
                                        return await r2.read()
                    logger.error(f"PDF download falhou: {r.status} para {pdf_path}")
        except Exception as e:
            logger.error(f"PDF download erro: {e}")
        return None
