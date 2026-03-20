"""
Serviço de busca inteligente de medicamento na Janela ANVISA v2.
Regras DAMA de Priorização Dinâmica:
- Corte temporal: ocultar resultados anteriores a 01/01/2025
- Tag [RECENTE] para documentos 2026
- Prioridade dinâmica: movimentação últimos 30-90 dias + keywords
- Obsolescência: sem movimentação > 6 meses perde prioridade
- DOU busca por frases exatas: "[NOME] desabastecimento", "[NOME] dispensa de licitação"
- PNCP detecção de Deserto/Fracassado → JANELA ABERTA

Fontes:
1. DOU (Diário Oficial da União)
2. CMED risco de desabastecimento (cache MongoDB)
3. Alertas ANVISA existentes no banco
4. Notícias ANVISA (gov.br)
5. PNCP - Licitações Desertas/Fracassadas
6. ANVISA Descontinuação de medicamentos
"""
import re
import json
import logging
import urllib.parse
import aiohttp
from datetime import datetime, timezone, timedelta
from typing import Dict, List
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

# Keywords de prioridade dinâmica
KW_PRIORIDADE = [
    'desabastecimento', 'indisponibilidade', 'excepcionalidade',
    'importação excepcional', 'falta de medicamento', 'descontinuação',
    'ruptura de estoque', 'deserto', 'fracassado', 'dispensa emergencial',
    'dispensa de licitação', 'decisão judicial', 'tutela',
]

