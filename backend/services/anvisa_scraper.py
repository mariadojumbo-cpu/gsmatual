"""
ANVISA Scraper - Radar de Desabastecimento
==========================================
Coleta notícias do portal gov.br/anvisa e filtra por
palavras-chave relacionadas a desabastecimento de medicamentos.

Fontes:
- Página de notícias ANVISA (listagem Plone com paginação)
- Múltiplas páginas para cobertura ampla

Estrutura HTML detectada (gov.br Plone):
  ul.noticias.listagem-noticias-com-foto > li
    div.conteudo
      div.subtitulo-noticia  → categoria (ex: FISCALIZAÇÃO)
      h2.titulo > a          → título + link
      span.descricao
        span.data            → data publicação
        texto                → resumo
      div.subject-noticia > a.link-category → tags
"""

import logging
import aiohttp
from datetime import datetime, timezone
from typing import List, Dict
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

PALAVRAS_CHAVE = [
    "desabastecimento",
    "interrupção de fabricação",
    "descontinuação",
    "descontinuado",
    "falta de medicamento",
    "falta no mercado",
    "importação excepcional",
    "risco de desabastecimento",
    "indisponibilidade",
    "ruptura de estoque",
    "medicamento em falta",
    "suspensão temporária",
    "suspensão de fabricação",
    "recolhimento",
    "recall",
    "interdição",
    "proibição",
    "alerta sanitário",
    "farmacovigilância",
    "medicamento",
    "farmácia",
    "suplemento",
    "princípio ativo",
    "registro cancelado",
]

# URLs da listagem de notícias com paginação
PAGINAS_NOTICIAS = [
    "https://www.gov.br/anvisa/pt-br/assuntos/noticias-anvisa",
    "https://www.gov.br/anvisa/pt-br/assuntos/noticias-anvisa?b_start:int=30",
    "https://www.gov.br/anvisa/pt-br/assuntos/noticias-anvisa?b_start:int=60",
]


