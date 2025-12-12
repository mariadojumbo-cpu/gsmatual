"""
Scraper para Portal de Compras de Santa Catarina usando Playwright
URL: https://e-lic.sc.gov.br/portal/Mural.aspx

Estratégia:
- Navegação com Playwright (browser real para JavaScript pesado)
- Acesso direto ao Mural de licitações públicas
- Filtros: Modalidade, Situação, Objeto
- Navegação dupla: Lista (Mural) → Detalhes → PDF
- Extração de metadados completos conforme especificação

Metadados MANDATÓRIOS:
- titulo_licitacao
- orgao_licitante
- modalidade (Pregão Eletrônico, Compra Direta, Convite)
- numero_processo
- data_abertura/data_limite
- estado_uf (SC)
- status_aquisicao
- link_documento (PDF direto via NAVEGAÇÃO DUPLA)

Portal: Portal de Compras SC (CIASC)
Sistema: e-lic.sc.gov.br
Gerenciado por: Centro de Informática e Automação de Santa Catarina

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


class SantaCatarinaScraper:
    """
    Scraper para Portal de Compras de Santa Catarina - COM PLAYWRIGHT
    
    Portal: https://e-lic.sc.gov.br
    Sistema: Portal de Compras SC (CIASC)
    Modalidades: Pregão Eletrônico, Compra Direta, Convite
    Tecnologia: Playwright (navegador real para JavaScript)
    """
    
    def __init__(self):
        self.base_url = 'https://e-lic.sc.gov.br'
        self.mural_url = f'{self.base_url}/portal/Mural.aspx'
        
        self.estado = 'SC'
        self.fonte = 'Portal de Compras SC (CIASC)'
        
        # Headers e configurações
        self.user_agent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        
        # Mapeamento de ícones de situação para status
        self.status_map = {
            'ic_p_agendado': 'Agendado/Publicado',
            'ic_p_em_proposta': 'Em Proposta',
            'ic_p_abertura_propostas': 'Abertura de Propostas',
            'ic_p_disputa_lance': 'Em Disputa de Lances',
            'ic_p_negociacao': 'Negociação/Habilitação',
            'ic_p_homologado': 'Homologado',
            'ic_p_adjudicacao': 'Em Adjudicação',
            'ic_p_cancelado': 'Cancelado',
            'ic_p_suspenso': 'Suspenso',
            'ic_compra_deserto': 'Deserto',
            'ic_compra_fracassado': 'Fracassado',
            'ic_compra_anulado': 'Anulado',
            'ic_compra_revogado': 'Revogado',
            'ic_p_classificacao': 'Classificação de Propostas',
            'ic_p_recurso': 'Recursos',
            'ic_p_julgamento': 'Julgamento',
            'ic_p_sessao_encerrada': 'Sessão Encerrada',
            'ic_contrato': 'Com Contrato',
            'ic_cot_enc_pedido': 'Com Pedido',
            'ic_requisicao_rp_ativo': 'Com Registro de Preço'
        }
    
    async def buscar_licitacoes(
        self, 
        termo_busca: str = None, 
        apenas_futuras: bool = False, 
        limit: int = 20
    ) -> List[Dict]:
        """
        Busca licitações no Portal de Compras de Santa Catarina - MÉTODO ASSÍNCRONO COM PLAYWRIGHT
        
        Args:
            termo_busca: Termo para filtrar no campo Objeto (ex: 'insulina', 'medicamento', 'saude')
            apenas_futuras: Se True, retorna apenas licitações futuras/em andamento
            limit: Número máximo de resultados
            
        Returns:
            Lista de dicionários com dados das licitações
        """
        resultados = []
        
        try:
            logger.info(f"🔍 [SC] Iniciando busca: '{termo_busca or 'geral'}'")
            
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
                    # ETAPA 1: Acessar o Mural de Licitações
                    logger.info(f"  🌐 Acessando Mural de Licitações SC...")
                    await page.goto(self.mural_url, wait_until='networkidle', timeout=45000)
                    await asyncio.sleep(3)  # Aguardar JavaScript carregar
                    
                    # ETAPA 2: Aplicar filtros se necessário
                    if termo_busca:
                        logger.info(f"  ✍️ Aplicando filtro de objeto: {termo_busca}")
                        filtro_aplicado = await self._aplicar_filtro_objeto(page, termo_busca)
                        
                        if filtro_aplicado:
                            # Aguardar recarregamento após filtro
                            await asyncio.sleep(4)
                    
                    # Se apenas_futuras, filtrar por processos em andamento
                    if apenas_futuras:
                        logger.info("  📅 Filtrando apenas processos em andamento...")
                        await self._filtrar_em_andamento(page)
                        await asyncio.sleep(3)
                    
                    # ETAPA 3: Extrair lista de licitações do Mural
                    logger.info("  📋 Extraindo lista de licitações do Mural...")
                    licitacoes_lista = await self._extrair_lista_mural(page, termo_busca)
                    
                    logger.info(f"  ✅ Encontradas {len(licitacoes_lista)} licitações no Mural")
                    
                    # ETAPA 4: Processar cada licitação (NAVEGAÇÃO DUPLA)
                    for idx, lic_info in enumerate(licitacoes_lista[:limit], 1):
                        try:
                            logger.info(f"    📄 [{idx}/{min(len(licitacoes_lista), limit)}] Processando: {lic_info.get('codigo', 'N/A')} - {lic_info.get('objeto', 'N/A')[:40]}...")
                            
                            # Navegar para página de detalhes (se houver link)
                            licitacao = await self._processar_licitacao(
                                page,
                                lic_info
                            )
                            
                            if licitacao:
                                resultados.append(licitacao)
                                logger.info("    ✅ Licitação processada com sucesso")
                            
                            # Rate limiting
                            await asyncio.sleep(1)
                            
                        except Exception as e:
                            logger.error(f"    ❌ Erro ao processar licitação {idx}: {str(e)}")
                            continue
                    
                    logger.info(f"🎯 [SC] Total processado: {len(resultados)} licitações válidas")
                    
                finally:
                    await browser.close()
            
            return resultados
            
        except Exception as e:
            logger.error(f"❌ [SC] Erro geral na busca: {str(e)}")
            import traceback
            logger.debug(traceback.format_exc())
            return []
    
    async def _aplicar_filtro_objeto(self, page, termo: str) -> bool:
        """
        Aplica filtro no campo Objeto
        
        Args:
            page: Playwright page object
            termo: Termo de busca
            
        Returns:
            True se filtro aplicado com sucesso
        """
        try:
            # Tentar preencher o campo Objeto
            # O portal SC usa input com id específico ou name
            seletores_objeto = [
                'input[placeholder*="Objeto"]',
                '#txtObjeto',
                'input[name*="objeto"]',
                'input[name*="Objeto"]',
                '#ContentPlaceHolder1_txtObjeto'
            ]
            
            for selector in seletores_objeto:
                try:
                    campo = await page.query_selector(selector)
                    if campo:
                        await campo.fill(termo)
                        logger.debug(f"    ✅ Campo Objeto preenchido: {selector}")
                        
                        # Tentar clicar em pesquisar ou pressionar Enter
                        await page.keyboard.press('Enter')
                        await page.wait_for_load_state('networkidle', timeout=15000)
                        return True
                except Exception:
                    continue
            
            # Fallback: tentar via JavaScript
            try:
                result = await page.evaluate(f'''
                    () => {{
                        const inputs = document.querySelectorAll('input[type="text"]');
                        for (let input of inputs) {{
                            const placeholder = input.placeholder || '';
                            const id = input.id || '';
                            if (placeholder.toLowerCase().includes('objeto') || id.toLowerCase().includes('objeto')) {{
                                input.value = "{termo}";
                                input.dispatchEvent(new Event('change'));
                                return true;
                            }}
                        }}
                        return false;
                    }}
                ''')
                if result:
                    await page.keyboard.press('Enter')
                    await page.wait_for_load_state('networkidle', timeout=15000)
                    return True
            except Exception as e:
                logger.debug(f"    ⚠️ Falha no filtro via JS: {str(e)}")
            
            return False
            
        except Exception as e:
            logger.debug(f"    ⚠️ Erro ao aplicar filtro: {str(e)}")
            return False
    
    async def _filtrar_em_andamento(self, page) -> bool:
        """
        Aplica filtro para mostrar apenas processos em andamento
        """
        try:
            # Tentar selecionar "Processos em andamento" no dropdown de situação
            seletores_situacao = [
                'select[id*="situacao"]',
                'select[name*="situacao"]',
                '#ddlSituacao'
            ]
            
            for selector in seletores_situacao:
                try:
                    select = await page.query_selector(selector)
                    if select:
                        await select.select_option(label='Processos em andamento')
                        await page.wait_for_load_state('networkidle', timeout=10000)
                        return True
                except Exception:
                    continue
            
            return False
            
        except Exception as e:
            logger.debug(f"    ⚠️ Erro ao filtrar em andamento: {str(e)}")
            return False
    
    async def _extrair_lista_mural(self, page, termo_busca: str = None) -> List[Dict]:
        """
        Extrai lista de licitações da tabela do Mural
        
        Args:
            page: Playwright page object
            termo_busca: Termo de busca para filtrar resultados (opcional)
            
        Returns:
            Lista de dicts com dados básicos das licitações
        """
        licitacoes = []
        
        try:
            content = await page.content()
            soup = BeautifulSoup(content, 'html.parser')
            
            # Buscar tabela do Mural (geralmente tem id ou classe específica)
            # A tabela tem colunas: Código, Processo, Edital, Unidade, Objeto, Modalidade, Data Inicial, Data Final, Situação, etc.
            tabelas = soup.find_all('table')
            
            for tabela in tabelas:
                # Verificar se é a tabela correta (tem headers específicos)
                header_row = tabela.find('tr')
                if not header_row:
                    continue
                
                header_text = header_row.get_text().lower()
                if 'código' not in header_text and 'processo' not in header_text:
                    continue
                
                # Extrair headers
                headers = []
                header_cells = header_row.find_all(['th', 'td'])
                for cell in header_cells:
                    h = cell.get_text(strip=True).lower()
                    h = re.sub(r'[^a-z0-9]', '_', h)  # Normalizar
                    headers.append(h)
                
                logger.debug(f"    📊 Headers encontrados: {headers[:10]}")
                
                # Processar linhas de dados
                rows = tabela.find_all('tr')[1:]  # Pular header
                
                for row in rows:
                    cells = row.find_all('td')
                    if not cells or len(cells) < 5:
                        continue
                    
                    # Mapear dados das células
                    dados = {}
                    for idx, cell in enumerate(cells):
                        texto = cell.get_text(strip=True)
                        if idx < len(headers):
                            dados[headers[idx]] = texto
                        dados[f'col_{idx}'] = texto
                        
                        # Verificar imagens de status
                        img = cell.find('img')
                        if img:
                            src = img.get('src', '')
                            dados['status_img'] = src
                    
                    # Extrair código/número
                    codigo = dados.get('c_digo', '') or dados.get('codigo', '') or dados.get('col_0', '')
                    
                    # Extrair processo
                    processo = dados.get('processo', '') or dados.get('col_1', '')
                    
                    # Extrair edital/unidade
                    edital = dados.get('edital', '') or dados.get('col_2', '')
                    unidade = dados.get('unidade_compradora', '') or dados.get('unidade', '') or dados.get('col_3', '')
                    
                    # Extrair objeto
                    objeto = dados.get('objeto', '') or dados.get('col_4', '')
                    
                    # Filtrar por termo de busca se especificado
                    if termo_busca:
                        termo_lower = termo_busca.lower()
                        texto_completo = f"{objeto} {unidade} {processo}".lower()
                        if termo_lower not in texto_completo:
                            continue
                    
                    # Extrair modalidade
                    modalidade = dados.get('modalidade', '') or dados.get('col_5', '')
                    
                    # Extrair datas
                    data_inicial = dados.get('data_hora_inicial', '') or dados.get('col_8', '')
                    data_final = dados.get('data_hora_final', '') or dados.get('col_9', '')
                    
                    # Extrair status da imagem
                    status = self._extrair_status_imagem(dados.get('status_img', ''))
                    if not status:
                        status = dados.get('situa__o', '') or dados.get('situacao', '') or 'Em Licitação'
                    
                    # Buscar link para detalhes
                    link = row.find('a', href=True)
                    link_url = None
                    if link:
                        href = link.get('href', '')
                        if href and href != '#' and 'javascript:' not in href.lower():
                            link_url = href if href.startswith('http') else f'{self.base_url}{href}' if href.startswith('/') else f'{self.base_url}/portal/{href}'
                    
                    # Adicionar à lista
                    licitacoes.append({
                        'codigo': codigo,
                        'processo': processo,
                        'edital': edital,
                        'unidade': unidade,
                        'objeto': objeto[:300],
                        'modalidade': modalidade,
                        'data_inicial': data_inicial,
                        'data_final': data_final,
                        'status': status,
                        'link_detalhes': link_url,
                        'dados_brutos': dados
                    })
                
                # Se encontrou licitações, parar
                if licitacoes:
                    break
            
            return licitacoes
            
        except Exception as e:
            logger.error(f"  ❌ Erro ao extrair lista do Mural: {str(e)}")
            return []
    
    def _extrair_status_imagem(self, img_src: str) -> Optional[str]:
        """
        Extrai status baseado no nome do ícone
        
        Args:
            img_src: URL/path da imagem de status
            
        Returns:
            Status normalizado ou None
        """
        if not img_src:
            return None
        
        img_lower = img_src.lower()
        
        for key, value in self.status_map.items():
            if key in img_lower:
                return value
        
        return None
    
    async def _processar_licitacao(
        self,
        page,
        lic_info: Dict
    ) -> Optional[Dict]:
        """
        Processa uma licitação, extraindo detalhes adicionais se possível
        
        Args:
            page: Playwright page object
            lic_info: Dados básicos da licitação
            
        Returns:
            Dict com dados completos ou None
        """
        try:
            link_documento = None
            dados_detalhes = {}
            
            # Se houver link de detalhes, tentar navegar
            if lic_info.get('link_detalhes'):
                try:
                    logger.debug(f"      🔍 Acessando detalhes: {lic_info['link_detalhes'][:60]}...")
                    await page.goto(lic_info['link_detalhes'], wait_until='networkidle', timeout=20000)
                    await asyncio.sleep(2)
                    
                    content = await page.content()
                    soup = BeautifulSoup(content, 'html.parser')
                    
                    # Extrair metadados adicionais
                    dados_detalhes = self._extrair_metadados_detalhes(soup)
                    
                    # Buscar link do PDF/Edital
                    link_documento = self._extrair_link_pdf(soup)
                    
                    # Voltar para o Mural
                    await page.goto(self.mural_url, wait_until='networkidle', timeout=20000)
                    await asyncio.sleep(2)
                    
                except PlaywrightTimeout:
                    logger.debug("      ⏱️ Timeout ao acessar detalhes")
                except Exception as e:
                    logger.debug(f"      ⚠️ Erro ao acessar detalhes: {str(e)}")
            
            # Parse de datas
            data_inicial = self._parse_date(lic_info.get('data_inicial', ''))
            data_final = self._parse_date(lic_info.get('data_final', ''))
            
            # Extrair medicamento do objeto
            objeto = lic_info.get('objeto', '') or dados_detalhes.get('objeto', '')
            medicamento = self._extrair_medicamento(objeto)
            
            # Normalizar modalidade
            modalidade = self._normalizar_modalidade(lic_info.get('modalidade', ''))
            
            # Montar resultado
            return {
                'id': str(uuid.uuid4()),
                
                # CAMPOS MANDATÓRIOS
                'titulo_licitacao': objeto[:200] if objeto else 'Sem título',
                'medicamento': medicamento,
                'estado': self.estado,
                'estado_uf': self.estado,
                'orgao_licitante': (lic_info.get('unidade', '') or dados_detalhes.get('orgao', 'Governo de SC'))[:200],
                'status': lic_info.get('status', 'Em Licitação'),
                'status_aquisicao': lic_info.get('status', 'Em Licitação'),
                'modalidade': modalidade,
                'numero_processo': lic_info.get('processo', '') or lic_info.get('codigo', 'N/A'),
                
                # Datas
                'data_referencia': datetime.now(),
                'data_abertura': data_inicial,
                'data_inicial': data_inicial,
                'data_final': data_final,
                'data_limite': data_final,
                'data_publicacao': dados_detalhes.get('data_publicacao'),
                
                # Links (NAVEGAÇÃO DUPLA)
                'link_origem': lic_info.get('link_detalhes') or self.mural_url,
                'link_documento': link_documento,
                
                # Metadados expandidos
                'fonte_nome': self.fonte,
                'fonte_id': f'sc-ciasc-{lic_info.get("codigo", str(uuid.uuid4())[:8])}',
                'numero_pregao': lic_info.get('processo', ''),
                'uasg': None,
                'esfera': 'Estadual',
                'objeto': objeto[:500],
                
                # Itens
                'itens': [],
                
                # Metadados extras
                'tags': self._extrair_tags(objeto),
                'is_mock': False,
                'fonte': 'SC'
            }
            
        except Exception as e:
            logger.error(f"      ❌ Erro ao processar licitação: {str(e)}")
            return None
    
    def _extrair_metadados_detalhes(self, soup: BeautifulSoup) -> Dict:
        """Extrai metadados da página de detalhes"""
        dados = {
            'orgao': None,
            'objeto': None,
            'data_publicacao': None
        }
        
        try:
            page_text = soup.get_text()
            
            # Extrair órgão
            patterns_orgao = [
                r'(?:órgão|unidade|entidade)[:\s]+([^\n<]{10,200})',
                r'(?:secretaria|fundação|instituto)[^<\n]{10,150}'
            ]
            for pattern in patterns_orgao:
                match = re.search(pattern, page_text, re.IGNORECASE)
                if match:
                    dados['orgao'] = match.group(1).strip() if match.groups() else match.group(0).strip()
                    break
            
            # Extrair objeto detalhado
            match = re.search(r'(?:objeto|descrição)[:\s]+([^\n<]{30,500})', page_text, re.IGNORECASE)
            if match:
                dados['objeto'] = match.group(1).strip()
            
            # Extrair data de publicação
            match = re.search(r'(?:publicação|publicado)[:\s]*(\d{2}[/-]\d{2}[/-]\d{4})', page_text, re.IGNORECASE)
            if match:
                dados['data_publicacao'] = self._parse_date(match.group(1))
            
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
                
                if any(kw in texto for kw in ['edital', 'download', 'baixar', 'documento', 'anexo']):
                    return self._construir_url_completa(href)
            
            # Buscar links com texto de download
            download_links = soup.find_all('a', href=True)
            for link in download_links:
                texto = link.get_text(strip=True).lower()
                href = link.get('href', '')
                title = link.get('title', '').lower()
                
                if any(kw in texto or kw in title for kw in ['edital', 'download', 'documento']):
                    if '.pdf' in href.lower() or 'download' in href.lower():
                        return self._construir_url_completa(href)
            
            # Buscar ícones de edital (característico do portal SC)
            img_links = soup.find_all('a', href=True)
            for link in img_links:
                img = link.find('img')
                if img:
                    img_src = img.get('src', '').lower()
                    if 'edital' in img_src or 'icon_edital' in img_src:
                        href = link.get('href', '')
                        if href:
                            return self._construir_url_completa(href)
            
            # Se não encontrou, retornar primeiro PDF
            if pdf_links:
                return self._construir_url_completa(pdf_links[0].get('href', ''))
            
            return None
            
        except Exception as e:
            logger.debug(f"      ⚠️ Erro ao extrair PDF: {str(e)}")
            return None
    
    def _construir_url_completa(self, href: str) -> Optional[str]:
        """Constrói URL completa a partir de href"""
        if not href:
            return None
        
        if href.startswith('http'):
            return href
        elif href.startswith('/'):
            return f'{self.base_url}{href}'
        else:
            return f'{self.base_url}/portal/{href}'
    
    def _normalizar_modalidade(self, modalidade: str) -> str:
        """Normaliza a modalidade da licitação"""
        if not modalidade:
            return 'Pregão Eletrônico'
        
        modalidade_lower = modalidade.lower()
        
        if 'pregão' in modalidade_lower or 'pregao' in modalidade_lower:
            if 'presencial' in modalidade_lower:
                return 'Pregão Presencial'
            return 'Pregão Eletrônico'
        elif 'compra direta' in modalidade_lower:
            return 'Compra Direta'
        elif 'convite' in modalidade_lower:
            return 'Convite'
        elif 'concorrência' in modalidade_lower or 'concorrencia' in modalidade_lower:
            return 'Concorrência'
        elif 'dispensa' in modalidade_lower:
            return 'Dispensa de Licitação'
        elif 'inexigibilidade' in modalidade_lower:
            return 'Inexigibilidade'
        
        return modalidade[:50] if len(modalidade) > 50 else modalidade
    
    def _extrair_medicamento(self, texto: str) -> str:
        """Extrai nome do medicamento do texto"""
        if not texto:
            return 'Não especificado'
        
        texto_lower = texto.lower()
        
        medicamentos = [
            'insulina', 'canabidiol', 'adalimumabe', 'pembrolizumabe', 'infliximabe',
            'metformina', 'omeprazol', 'paracetamol', 'dipirona', 'amoxicilina',
            'azitromicina', 'losartana', 'atenolol', 'ibuprofeno', 'diclofenaco',
            'tramadol', 'morfina', 'clonazepam', 'sertralina', 'fluoxetina',
            'cloroquina', 'hidroxicloroquina', 'ivermectina', 'azitromicina',
            'ritonavir', 'tocilizumabe', 'dexametasona', 'heparina', 'enoxaparina'
        ]
        
        for med in medicamentos:
            if med in texto_lower:
                return med.capitalize()
        
        if any(kw in texto_lower for kw in ['medicamento', 'fármaco', 'hospitalar', 'saúde', 'farmacêutico']):
            return 'Medicamento (ver objeto)'
        
        return 'Não especificado'
    
    def _extrair_tags(self, texto: str) -> List[str]:
        """Extrai tags relevantes do texto"""
        if not texto:
            return []
        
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
        if any(kw in texto_lower for kw in ['registro de preço', 'ata de registro']):
            tags.append('registro_precos')
        if any(kw in texto_lower for kw in ['judicial', 'demanda judicial']):
            tags.append('judicial')
        
        return tags
    
    def _parse_date(self, texto: str) -> Optional[datetime]:
        """Parse de data em formato brasileiro"""
        if not texto:
            return None
        
        # Limpar texto
        texto_limpo = re.sub(r'[^\d/\-:\s]', '', texto).strip()
        
        # Tentar vários formatos
        formatos = [
            '%d/%m/%Y %H:%M',
            '%d/%m/%Y %H:%M:%S',
            '%d/%m/%Y',
            '%d-%m-%Y %H:%M',
            '%d-%m-%Y',
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d'
        ]
        
        for formato in formatos:
            try:
                return datetime.strptime(texto_limpo.strip()[:19], formato)
            except ValueError:
                continue
        
        return None
    
    # Método de compatibilidade
    async def scrape(self, medicamento: str = None) -> List[Dict]:
        """Método de compatibilidade com interface padrão"""
        return await self.buscar_licitacoes(termo_busca=medicamento)
