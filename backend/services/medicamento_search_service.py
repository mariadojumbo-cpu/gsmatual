"""
Serviço de busca inteligente de medicamento na Janela ANVISA.
Consulta múltiplas fontes oficiais simultaneamente:
1. DOU (Diário Oficial da União) - publicações oficiais
2. CMED risco de desabastecimento (cache MongoDB)
3. Alertas ANVISA existentes no banco
4. AnvisaLegis - Votos DICOL, RDCs, INs
5. Notícias ANVISA (gov.br)
"""
import re
import logging
import urllib.parse
import aiohttp
from datetime import datetime, timezone
from typing import Dict, List, Optional
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class MedicamentoSearchService:
    def __init__(self, db):
        self.db = db
        self.timeout = aiohttp.ClientTimeout(total=25)
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'pt-BR,pt;q=0.9,en;q=0.8',
        }

    async def buscar(self, medicamento: str) -> Dict:
        """Busca completa de um medicamento em múltiplas fontes."""
        termo = medicamento.strip()
        if not termo:
            return {"resultados": [], "total": 0, "fontes_consultadas": []}

        resultados = []
        fontes = []

        async with aiohttp.ClientSession(timeout=self.timeout, headers=self.headers) as session:
            # 1. Buscar no banco (alertas ANVISA existentes)
            try:
                db_results = await self._buscar_alertas_db(termo)
                resultados.extend(db_results)
                fontes.append({"nome": "Base de Alertas GSM", "total": len(db_results), "status": "ok"})
            except Exception as e:
                logger.error(f"Erro busca DB: {e}")
                fontes.append({"nome": "Base de Alertas GSM", "total": 0, "status": "erro"})

            # 2. Buscar no DOU
            try:
                dou_results = await self._buscar_dou(session, termo)
                resultados.extend(dou_results)
                fontes.append({"nome": "DOU - Diário Oficial da União", "total": len(dou_results), "status": "ok"})
            except Exception as e:
                logger.error(f"Erro busca DOU: {e}")
                fontes.append({"nome": "DOU - Diário Oficial da União", "total": 0, "status": "erro"})

            # 3. Buscar na CMED
            try:
                cmed_results = await self._buscar_cmed_db(termo)
                resultados.extend(cmed_results)
                fontes.append({"nome": "CMED - Risco de Desabastecimento", "total": len(cmed_results), "status": "ok"})
            except Exception as e:
                logger.error(f"Erro busca CMED: {e}")
                fontes.append({"nome": "CMED - Risco de Desabastecimento", "total": 0, "status": "erro"})

            # 4. Buscar no site de notícias ANVISA
            try:
                noticias_results = await self._buscar_noticias_anvisa(session, termo)
                resultados.extend(noticias_results)
                fontes.append({"nome": "Notícias ANVISA", "total": len(noticias_results), "status": "ok"})
            except Exception as e:
                logger.error(f"Erro busca notícias: {e}")
                fontes.append({"nome": "Notícias ANVISA", "total": 0, "status": "erro"})

            # 5. Buscar votos/legislação ANVISA
            try:
                legis_results = await self._buscar_legislacao_anvisa(session, termo)
                resultados.extend(legis_results)
                fontes.append({"nome": "AnvisaLegis - Votos e RDCs", "total": len(legis_results), "status": "ok"})
            except Exception as e:
                logger.error(f"Erro busca legislação: {e}")
                fontes.append({"nome": "AnvisaLegis - Votos e RDCs", "total": 0, "status": "erro"})

        # Dedup by título
        seen_titles = set()
        deduped = []
        for r in resultados:
            key = r.get('titulo', '')[:60].upper()
            if key and key not in seen_titles:
                seen_titles.add(key)
                deduped.append(r)

        # Classificar risco
        for r in deduped:
            r['risco'] = self._classificar_risco(r)

        # Ordenar: ALTO primeiro, depois por data
        deduped.sort(key=lambda x: (
            0 if x.get('risco') == 'ALTO' else 1 if x.get('risco') == 'MÉDIO' else 2,
            x.get('data_publicacao', '') or ''
        ), reverse=False)

        return {
            "medicamento_buscado": termo,
            "resultados": deduped,
            "total": len(deduped),
            "fontes_consultadas": fontes,
        }

    # ===================== FONTE 1: BANCO DE DADOS =====================
    async def _buscar_alertas_db(self, termo: str) -> List[Dict]:
        """Busca alertas existentes no MongoDB que mencionam o medicamento."""
        regex = re.compile(re.escape(termo), re.IGNORECASE)
        cursor = self.db.anvisa_alerts.find(
            {"$or": [
                {"medicamento_detectado": regex},
                {"principio_ativo": regex},
                {"titulo": regex},
                {"medicamento": regex},
                {"descricao": regex},
            ]},
            {"_id": 0}
        ).sort("coletado_em", -1).limit(20)
        results = await cursor.to_list(length=20)
        for r in results:
            r['fonte_busca'] = 'Base GSM'
        return results

    # ===================== FONTE 2: DOU =====================
    async def _buscar_dou(self, session, termo: str) -> List[Dict]:
        """Busca no Diário Oficial da União."""
        resultados = []
        # Use only the medicine name for DOU search (DOU engine handles full-text relevance)
        queries = [termo]

        for query in queries:
            try:
                encoded = urllib.parse.quote(query)
                url = f'https://www.in.gov.br/consulta/-/buscar/dou?q={encoded}&s=todos&exactDate=ano'
                async with session.get(url) as resp:
                    if resp.status != 200:
                        continue
                    html = await resp.text()

                import json
                items = []

                # Pattern 1: var jsonArray = [...]
                match = re.search(r'var\s+jsonArray\s*=\s*(\[.+?\]);\s*\n', html, re.DOTALL)
                if match:
                    items = json.loads(match.group(1))
                else:
                    # Pattern 2: JSON array embedded in script tags (new DOU format)
                    scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.DOTALL)
                    for s in scripts:
                        arr_match = re.search(r'\[\s*\{.*?"title".*?"urlTitle".*?\}\s*\]', s, re.DOTALL)
                        if arr_match:
                            try:
                                items = json.loads(arr_match.group(0))
                                break
                            except Exception:
                                continue

                for item in items[:15]:
                    titulo = item.get('title', '').strip()
                    if not titulo or len(titulo) < 10:
                        continue

                    link = ''
                    href = item.get('urlTitle', '')
                    if href:
                        link = f"https://www.in.gov.br/web/dou/-/{href}"

                    abstract = item.get('abstract', '') or ''

                    resultados.append({
                        'titulo': titulo,
                        'descricao': abstract if abstract else f'Publicação DOU sobre {termo} - clique para ver documento completo',
                        'link': link,
                        'data_publicacao': item.get('pubDate', ''),
                        'fonte': 'DOU',
                        'fonte_busca': 'DOU',
                        'tipo_documento': item.get('artType', 'Publicação DOU'),
                        'secao': item.get('pubName', ''),
                        'tipo_alerta': self._detectar_tipo_alerta(titulo + ' ' + abstract),
                    })
            except Exception as e:
                logger.error(f"DOU search error for '{query}': {e}")
                continue

        return resultados

    # ===================== FONTE 3: CMED DB =====================
    async def _buscar_cmed_db(self, termo: str) -> List[Dict]:
        """Busca na lista CMED de medicamentos em risco de desabastecimento (cache)."""
        regex = re.compile(re.escape(termo), re.IGNORECASE)
        cursor = self.db.anvisa_alerts.find(
            {"$and": [
                {"is_cmed": True},
                {"$or": [
                    {"medicamento_detectado": regex},
                    {"principio_ativo": regex},
                    {"titulo": regex},
                ]}
            ]},
            {"_id": 0}
        ).limit(10)
        results = await cursor.to_list(length=10)
        for r in results:
            r['fonte_busca'] = 'CMED'
        return results

    # ===================== FONTE 4: NOTÍCIAS ANVISA =====================
    async def _buscar_noticias_anvisa(self, session, termo: str) -> List[Dict]:
        """Busca no portal de notícias da ANVISA."""
        resultados = []
        encoded = urllib.parse.quote(termo)
        url = f'https://www.gov.br/anvisa/pt-br/assuntos/noticias-anvisa?SearchableText={encoded}'

        try:
            async with session.get(url) as resp:
                if resp.status != 200:
                    return []
                html = await resp.text()

            soup = BeautifulSoup(html, 'html.parser')
            lista = soup.find('ul', class_='noticias')
            if not lista:
                return []

            termo_lower = termo.lower()
            for li in lista.find_all('li', recursive=False)[:10]:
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

                    # Filter: check if termo appears in title or description
                    full_text = (titulo + ' ' + descricao).lower()
                    termo_lower = termo.lower()
                    # Accept if any word (3+ chars) of the search term is in the text
                    words = [w for w in termo_lower.split() if len(w) >= 3]
                    if words and not any(w in full_text for w in words):
                        continue

                    resultados.append({
                        'titulo': titulo,
                        'link': link,
                        'data_publicacao': data_pub,
                        'descricao': descricao,
                        'fonte': 'Notícias ANVISA',
                        'fonte_busca': 'Notícias ANVISA',
                        'tipo_alerta': self._detectar_tipo_alerta(titulo + ' ' + descricao),
                    })
                except Exception:
                    continue
        except Exception as e:
            logger.error(f"ANVISA notícias search error: {e}")

        return resultados

    # ===================== FONTE 5: ANVISALEGIS =====================
    async def _buscar_legislacao_anvisa(self, session, termo: str) -> List[Dict]:
        """Busca no AnvisaLegis por Votos DICOL, RDCs e INs sobre o medicamento."""
        resultados = []
        encoded = urllib.parse.quote(termo)

        # Try the DataLegis search endpoint
        url = f'https://antigo.anvisa.gov.br/legislacao#/visualizar/votos?q={encoded}'

        # The AnvisaLegis is a SPA, so we try the underlying API
        api_urls = [
            f'https://anvisalegis.datalegis.net/action/ActionDatalegis.php?acao=buscarDocumentos&termo={encoded}&cod_modulo=310',
            f'https://anvisalegis.datalegis.net/action/ActionDatalegis.php?acao=buscarDocumentos&termo={encoded}&tipo_ato=Voto',
        ]

        for api_url in api_urls:
            try:
                async with session.get(api_url, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                    if resp.status != 200:
                        continue
                    content_type = resp.headers.get('Content-Type', '')
                    if 'json' in content_type:
                        import json
                        data = await resp.json()
                        if isinstance(data, list):
                            for item in data[:10]:
                                resultados.append({
                                    'titulo': item.get('titulo', item.get('ementa', 'Documento AnvisaLegis')),
                                    'descricao': item.get('ementa', ''),
                                    'link': item.get('url', url),
                                    'data_publicacao': item.get('data_publicacao', ''),
                                    'fonte': 'AnvisaLegis',
                                    'fonte_busca': 'AnvisaLegis',
                                    'tipo_documento': item.get('tipo_ato', 'Legislação'),
                                    'tipo_alerta': 'regulamentação',
                                })
                    else:
                        html = await resp.text()
                        soup = BeautifulSoup(html, 'html.parser')
                        for link_el in soup.find_all('a', href=True)[:10]:
                            text = link_el.get_text(strip=True)
                            if termo.lower()[:4] in text.lower() and len(text) > 15:
                                href = link_el['href']
                                if not href.startswith('http'):
                                    href = f'https://anvisalegis.datalegis.net{href}'
                                resultados.append({
                                    'titulo': text,
                                    'link': href,
                                    'fonte': 'AnvisaLegis',
                                    'fonte_busca': 'AnvisaLegis',
                                    'tipo_alerta': 'regulamentação',
                                })
            except Exception as e:
                logger.debug(f"AnvisaLegis API error: {e}")
                continue

        # Fallback: search DOU for votos specifically
        if not resultados:
            try:
                query = f'voto anvisa {termo}'
                encoded_q = urllib.parse.quote(query)
                url_dou = f'https://www.in.gov.br/consulta/-/buscar/dou?q={encoded_q}&s=todos&exactDate=ano'
                async with session.get(url_dou) as resp:
                    if resp.status == 200:
                        html = await resp.text()
                        import json
                        match = re.search(r'var\s+jsonArray\s*=\s*(\[.+?\]);\s*\n', html, re.DOTALL)
                        if match:
                            items = json.loads(match.group(1))
                            for item in items[:5]:
                                titulo = item.get('title', '')
                                if termo.lower()[:4] in titulo.lower() or termo.lower()[:4] in item.get('abstract', '').lower():
                                    href = item.get('urlTitle', '')
                                    link = f"https://www.in.gov.br/web/dou/-/{href}" if href else ''
                                    resultados.append({
                                        'titulo': titulo,
                                        'descricao': item.get('abstract', ''),
                                        'link': link,
                                        'data_publicacao': item.get('pubDate', ''),
                                        'fonte': 'DOU/Votos',
                                        'fonte_busca': 'DOU/Votos',
                                        'tipo_documento': 'Voto/Legislação',
                                        'tipo_alerta': 'regulamentação',
                                    })
            except Exception as e:
                logger.debug(f"DOU votos search error: {e}")

        return resultados

    # ===================== HELPERS =====================
    def _detectar_tipo_alerta(self, texto: str) -> str:
        texto_lower = texto.lower()
        if any(kw in texto_lower for kw in ['importação excepcional', 'importação de medicamento', 'autorização de importação']):
            return 'importação excepcional'
        if any(kw in texto_lower for kw in ['decisão judicial', 'cumprimento de decisão', 'tutela']):
            return 'decisão judicial'
        if any(kw in texto_lower for kw in ['desabastecimento', 'falta de medicamento', 'ruptura']):
            return 'desabastecimento'
        if any(kw in texto_lower for kw in ['descontinuação', 'descontinuado', 'interrupção']):
            return 'descontinuação'
        if any(kw in texto_lower for kw in ['resolução-re', 'resolucao-re', 'rdc', 'instrução normativa']):
            return 'regulamentação'
        if any(kw in texto_lower for kw in ['voto', 'dicol', 'diretoria colegiada']):
            return 'regulamentação'
        return 'informativo'

    def _classificar_risco(self, item: Dict) -> str:
        texto = (item.get('titulo', '') + ' ' + item.get('descricao', '')).lower()
        if any(kw in texto for kw in ['alto risco', 'desabastecimento', 'importação excepcional', 'decisão judicial']):
            return 'ALTO'
        if any(kw in texto for kw in ['resolução-re', 'resolucao-re', 'risco', 'descontinuação', 'interrupção', 'voto', 'autorização']):
            return 'MÉDIO'
        return 'BAIXO'


_service = None

def get_medicamento_search_service(db):
    global _service
    if _service is None:
        _service = MedicamentoSearchService(db)
    return _service