class AnvisaScraper:

    def __init__(self):
        self.timeout = aiohttp.ClientTimeout(total=25)
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'pt-BR,pt;q=0.9,en;q=0.8'
        }

    async def coletar_tudo(self) -> List[Dict]:
        """Coleta notícias de todas as páginas e filtra por relevância."""
        todas_noticias = []
        async with aiohttp.ClientSession(timeout=self.timeout, headers=self.headers) as session:
            for url in PAGINAS_NOTICIAS:
                try:
                    items = await self._scrape_pagina_noticias(session, url)
                    todas_noticias.extend(items)
                    logger.info(f"ANVISA [{url[-30:]}]: {len(items)} notícias extraídas")
                except Exception as e:
                    logger.error(f"ANVISA scrape erro [{url[-30:]}]: {e}")

        # Filtrar por palavras-chave de desabastecimento/saúde
        alertas = self._filtrar_relevantes(todas_noticias)
        logger.info(f"ANVISA total: {len(todas_noticias)} notícias → {len(alertas)} alertas relevantes")
        return alertas

    async def _scrape_pagina_noticias(self, session: aiohttp.ClientSession, url: str) -> List[Dict]:
        """Extrai notícias de uma página da listagem ANVISA."""
        resultados = []
        async with session.get(url) as resp:
            if resp.status != 200:
                logger.warning(f"ANVISA HTTP {resp.status} para {url}")
                return []
            html = await resp.text()

        soup = BeautifulSoup(html, 'html.parser')

        # Seletor principal: lista de notícias
        lista = soup.find('ul', class_='noticias')
        if not lista:
            logger.warning("ANVISA: <ul class='noticias'> não encontrado")
            return []

        for li in lista.find_all('li', recursive=False):
            try:
                conteudo = li.find('div', class_='conteudo')
                if not conteudo:
                    continue

                # Título e link
                h2 = conteudo.find('h2', class_='titulo')
                if not h2:
                    continue
                link_tag = h2.find('a')
                if not link_tag:
                    continue

                titulo = link_tag.get_text(strip=True)
                link = link_tag.get('href', '')
                if link and not link.startswith('http'):
                    link = f"https://www.gov.br{link}"

                if not titulo or len(titulo) < 10:
                    continue

                # Categoria
                cat_div = conteudo.find('div', class_='subtitulo-noticia')
                categoria = cat_div.get_text(strip=True) if cat_div else ''

                # Data e descrição
                desc_span = conteudo.find('span', class_='descricao')
                data_pub = ''
                descricao = ''
                if desc_span:
                    data_span = desc_span.find('span', class_='data')
                    if data_span:
                        data_pub = data_span.get_text(strip=True)

                    # Descrição é o texto fora das spans filhas
                    desc_text = desc_span.get_text(strip=True)
                    # Remover data e separador do início
                    if data_pub and desc_text.startswith(data_pub):
                        desc_text = desc_text[len(data_pub):].strip()
                    if desc_text.startswith('- '):
                        desc_text = desc_text[2:].strip()
                    descricao = desc_text

                # Tags
                tags = []
                subject_div = conteudo.find('div', class_='subject-noticia')
                if subject_div:
                    for tag_a in subject_div.find_all('a', class_='link-category'):
                        tag_text = tag_a.get_text(strip=True)
                        if tag_text:
                            tags.append(tag_text)

                resultados.append({
                    'titulo': titulo,
                    'link': link,
                    'data_publicacao': data_pub,
                    'descricao': descricao,
                    'categoria': categoria,
                    'tags': tags,
                    'coletado_em': datetime.now(timezone.utc).isoformat(),
                })

            except Exception as e:
                logger.debug(f"Erro ao parsear notícia: {e}")
                continue

        return resultados

    def _filtrar_relevantes(self, noticias: List[Dict]) -> List[Dict]:
        """Filtra notícias relevantes para desabastecimento/medicamentos."""
        alertas = []
        vistos = set()

        for noticia in noticias:
            titulo_lower = noticia['titulo'].lower()
            desc_lower = noticia.get('descricao', '').lower()
            cat_lower = noticia.get('categoria', '').lower()
            tags_lower = ' '.join(noticia.get('tags', [])).lower()

            texto_completo = f"{titulo_lower} {desc_lower} {cat_lower} {tags_lower}"

            # Verificar se contém alguma palavra-chave
            palavra_encontrada = None
            for palavra in PALAVRAS_CHAVE:
                if palavra in texto_completo:
                    palavra_encontrada = palavra
                    break

            if not palavra_encontrada:
                continue

            # Dedup por título
            if noticia['titulo'] in vistos:
                continue
            vistos.add(noticia['titulo'])

            # Determinar tipo de alerta
            tipo_alerta = self._classificar_tipo(texto_completo, cat_lower)

            alertas.append({
                'titulo': noticia['titulo'],
                'link': noticia['link'],
                'data_publicacao': noticia.get('data_publicacao', ''),
                'descricao': noticia.get('descricao', ''),
                'categoria': noticia.get('categoria', ''),
                'tipo_alerta': tipo_alerta,
                'fonte': 'Notícias ANVISA',
                'palavra_chave': palavra_encontrada,
                'coletado_em': noticia.get('coletado_em', ''),
            })

        return alertas

    @staticmethod
    def _classificar_tipo(texto: str, categoria: str) -> str:
        """Classifica o tipo de alerta com base no conteúdo."""
        if any(p in texto for p in ['desabastecimento', 'falta', 'ruptura', 'indisponibilidade']):
            return 'desabastecimento'
        if any(p in texto for p in ['descontinuação', 'descontinuado', 'interrupção']):
            return 'comunicado'
        if 'importação excepcional' in texto:
            return 'importacao'
        if any(p in texto for p in ['recolhimento', 'recall', 'interdição', 'proibição', 'suspensão']):
            return 'alerta'
        if 'farmacovigilância' in categoria.lower() or 'farmacovigilância' in texto:
            return 'alerta'
        return 'noticia'

    async def coletar_descontinuacao(self) -> List[Dict]:
        """Coleta específica da página de descontinuação (se disponível)."""
        # A URL de descontinuação retorna 404 atualmente.
        # Retornar lista vazia; notícias de descontinuação são capturadas
        # pela coleta geral de notícias via palavras-chave.
        return []
