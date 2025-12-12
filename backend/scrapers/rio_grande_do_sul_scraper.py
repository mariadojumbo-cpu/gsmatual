"""
Scraper para Portal de Compras Eletrônicas do Rio Grande do Sul usando Playwright
URL: https://www.compras.rs.gov.br

Estratégia:
- Navegação com Playwright (browser real para JavaScript)
- Busca via endpoint /editais/pesquisar?e={termo}
- Navegação dupla: Lista → Detalhes → PDF
- Extração de metadados completos conforme especificação

Metadados MANDATÓRIOS:
- titulo_licitacao
- orgao_licitante
- modalidade (Pregão Eletrônico, Concorrência, etc.)
- numero_processo
- data_abertura/data_limite
- estado_uf (RS)
- status_aquisicao
- link_documento (PDF direto via NAVEGAÇÃO DUPLA)

Portal: Compras Eletrônicas RS (CELIC)
Órgão: Subsecretaria Central de Licitações - Governo do RS

Criado: Dezembro 2024/2025
"""

from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
from datetime import datetime
import logging
import asyncio
import re
import uuid

logger = logging.getLogger(__name__)


class RioGrandeDoSulScraper:
    """
    Scraper para Portal de Compras Eletrônicas do RS - COM PLAYWRIGHT
    
    Portal: https://www.compras.rs.gov.br
    Sistema: Compras Eletrônicas RS (CELIC)
    Modalidades: Pregão Eletrônico, Concorrência, Dispensa
    Tecnologia: Playwright (navegador real para JavaScript)
    """
    
    def __init__(self):
        self.base_url = 'https://www.compras.rs.gov.br'
        self.search_url = f'{self.base_url}/editais/pesquisar'
        
        self.estado = 'RS'
        self.fonte = 'Compras Eletrônicas RS (CELIC)'
        
        # Headers e configurações
        self.user_agent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    
    async def buscar_licitacoes(
        self, 
        termo_busca: str = None, 
        apenas_futuras: bool = False, 
        limit: int = 20
    ) -> List[Dict]:
        """
        Busca licitações no Portal de Compras RS - MÉTODO ASSÍNCRONO COM PLAYWRIGHT
        
        Args:
            termo_busca: Termo para filtrar (ex: 'insulina', 'medicamento', 'saude')
            apenas_futuras: Se True, retorna apenas licitações futuras
            limit: Número máximo de resultados
            
        Returns:
            Lista de dicionários com dados das licitações
        """
        resultados = []
        
        try:
            logger.info(f"🔍 [RS] Iniciando busca: '{termo_busca or 'geral'}'")
            
            async with async_playwright() as p:
                browser = await p.chromium.launch(
                    headless=True,
                    args=['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage']
                )
                context = await browser.new_context(
                    user_agent=self.user_agent,
                    viewport={'width': 1920, 'height': 1080}
                )
                page = await context.new_page()
                
                try:
                    # ETAPA 1: Construir URL de busca
                    search_params = f'?e={termo_busca}' if termo_busca else ''
                    url = f'{self.search_url}{search_params}'
                    
                    logger.info(f"  🌐 Acessando: {url}")
                    await page.goto(url, wait_until='networkidle', timeout=30000)
                    await asyncio.sleep(3)
                    
                    # ETAPA 2: Extrair lista de editais
                    logger.info("  📋 Extraindo lista de editais...")
                    editais = await self._extrair_lista_editais(page)
                    
                    logger.info(f"  ✅ Encontrados {len(editais)} editais")
                    
                    # ETAPA 3: Processar cada edital (NAVEGAÇÃO DUPLA)
                    for idx, edital_info in enumerate(editais[:limit], 1):
                        try:
                            logger.info(f"    📄 [{idx}/{min(len(editais), limit)}] Processando: {edital_info.get('titulo', 'N/A')[:50]}...")
                            
                            # Navegar para página de detalhes
                            licitacao = await self._extrair_detalhes_edital(
                                page,
                                edital_info['url'],
                                edital_info
                            )
                            
                            if licitacao:
                                # Filtrar por data se solicitado
                                if apenas_futuras:
                                    data_final = licitacao.get('data_final')
                                    if data_final and isinstance(data_final, datetime):
                                        if data_final < datetime.now():
                                            logger.debug("    ⏭️ Pulando edital encerrado")
                                            continue
                                
                                resultados.append(licitacao)
                                logger.info("    ✅ Edital processado com sucesso")
                            
                            # Rate limiting
                            await asyncio.sleep(1.5)
                            
                        except Exception as e:
                            logger.error(f"    ❌ Erro ao processar edital {idx}: {str(e)}")
                            continue
                    
                    logger.info(f"🎯 [RS] Total processado: {len(resultados)} licitações válidas")
                    
                finally:
                    await browser.close()
            
            return resultados
            
        except Exception as e:
            logger.error(f"❌ [RS] Erro geral na busca: {str(e)}")
            import traceback
            logger.debug(traceback.format_exc())
            return []
    
    async def _extrair_lista_editais(self, page) -> List[Dict]:
        """
        Extrai lista de editais da página de resultados
        
        Args:
            page: Playwright page object
            
        Returns:
            Lista de dicts com url, titulo e dados básicos
        """
        editais = []
        
        try:
            content = await page.content()
            soup = BeautifulSoup(content, 'html.parser')
            
            # Buscar tabela de resultados
            table = soup.find('table')
            
            if table:
                rows = table.find_all('tr')
                
                for row in rows[1:]:  # Pular header
                    cells = row.find_all('td')
                    if not cells:
                        continue
                    
                    # Extrair dados das células
                    dados = {}
                    for idx, cell in enumerate(cells):
                        texto = cell.get_text(strip=True)
                        dados[f'col_{idx}'] = texto
                    
                    # Buscar link do edital
                    link = row.find('a', href=True)
                    if link:
                        href = link.get('href', '')
                        
                        if href and '/editais/' in href:
                            url = href if href.startswith('http') else f'{self.base_url}{href}'
                            titulo = link.get_text(strip=True) or dados.get('col_0', 'Edital')
                            
                            editais.append({
                                'url': url,
                                'titulo': titulo[:200],
                                'dados_linha': dados
                            })
            
            # Fallback: buscar links de editais diretamente
            if not editais:
                logger.debug("  🔄 Usando fallback para extrair editais...")
                all_links = soup.find_all('a', href=True)
                
                for link in all_links:
                    href = link.get('href', '')
                    
                    if '/editais/' in href and '/pesquisar' not in href:
                        url = href if href.startswith('http') else f'{self.base_url}{href}'
                        titulo = link.get_text(strip=True) or 'Edital'
                        
                        if url not in [e['url'] for e in editais]:
                            editais.append({
                                'url': url,
                                'titulo': titulo[:200],
                                'dados_linha': {}
                            })
            
            return editais
            
        except Exception as e:
            logger.error(f"  ❌ Erro ao extrair lista: {str(e)}")
            return []
    
    async def _extrair_detalhes_edital(
        self,
        page,
        url: str,
        edital_info: Dict
    ) -> Optional[Dict]:
        """
        Navega para página de detalhes e extrai metadados completos - COM PLAYWRIGHT
        Implementa NAVEGAÇÃO DUPLA para obter link direto do PDF
        
        Args:
            page: Playwright page object
            url: URL da página de detalhes
            edital_info: Dados básicos já extraídos
            
        Returns:
            Dict com dados completos ou None
        """
        try:
            logger.debug(f"      🔍 Acessando detalhes: {url[:80]}...")
            
            await page.goto(url, wait_until='networkidle', timeout=20000)
            await asyncio.sleep(2)
            
            content = await page.content()
            soup = BeautifulSoup(content, 'html.parser')
            
            # Extrair metadados da página
            dados = self._extrair_metadados_pagina(soup, edital_info.get('titulo', ''))
            
            # Extrair link do PDF (NAVEGAÇÃO DUPLA)
            link_documento = self._extrair_link_pdf(soup)
            
            # Extrair número do edital da URL
            numero_edital = self._extrair_numero_url(url)
            
            return {
                'id': str(uuid.uuid4()),
                
                # CAMPOS MANDATÓRIOS
                'titulo_licitacao': dados.get('titulo', edital_info.get('titulo', 'Sem título'))[:200],
                'medicamento': self._extrair_medicamento(dados.get('objeto', '') + ' ' + dados.get('titulo', '')),
                'estado': self.estado,
                'estado_uf': self.estado,
                'orgao_licitante': dados.get('orgao', 'Governo do RS'),
                'status': dados.get('status', 'Em Licitação'),
                'status_aquisicao': dados.get('status', 'Em Licitação'),
                'modalidade': dados.get('modalidade', 'Pregão Eletrônico'),
                'numero_processo': dados.get('numero_processo', numero_edital),
                
                # Datas
                'data_referencia': datetime.now(),
                'data_abertura': dados.get('data_abertura'),
                'data_inicial': dados.get('data_abertura'),
                'data_final': dados.get('data_final'),
                'data_limite': dados.get('data_final'),
                'data_publicacao': dados.get('data_publicacao'),
                
                # Links (NAVEGAÇÃO DUPLA)
                'link_origem': url,
                'link_documento': link_documento,
                
                # Metadados expandidos
                'fonte_nome': self.fonte,
                'fonte_id': f'rs-celic-{numero_edital}',
                'numero_pregao': dados.get('numero_processo', numero_edital),
                'uasg': None,
                'esfera': 'Estadual',
                'objeto': dados.get('objeto', edital_info.get('titulo', ''))[:500],
                
                # Itens
                'itens': [],
                
                # Metadados extras
                'tags': self._extrair_tags(dados.get('objeto', '') + ' ' + dados.get('titulo', '')),
                'is_mock': False,
                'fonte': 'RS'
            }
            
        except PlaywrightTimeout:
            logger.warning("      ⏱️ Timeout ao acessar detalhes")
            return None
        except Exception as e:
            logger.error(f"      ❌ Erro ao extrair detalhes: {str(e)}")
            return None
    
    def _extrair_metadados_pagina(self, soup: BeautifulSoup, titulo_fallback: str) -> Dict:
        """Extrai metadados da página de detalhes do edital"""
        dados = {
            'titulo': titulo_fallback,
            'orgao': 'Governo do RS',
            'modalidade': 'Pregão Eletrônico',
            'status': 'Em Licitação',
            'numero_processo': None,
            'data_abertura': None,
            'data_final': None,
            'data_publicacao': None,
            'objeto': None
        }
        
        try:
            page_text = soup.get_text()
            
            # Extrair título/objeto
            h1 = soup.find('h1')
            if h1:
                dados['titulo'] = h1.get_text(strip=True)[:200]
            
            # Buscar informações em tabelas de detalhes
            tables = soup.find_all('table')
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['th', 'td'])
                    if len(cells) >= 2:
                        label = cells[0].get_text(strip=True).lower()
                        value = cells[1].get_text(strip=True)
                        
                        if 'órgão' in label or 'unidade' in label or 'central' in label:
                            dados['orgao'] = value[:200]
                        elif 'modalidade' in label:
                            dados['modalidade'] = value
                        elif 'objeto' in label or 'descrição' in label:
                            dados['objeto'] = value[:500]
                        elif 'situação' in label or 'status' in label:
                            dados['status'] = self._normalizar_status(value)
                        elif 'número' in label or 'processo' in label or 'edital' in label:
                            dados['numero_processo'] = value
                        elif 'abertura' in label or 'início' in label:
                            dados['data_abertura'] = self._parse_date(value)
                        elif 'encerramento' in label or 'limite' in label or 'final' in label:
                            dados['data_final'] = self._parse_date(value)
                        elif 'publicação' in label:
                            dados['data_publicacao'] = self._parse_date(value)
            
            # Extrair usando regex do texto completo
            if not dados['numero_processo']:
                match = re.search(r'(?:edital|pregão|processo)[:\s]*n?º?\s*(\d+[/-]?\d*[/-]?\d*)', page_text, re.IGNORECASE)
                if match:
                    dados['numero_processo'] = match.group(1)
            
            # Extrair modalidade
            modalidades = ['Pregão Eletrônico', 'Pregão Presencial', 'Concorrência', 'Tomada de Preços', 
                          'Convite', 'Dispensa de Licitação', 'Inexigibilidade']
            for mod in modalidades:
                if mod.lower() in page_text.lower():
                    dados['modalidade'] = mod
                    break
            
            # Extrair objeto se não encontrado
            if not dados['objeto']:
                match = re.search(r'(?:objeto|descrição)[:\s]+([^\n<]{30,500})', page_text, re.IGNORECASE)
                if match:
                    dados['objeto'] = match.group(1).strip()
            
            return dados
            
        except Exception as e:
            logger.debug(f"      ⚠️ Erro ao extrair metadados: {str(e)}")
            return dados
    
    def _extrair_link_pdf(self, soup: BeautifulSoup) -> Optional[str]:
        """Extrai link direto para PDF do edital"""
        try:
            # Buscar links de PDF
            pdf_links = soup.find_all('a', href=lambda x: x and '.pdf' in x.lower())
            
            for link in pdf_links:
                href = link.get('href', '')
                texto = link.get_text(strip=True).lower()
                
                if any(kw in texto for kw in ['edital', 'download', 'baixar', 'documento']):
                    return self._construir_url_completa(href)
            
            # Buscar links com texto de download
            download_links = soup.find_all('a', href=True)
            for link in download_links:
                texto = link.get_text(strip=True).lower()
                href = link.get('href', '')
                
                if any(kw in texto for kw in ['edital', 'download', 'anexo', 'documento']):
                    if '.pdf' in href.lower() or 'download' in href.lower():
                        return self._construir_url_completa(href)
            
            # Se não encontrou, retornar primeiro PDF encontrado
            if pdf_links:
                return self._construir_url_completa(pdf_links[0].get('href', ''))
            
            return None
            
        except Exception as e:
            logger.debug(f"      ⚠️ Erro ao extrair PDF: {str(e)}")
            return None
    
    def _construir_url_completa(self, href: str) -> str:
        """Constrói URL completa a partir de href relativa ou absoluta"""
        if not href:
            return None
        
        if href.startswith('http'):
            return href
        elif href.startswith('/'):
            return f'{self.base_url}{href}'
        else:
            return f'{self.base_url}/{href}'
    
    def _extrair_numero_url(self, url: str) -> str:
        """Extrai número do edital da URL"""
        match = re.search(r'/editais/([^/]+)/(\d+)', url)
        if match:
            return f"{match.group(1)}-{match.group(2)}"
        
        match = re.search(r'/(\d+)', url)
        if match:
            return match.group(1)
        
        return str(uuid.uuid4())[:8]
    
    def _normalizar_status(self, status: str) -> str:
        """Normaliza status da licitação"""
        status_lower = status.lower()
        
        status_map = {
            'encerrada': 'Encerrada',
            'cancelada': 'Cancelada',
            'suspensa': 'Suspensa',
            'ativa': 'Ativa',
            'aberta': 'Ativa',
            'em andamento': 'Em Andamento',
            'homologada': 'Homologada',
            'adjudicada': 'Adjudicada',
            'deserta': 'Deserta',
            'fracassada': 'Fracassada'
        }
        
        for key, value in status_map.items():
            if key in status_lower:
                return value
        
        return 'Em Licitação'
    
    def _extrair_medicamento(self, texto: str) -> str:
        """Extrai nome do medicamento do texto"""
        if not texto:
            return 'Não especificado'
        
        texto_lower = texto.lower()
        
        medicamentos = [
            'insulina', 'canabidiol', 'adalimumabe', 'pembrolizumabe', 'infliximabe',
            'metformina', 'omeprazol', 'paracetamol', 'dipirona', 'amoxicilina',
            'azitromicina', 'losartana', 'atenolol', 'ibuprofeno', 'diclofenaco',
            'tramadol', 'morfina', 'clonazepam', 'sertralina', 'fluoxetina'
        ]
        
        for med in medicamentos:
            if med in texto_lower:
                return med.capitalize()
        
        if any(kw in texto_lower for kw in ['medicamento', 'fármaco', 'hospitalar', 'saúde']):
            return 'Medicamento (ver objeto)'
        
        return 'Não especificado'
    
    def _extrair_tags(self, texto: str) -> List[str]:
        """Extrai tags relevantes do texto"""
        texto_lower = texto.lower()
        tags = []
        
        if any(kw in texto_lower for kw in ['alto custo', 'especializado']):
            tags.append('alto_custo')
        if any(kw in texto_lower for kw in ['hospitalar', 'hospital']):
            tags.append('hospitalar')
        if any(kw in texto_lower for kw in ['urgente', 'emergência']):
            tags.append('urgente')
        if any(kw in texto_lower for kw in ['saúde', 'ses', 'secretaria de saúde']):
            tags.append('saude')
        
        return tags
    
    def _parse_date(self, texto: str) -> Optional[datetime]:
        """Parse de data em formato brasileiro"""
        if not texto:
            return None
        
        texto_limpo = re.sub(r'[^\d/\-:\s]', '', texto).strip()
        
        formatos = [
            '%d/%m/%Y %H:%M',
            '%d/%m/%Y',
            '%d-%m-%Y %H:%M',
            '%d-%m-%Y',
            '%Y-%m-%d'
        ]
        
        for formato in formatos:
            try:
                return datetime.strptime(texto_limpo.strip()[:16], formato)
            except ValueError:
                continue
        
        return None
    
    # Método de compatibilidade
    async def scrape(self, medicamento: str = None) -> List[Dict]:
        """Método de compatibilidade com interface padrão"""
        return await self.buscar_licitacoes(termo_busca=medicamento)
