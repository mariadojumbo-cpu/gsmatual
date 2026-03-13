"""
ANVISA Janela de Importação - Scraper Unificado v3
===================================================
Fontes:
  1. Notícias ANVISA (gov.br/anvisa/noticias) — alertas de desabastecimento
  2. DOU (in.gov.br) — RDCs e despachos de importação excepcional
  3. ANVISA Circuito Deliberativo — votos da diretoria sobre importação

Objetivo: Detectar medicamentos com JANELA DE IMPORTAÇÃO aberta
seguindo o fluxo regulatório:
  Descontinuidade → Verificação substitutos → Busca norma DOU → Alerta
"""

import logging
import re
import json
import aiohttp
from datetime import datetime, timezone
from typing import List, Dict
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

# ============================================================
# PALAVRAS-CHAVE para cada tipo de alerta
# ============================================================
KW_IMPORTACAO = [
    'importação excepcional', 'importação em caráter excepcional',
    'importação temporária', 'importação sem registro',
    'rdc 203', 'rdc 488', 'instrução normativa',
    'indisponibilidade no mercado',
]
KW_DESABASTECIMENTO = [
    'desabastecimento', 'falta de medicamento', 'falta no mercado',
    'ruptura de estoque', 'indisponibilidade',
    'interrupção de fabricação', 'interrupção fabricação',
    'suspensão de fabricação', 'parada de produção',
    'descontinuação', 'descontinuidade',
    'registro cancelado', 'cancelamento de registro',
]
KW_SAUDE = [
    'medicamento', 'farmácia', 'princípio ativo',
    'suplemento', 'recolhimento', 'recall', 'interdição',
    'proibição', 'falsificação', 'farmacovigilância',
]

# URLs das fontes
URLS_NOTICIAS = [
    'https://www.gov.br/anvisa/pt-br/assuntos/noticias-anvisa',
    'https://www.gov.br/anvisa/pt-br/assuntos/noticias-anvisa?b_start:int=30',
]

DOU_SEARCHES = [
    'anvisa importação medicamento desabastecimento',
    'anvisa descontinuação medicamento registro',
    'anvisa importação excepcional temporária',
]

VOTOS_BASE = 'https://www.gov.br/anvisa/pt-br/composicao/diretoria-colegiada/reunioes-da-diretoria/votos-dos-circuitos-deliberativos-1/2026-1'