CUTOFF_DATE = datetime(2025, 1, 1, tzinfo=timezone.utc)
RECENTE_CUTOFF = datetime(2026, 1, 1, tzinfo=timezone.utc)
OBSOLETE_MONTHS = 6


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
        """Busca completa com priorização dinâmica DAMA."""
        termo = medicamento.strip()
        if not termo:
            return {"resultados": [], "total": 0, "fontes_consultadas": []}

        resultados = []
        fontes = []

        async with aiohttp.ClientSession(timeout=self.timeout, headers=self.headers) as session:
            # 1. DOU - Busca por frases exatas
            try:
                dou_results = await self._buscar_dou(session, termo)
                resultados.extend(dou_results)
                fontes.append({"nome": "DOU - Diário Oficial da União", "total": len(dou_results), "status": "ok"})
            except Exception as e:
                logger.error(f"Erro busca DOU: {e}")
                fontes.append({"nome": "DOU - Diário Oficial da União", "total": 0, "status": "erro"})

            # 2. Base de Alertas GSM
            try:
                db_results = await self._buscar_alertas_db(termo)
                resultados.extend(db_results)
                fontes.append({"nome": "Base de Alertas GSM", "total": len(db_results), "status": "ok"})
            except Exception as e:
                logger.error(f"Erro busca DB: {e}")
                fontes.append({"nome": "Base de Alertas GSM", "total": 0, "status": "erro"})

            # 3. CMED risco
            try:
                cmed_results = await self._buscar_cmed_db(termo)
                resultados.extend(cmed_results)
                fontes.append({"nome": "CMED - Risco de Desabastecimento", "total": len(cmed_results), "status": "ok"})
            except Exception as e:
                logger.error(f"Erro busca CMED: {e}")
                fontes.append({"nome": "CMED - Risco de Desabastecimento", "total": 0, "status": "erro"})

            # 4. Notícias ANVISA
            try:
                noticias = await self._buscar_noticias_anvisa(session, termo)
                resultados.extend(noticias)
                fontes.append({"nome": "Notícias ANVISA", "total": len(noticias), "status": "ok"})
            except Exception as e:
                logger.error(f"Erro busca notícias: {e}")
                fontes.append({"nome": "Notícias ANVISA", "total": 0, "status": "erro"})

            # 5. PNCP - Deserto/Fracassado
            try:
                pncp_results = await self._buscar_pncp_deserto(session, termo)
                resultados.extend(pncp_results)
                fontes.append({"nome": "PNCP - Licitações Desertas/Fracassadas", "total": len(pncp_results), "status": "ok"})
            except Exception as e:
                logger.error(f"Erro busca PNCP deserto: {e}")
                fontes.append({"nome": "PNCP - Licitações Desertas/Fracassadas", "total": 0, "status": "erro"})

            # 6. ANVISA Descontinuação
            try:
                desc_results = await self._buscar_descontinuacao(session, termo)
                resultados.extend(desc_results)
                fontes.append({"nome": "ANVISA - Descontinuação", "total": len(desc_results), "status": "ok"})
            except Exception as e:
                logger.error(f"Erro busca descontinuação: {e}")
                fontes.append({"nome": "ANVISA - Descontinuação", "total": 0, "status": "erro"})

        # Dedup
        seen = set()
        deduped = []
        for r in resultados:
            key = r.get('titulo', '')[:60].upper()
            if key and key not in seen:
                seen.add(key)
                deduped.append(r)

        # Aplicar regras DAMA
        now = datetime.now(timezone.utc)
        processed = []
        for r in deduped:
            parsed_date = self._parse_date(r.get('data_publicacao', ''))
            r['_parsed_date'] = parsed_date

            # Regra de corte: ocultar pre-2025
            if parsed_date and parsed_date < CUTOFF_DATE:
                r['_oculto'] = True
                continue

            # Tag RECENTE para 2026+
            if parsed_date and parsed_date >= RECENTE_CUTOFF:
                r['tag_recente'] = True
            else:
                r['tag_recente'] = False

            # Obsolescência: sem movimentação > 6 meses
            if parsed_date:
                months_ago = (now - parsed_date).days / 30
                r['_obsoleto'] = months_ago > OBSOLETE_MONTHS
            else:
                r['_obsoleto'] = False

            # Classificar risco
            r['risco'] = self._classificar_risco(r)

            # Prioridade dinâmica: keywords + recência
            r['_prioridade'] = self._calcular_prioridade(r, now)

            processed.append(r)

        # Ordenar: prioridade (menor = melhor) → data desc
        processed.sort(key=lambda x: (
            x.get('_prioridade', 99),
            -(x.get('_parsed_date') or datetime.min.replace(tzinfo=timezone.utc)).timestamp(),
        ))

        # Limpar campos internos
        janela_aberta = False
        for r in processed:
            r.pop('_parsed_date', None)
            r.pop('_prioridade', None)
            r.pop('_obsoleto', None)
            r.pop('_oculto', None)
            if r.get('janela_aberta_detectada'):
                janela_aberta = True

        return {
            "medicamento_buscado": termo,
            "resultados": processed,
            "total": len(processed),
            "fontes_consultadas": fontes,
            "janela_aberta": janela_aberta,
            "filtro_temporal": ">=2025",
        }

    # ===================== FONTE 1: DOU =====================
    async def _buscar_dou(self, session, termo: str) -> List[Dict]:
        """Busca no DOU com frases exatas estratégicas."""
        resultados = []
        queries = [
            termo,
            f'{termo} desabastecimento',
            f'{termo} dispensa de licitação',
        ]

        for query in queries:
            try:
                encoded = urllib.parse.quote(query)
                url = f'https://www.in.gov.br/consulta/-/buscar/dou?q={encoded}&s=todos&exactDate=ano'
                async with session.get(url) as resp:
                    if resp.status != 200:
                        continue
                    html = await resp.text()

                items = self._extract_dou_json(html)
                for item in items[:12]:
                    titulo = item.get('title', '').strip()
                    if not titulo or len(titulo) < 10:
                        continue

                    href = item.get('urlTitle', '')
                    link = f"https://www.in.gov.br/web/dou/-/{href}" if href else ''
                    abstract = item.get('abstract', '') or ''

                    resultados.append({
                        'titulo': titulo,
                        'descricao': abstract if abstract else f'Publicação DOU sobre {termo}',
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

        return resultados

    def _extract_dou_json(self, html: str) -> list:
        """Extrai JSON de resultados do DOU (suporta formato antigo e novo)."""
        # Formato antigo: var jsonArray = [...]
        match = re.search(r'var\s+jsonArray\s*=\s*(\[.+?\]);\s*\n', html, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except Exception:
                pass

        # Formato novo: array JSON em script tags
        scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.DOTALL)
        for s in scripts:
            arr_match = re.search(r'\[\s*\{.*?"title".*?"urlTitle".*?\}\s*\]', s, re.DOTALL)
            if arr_match:
                try:
                    return json.loads(arr_match.group(0))
                except Exception:
                    continue
        return []

    # ===================== FONTE 2: DB ALERTAS =====================
    async def _buscar_alertas_db(self, termo: str) -> List[Dict]:
        regex = re.compile(re.escape(termo), re.IGNORECASE)
        cursor = self.db.anvisa_alerts.find(
            {"$or": [
                {"medicamento_detectado": regex},
                {"principio_ativo": regex},
                {"titulo": regex},
                {"medicamento": regex},
            ]},
            {"_id": 0}
        ).sort("coletado_em", -1).limit(20)
        results = await cursor.to_list(length=20)
        for r in results:
            r['fonte_busca'] = 'Base GSM'
        return results

    # ===================== FONTE 3: CMED DB =====================
    async def _buscar_cmed_db(self, termo: str) -> List[Dict]:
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

            words = [w.lower() for w in termo.split() if len(w) >= 3]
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

                    full = (titulo + ' ' + descricao).lower()
                    if words and not any(w in full for w in words):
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
            logger.error(f"ANVISA notícias search: {e}")

        return resultados

    # ===================== FONTE 5: PNCP DESERTO/FRACASSADO =====================
    async def _buscar_pncp_deserto(self, session, termo: str) -> List[Dict]:
        """
        Busca licitações no PNCP para detectar sinais de JANELA ABERTA:
        - Contratação Direta / Dispensa (indica desabastecimento)
        - Palavras-chave: deserto, fracassado, revogado, emergencial
        """
        resultados = []
        encoded = urllib.parse.quote(termo)
        url = f'https://pncp.gov.br/api/search/?q={encoded}&tipos_documento=edital&pagina=1&tam_pagina=30'

        try:
            headers = {**self.headers, 'Accept': 'application/json'}
            async with session.get(url, headers=headers) as resp:
                if resp.status != 200:
                    return []
                data = await resp.json()

            items = data.get('items', [])

            for item in items[:30]:
                title = item.get('title', '')
                desc = item.get('description', '')
                full = (title + ' ' + desc).lower()
                created = item.get('createdAt', '')[:10]

                # Verificar relevância do medicamento
                if termo.lower()[:4] not in full:
                    continue

                # Detect patterns indicating JANELA ABERTA
                is_contratacao_direta = 'contratação direta' in full or 'contratacao direta' in full
                is_dispensa = 'dispensa' in full
                is_deserto = 'deserto' in full or 'desert' in full
                is_fracassado = 'fracassado' in full or 'fracass' in full
                is_emergencial = 'emergencial' in full or 'emergência' in full or 'emergencia' in full

                if not any([is_contratacao_direta, is_dispensa, is_deserto, is_fracassado, is_emergencial]):
                    continue

                # Build PNCP link
                orgao_cnpj = item.get('orgao_cnpj', '')
                ano = item.get('ano', '')
                seq = item.get('numero_sequencial', '')
                link_pncp = ''
                if orgao_cnpj and ano and seq:
                    link_pncp = f'https://pncp.gov.br/app/editais/{orgao_cnpj}/{ano}/{seq}'
                elif item.get('item_url'):
                    link_pncp = item['item_url']
                    if not link_pncp.startswith('http'):
                        link_pncp = f'https://pncp.gov.br{link_pncp}'

                # Classify
                if is_deserto or is_fracassado:
                    status_text = 'DESERTO/FRACASSADO'
                    tipo_alerta = 'janela aberta'
                    janela = True
                elif is_emergencial:
                    status_text = 'DISPENSA EMERGENCIAL'
                    tipo_alerta = 'janela aberta'
                    janela = True
                elif is_contratacao_direta:
                    status_text = 'CONTRATAÇÃO DIRETA'
                    tipo_alerta = 'dispensa'
                    janela = True
                else:
                    status_text = 'DISPENSA'
                    tipo_alerta = 'dispensa'
                    janela = False

                resultados.append({
                    'titulo': f'{status_text} - {title[:80]}',
                    'descricao': desc[:250],
                    'link': link_pncp,
                    'data_publicacao': created,
                    'fonte': 'PNCP',
                    'fonte_busca': f'PNCP {status_text}',
                    'tipo_alerta': tipo_alerta,
                    'tipo_documento': f'Licitação {status_text}',
                    'janela_aberta_detectada': janela,
                    'situacao_licitacao': status_text,
                })

        except Exception as e:
            logger.error(f"PNCP deserto search: {e}")

        return resultados

    # ===================== FONTE 6: ANVISA DESCONTINUAÇÃO =====================
    async def _buscar_descontinuacao(self, session, termo: str) -> List[Dict]:
        """Busca na página ANVISA de descontinuação de medicamentos."""
        resultados = []
        url = 'https://www.gov.br/anvisa/pt-br/assuntos/medicamentos/descontinuacao-de-medicamentos'

        try:
            async with session.get(url) as resp:
                if resp.status != 200:
                    return []
                html = await resp.text()

            soup = BeautifulSoup(html, 'html.parser')
            content = soup.find('div', id='content-core') or soup.find('article') or soup
            text = content.get_text(separator='\n', strip=True)

            if termo.lower() in text.lower():
                # Extract relevant paragraph
                lines = text.split('\n')
                relevant = []
                for line in lines:
                    if termo.lower() in line.lower():
                        relevant.append(line.strip())

                if relevant:
                    resultados.append({
                        'titulo': f'{termo} - Descontinuação ANVISA detectada',
                        'descricao': ' | '.join(relevant[:3])[:300],
                        'link': url,
                        'fonte': 'ANVISA',
                        'fonte_busca': 'ANVISA Descontinuação',
                        'tipo_alerta': 'descontinuação',
                        'risco': 'ALTO',
                    })
        except Exception as e:
            logger.error(f"ANVISA descontinuação search: {e}")

        return resultados

    # ===================== HELPERS =====================
    def _parse_date(self, date_str: str):
        """Parse date from various formats."""
        if not date_str:
            return None
        # Try common formats
        for fmt in [
            '%d/%m/%Y', '%Y-%m-%d', '%d/%m/%Y %H:%M',
            '%Y-%m-%dT%H:%M:%S', '%Y-%m-%dT%H:%M:%S.%f',
            '%Y-%m-%dT%H:%M:%S%z', '%Y-%m-%dT%H:%M:%S.%f%z',
        ]:
            try:
                dt = datetime.strptime(date_str[:len(date_str)], fmt)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt
            except (ValueError, TypeError):
                continue

        # Try extract year
        year_match = re.search(r'(20\d{2})', date_str)
        if year_match:
            try:
                return datetime(int(year_match.group(1)), 6, 15, tzinfo=timezone.utc)
            except Exception:
                pass
        return None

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
        if any(kw in texto_lower for kw in ['deserto', 'fracassado']):
            return 'janela aberta'
        if any(kw in texto_lower for kw in ['resolução-re', 'resolucao-re', 'rdc', 'instrução normativa']):
            return 'regulamentação'
        if any(kw in texto_lower for kw in ['dispensa', 'emergencial']):
            return 'dispensa'
        return 'informativo'

    def _classificar_risco(self, item: Dict) -> str:
        texto = (item.get('titulo', '') + ' ' + item.get('descricao', '')).lower()
        tipo = item.get('tipo_alerta', '').lower()

        # Janela aberta = sempre ALTO
        if tipo == 'janela aberta' or item.get('janela_aberta_detectada'):
            return 'ALTO'
        if any(kw in texto for kw in ['alto risco', 'desabastecimento', 'importação excepcional', 'decisão judicial', 'descontinuação', 'deserto', 'fracassado']):
            return 'ALTO'
        if any(kw in texto for kw in ['resolução-re', 'resolucao-re', 'risco', 'voto', 'autorização', 'dispensa']):
            return 'MÉDIO'
        return 'BAIXO'

    def _calcular_prioridade(self, item: Dict, now: datetime) -> int:
        """
        Calcula prioridade dinâmica (menor = mais prioritário).
        Regras:
        - Keywords de prioridade + últimos 90 dias → 0 (máxima)
        - Keywords + 2025/2026 → 1
        - RECENTE sem keywords → 2
        - Normal → 3
        - Obsoleto (>6 meses sem movimentação) → 4
        """
        texto = (item.get('titulo', '') + ' ' + item.get('descricao', '')).lower()
        has_keyword = any(kw in texto for kw in KW_PRIORIDADE)
        parsed = item.get('_parsed_date')
        is_recente = item.get('tag_recente', False)
        is_obsoleto = item.get('_obsoleto', False)

        # Janela aberta = sempre máxima
        if item.get('janela_aberta_detectada'):
            return 0

        if has_keyword and parsed:
            days_ago = (now - parsed).days
            if days_ago <= 90:
                return 0  # Máxima
            if days_ago <= 365:
                return 1

        if is_recente:
            return 1 if has_keyword else 2

        if is_obsoleto:
            return 4

        return 3 if not has_keyword else 2


_service = None

def get_medicamento_search_service(db):
    global _service
    if _service is None:
        _service = MedicamentoSearchService(db)
    return _service