class AnvisaScraper:
    """Scraper unificado para detectar janelas de importação."""

    def __init__(self):
        self.timeout = aiohttp.ClientTimeout(total=25)
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'pt-BR,pt;q=0.9,en;q=0.8',
        }

    async def coletar_tudo(self) -> List[Dict]:
        """Coleta de todas as fontes e retorna alertas relevantes."""
        todos = []
        async with aiohttp.ClientSession(timeout=self.timeout, headers=self.headers) as session:
            # Fonte 1: Notícias ANVISA
            for url in URLS_NOTICIAS:
                try:
                    items = await self._scrape_noticias(session, url)
                    todos.extend(items)
                    logger.info(f'ANVISA notícias [{url[-30:]}]: {len(items)} items')
                except Exception as e:
                    logger.error(f'ANVISA notícias erro: {e}')

            # Fonte 2: DOU
            for query in DOU_SEARCHES:
                try:
                    items = await self._scrape_dou(session, query)
                    todos.extend(items)
                    logger.info(f'DOU [{query[:30]}]: {len(items)} items')
                except Exception as e:
                    logger.error(f'DOU erro: {e}')

            # Fonte 3: ANVISA Votos/Deliberações
            try:
                items = await self._scrape_votos(session)
                todos.extend(items)
                logger.info(f'ANVISA votos: {len(items)} items')
            except Exception as e:
                logger.error(f'ANVISA votos erro: {e}')

        # Filtrar relevantes e dedup
        alertas = self._filtrar_relevantes(todos)
        logger.info(f'Total coletado: {len(todos)} → {len(alertas)} alertas relevantes')
        return alertas

    # ===================== FONTE 1: NOTÍCIAS ANVISA =====================
    async def _scrape_noticias(self, session, url: str) -> List[Dict]:
        resultados = []
        async with session.get(url) as resp:
            if resp.status != 200:
                return []
            html = await resp.text()

        soup = BeautifulSoup(html, 'html.parser')
        lista = soup.find('ul', class_='noticias')
        if not lista:
            return []

        for li in lista.find_all('li', recursive=False):
            try:
                conteudo = li.find('div', class_='conteudo')
                if not conteudo:
                    continue

                h2 = conteudo.find('h2', class_='titulo')
                if not h2:
                    continue
                link_tag = h2.find('a')
                if not link_tag:
                    continue

                titulo = link_tag.get_text(strip=True)
                link = link_tag.get('href', '')
                if link and not link.startswith('http'):
                    link = f'https://www.gov.br{link}'
                if not titulo or len(titulo) < 10:
                    continue

                cat_div = conteudo.find('div', class_='subtitulo-noticia')
                categoria = cat_div.get_text(strip=True) if cat_div else ''

                desc_span = conteudo.find('span', class_='descricao')
                data_pub, descricao = '', ''
                if desc_span:
                    data_span = desc_span.find('span', class_='data')
                    if data_span:
                        data_pub = data_span.get_text(strip=True)
                    desc_text = desc_span.get_text(strip=True)
                    if data_pub and desc_text.startswith(data_pub):
                        desc_text = desc_text[len(data_pub):].strip()
                    if desc_text.startswith('- '):
                        desc_text = desc_text[2:].strip()
                    descricao = desc_text

                resultados.append({
                    'titulo': titulo,
                    'link': link,
                    'data_publicacao': data_pub,
                    'descricao': descricao,
                    'categoria': categoria,
                    'fonte': 'Notícias ANVISA',
                    'coletado_em': datetime.now(timezone.utc).isoformat(),
                })
            except Exception:
                continue
        return resultados

    # ===================== FONTE 2: DOU =====================
    async def _scrape_dou(self, session, query: str) -> List[Dict]:
        """Busca no DOU via jsonArray embarcado no HTML."""
        import urllib.parse
        encoded = urllib.parse.quote(query)
        url = f'https://www.in.gov.br/consulta/-/buscar/dou?q={encoded}&s=todos&exactDate=mes'

        resultados = []
        try:
            async with session.get(url) as resp:
                if resp.status != 200:
                    return []
                html = await resp.text()
        except Exception:
            return []

        # Extrair jsonArray do HTML
        pos = html.find('jsonArray')
        if pos < 0:
            return []

        start = html.find('[', pos)
        if start < 0:
            return []

        depth, end = 0, start
        for i in range(start, min(start + 500000, len(html))):
            if html[i] == '[':
                depth += 1
            elif html[i] == ']':
                depth -= 1
            if depth == 0:
                end = i + 1
                break

        try:
            raw = html[start:end].replace('\\/', '/')
            arr = json.loads(raw)
        except Exception:
            return []

        for item in arr[:15]:
            titulo = item.get('title', '')
            content = re.sub(r'<[^>]+>', '', item.get('content', ''))
            pub_date = item.get('pubDate', '')
            url_title = item.get('urlTitle', '')
            section = item.get('pubName', '')

            link = f'https://www.in.gov.br/web/dou/-/{url_title}' if url_title else ''

            resultados.append({
                'titulo': titulo,
                'link': link,
                'data_publicacao': pub_date,
                'descricao': content[:300],
                'categoria': f'DOU {section}',
                'fonte': f'DOU - {section}',
                'coletado_em': datetime.now(timezone.utc).isoformat(),
            })

        return resultados

    # ===================== FONTE 3: ANVISA VOTOS =====================
    async def _scrape_votos(self, session) -> List[Dict]:
        """Lista os votos do Circuito Deliberativo da ANVISA 2026."""
        resultados = []

        for page_start in [0, 20]:
            url = VOTOS_BASE if page_start == 0 else f'{VOTOS_BASE}?b_start:int={page_start}'
            try:
                async with session.get(url) as resp:
                    if resp.status != 200:
                        continue
                    html = await resp.text()
            except Exception:
                continue

            soup = BeautifulSoup(html, 'html.parser')
            for a in soup.find_all('a'):
                href = a.get('href', '')
                text = a.get_text(strip=True)
                if 'voto.pdf' in href.lower():
                    # Extrair o número do CD
                    cd_match = re.search(r'cd-?(\d+)-(\d+)', href.lower())
                    cd_num = cd_match.group(1) if cd_match else ''

                    resultados.append({
                        'titulo': f'Voto ANVISA {text} - Circuito Deliberativo',
                        'link': href,
                        'data_publicacao': '2026',
                        'descricao': f'Decisão da Diretoria Colegiada ANVISA - {text}. Pode conter autorizações de importação excepcional de medicamentos.',
                        'categoria': 'Circuito Deliberativo',
                        'fonte': 'ANVISA Diretoria Colegiada',
                        'cd_numero': cd_num,
                        'coletado_em': datetime.now(timezone.utc).isoformat(),
                    })

        return resultados

    # ===================== FILTRAGEM =====================
    def _filtrar_relevantes(self, items: List[Dict]) -> List[Dict]:
        """Filtra itens relevantes para desabastecimento/importação."""
        alertas = []
        vistos = set()

        for item in items:
            titulo_lower = item['titulo'].lower()
            desc_lower = item.get('descricao', '').lower()
            texto = f'{titulo_lower} {desc_lower}'

            # Dedup
            key = item['titulo'][:80]
            if key in vistos:
                continue

            # Verificar relevância
            fonte = item.get('fonte', '')
            is_importacao = any(kw in texto for kw in KW_IMPORTACAO)
            is_desabastecimento = any(kw in texto for kw in KW_DESABASTECIMENTO)
            is_saude = any(kw in texto for kw in KW_SAUDE)
            is_voto = 'Circuito Deliberativo' in fonte

            if not (is_importacao or is_desabastecimento or is_saude or is_voto):
                continue

            vistos.add(key)

            # Classificar tipo
            if is_importacao:
                tipo = 'importacao_excepcional'
            elif is_desabastecimento:
                tipo = 'desabastecimento'
            else:
                tipo = 'alerta'

            alertas.append({
                **item,
                'tipo_alerta': tipo,
                'is_importacao': is_importacao,
                'is_desabastecimento': is_desabastecimento,
                'palavra_chave': self._primeira_keyword(texto),
            })

        return alertas

    @staticmethod
    def _primeira_keyword(texto: str) -> str:
        for kw in KW_IMPORTACAO + KW_DESABASTECIMENTO:
            if kw in texto:
                return kw
        return ''

    async def coletar_descontinuacao(self) -> List[Dict]:
        return []
