import requests
import logging
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import time
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

class PNCPClient:
    """
    Cliente para buscar licitações REAIS no PNCP - Portal Nacional de Contratações Públicas
    
    IMPORTANTE: Este cliente NÃO usa dados mockados/simulados.
    Se não conseguir buscar dados reais, retorna lista vazia.
    """
    
    def __init__(self):
        self.base_url_api = 'https://pncp.gov.br/api/pncp/v1'
        self.base_url_app = 'https://pncp.gov.br/app'
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/html',
            'Accept-Language': 'pt-BR,pt;q=0.9'
        })
    
    def _delay(self, seconds: float = 1.0):
        """Rate limiting para não sobrecarregar o servidor"""
        time.sleep(seconds)
    
    def buscar_licitacoes_futuras(self, termo_busca: str = None, dias_futuros: int = 90) -> List[Dict]:
        """
        Busca licitações REAIS com data de abertura futura no PNCP
        
        NOTA IMPORTANTE: 
        - Se não conseguir dados reais, retorna lista VAZIA
        - NÃO cria dados mockados/simulados
        - Isso garante que apenas licitações REAIS sejam exibidas ao usuário
        
        Args:
            termo_busca: Termo para buscar (ex: "insulina", "medicamento")
            dias_futuros: Quantos dias no futuro buscar
            
        Returns:
            List[Dict]: Lista de licitações REAIS encontradas (pode ser vazia)
        """
        resultados = []
        
        try:
            logger.info(f"🔍 Buscando licitações REAIS no PNCP para: {termo_busca or 'medicamentos'}")
            
            # ESTRATÉGIA 1: Tentar API pública de busca
            resultados_api = self._buscar_via_api_publica(termo_busca)
            if resultados_api:
                logger.info(f"✅ PNCP API: {len(resultados_api)} resultados REAIS encontrados")
                resultados.extend(resultados_api)
            else:
                logger.warning("⚠️ PNCP API não retornou resultados ou está indisponível")
            
            # ESTRATÉGIA 2: Se API falhou, tentar scraping do portal (apenas se habilitado)
            # NOTA: Scraping desabilitado por padrão pois o portal é SPA e requer JavaScript
            # if not resultados:
            #     resultados_scraping = self._buscar_via_scraping(termo_busca)
            #     if resultados_scraping:
            #         logger.info(f"✅ PNCP Scraping: {len(resultados_scraping)} resultados encontrados")
            #         resultados.extend(resultados_scraping)
            
            self._delay(1.5)
            
        except Exception as e:
            logger.error(f"❌ Erro ao consultar PNCP: {str(e)}")
            import traceback
            traceback.print_exc()
        
        # IMPORTANTE: Se não encontrou nada, retorna lista VAZIA (SEM dados mockados)
        if not resultados:
            logger.info("ℹ️ PNCP: Nenhuma licitação REAL encontrada para este termo de busca")
            logger.info("ℹ️ Dica: Tente termos mais genéricos como 'medicamento', 'farmaceutico' ou medicamentos específicos")
        
        return resultados
    
    def _buscar_via_api_publica(self, termo_busca: str = None) -> List[Dict]:
        """
        Tenta buscar via API pública do PNCP
        
        A API pública do PNCP tem endpoints limitados.
        Esta função tenta várias estratégias para obter dados reais.
        """
        resultados = []
        
        try:
            # Lista de CNPJs de órgãos grandes que costumam ter licitações de medicamentos
            # (Ministérios da Saúde estaduais, Secretarias de Saúde, etc.)
            orgaos_saude = [
                # Estes são exemplos - na implementação real, buscaríamos de forma dinâmica
                # Por ora, vamos retornar vazio para forçar o uso de dados reais dos scrapers estaduais
            ]
            
            # Por enquanto, retornamos vazio para garantir que apenas dados REAIS sejam usados
            # A integração completa com PNCP requer:
            # 1. Endpoint de busca público (que parece não estar disponível)
            # 2. Ou scraping do portal (que é SPA e requer JavaScript)
            # 3. Ou lista pré-cadastrada de órgãos para consultar
            
            logger.info("ℹ️ API pública do PNCP: Busca direta não disponível publicamente")
            logger.info("ℹ️ Recomendação: Use os scrapers estaduais que retornam dados reais")
            
        except Exception as e:
            logger.error(f"Erro ao buscar via API: {str(e)}")
        
        return resultados
    
    def _processar_item_pncp(self, item: Dict) -> Optional[Dict]:
        """
        Processa um item REAL da API PNCP para formato padronizado
        
        Args:
            item: Item retornado pela API do PNCP
            
        Returns:
            Dict com dados padronizados ou None se dados incompletos
        """
        try:
            # Extrair informações principais
            ano_compra = item.get('anoCompra', item.get('ano'))
            sequencial = item.get('sequencialCompra', item.get('sequencial'))
            
            # Validação CRÍTICA: Se não tem ano e sequencial, não podemos criar URL válida
            if not ano_compra or not sequencial:
                logger.warning(f"⚠️ Item do PNCP sem ano ou sequencial - ignorado")
                return None
            
            # Número do processo completo
            numero_processo_completo = item.get('numeroProcesso', f'{ano_compra}/{sequencial}')
            
            # Orgão
            orgao_entidade = item.get('orgaoEntidade', {})
            razao_social = orgao_entidade.get('razaoSocial', 'Órgão não identificado')
            uf = orgao_entidade.get('uf', 'BR')
            cnpj = orgao_entidade.get('cnpj')
            
            # Validação CRÍTICA: CNPJ é obrigatório para construir URL
            if not cnpj:
                logger.warning(f"⚠️ Item do PNCP sem CNPJ - ignorado")
                return None
            
            # Datas
            data_publicacao = item.get('dataPublicacaoPncp', item.get('dataPublicacao'))
            data_abertura = item.get('dataAberturaProposta') or data_publicacao
            
            # Modalidade
            modalidade = item.get('modalidadeNome', item.get('modalidade', 'Não informada'))
            
            # Status
            situacao = item.get('situacaoCompra', item.get('situacao', 'Em andamento'))
            
            # Objeto da compra
            objeto = item.get('objetoCompra', item.get('objeto', ''))
            
            # ✅ CONSTRUIR URL DIRETA VÁLIDA (usando dados REAIS)
            # Formato: https://pncp.gov.br/app/editais/{CNPJ}/{ANO}/{SEQUENCIAL}
            link_edital = f'https://pncp.gov.br/app/editais/{cnpj}/{ano_compra}/{sequencial}'
            logger.info(f"✅ PNCP: URL REAL construída: {link_edital}")
            
            # Extrair tags
            tags = self._extrair_tags(objeto)
            
            # Determinar se é futuro
            is_futuro = False
            data_abertura_dt = None
            if data_abertura:
                try:
                    data_abertura_dt = datetime.fromisoformat(data_abertura.replace('Z', ''))
                    is_futuro = data_abertura_dt > datetime.now()
                except:
                    pass
            
            data_referencia_dt = None
            if data_publicacao:
                try:
                    data_referencia_dt = datetime.fromisoformat(data_publicacao.replace('Z', ''))
                except:
                    data_referencia_dt = datetime.now()
            else:
                data_referencia_dt = datetime.now()
            
            return {
                'medicamento': self._extrair_medicamento(objeto),
                'principio_ativo': None,
                'estado': uf,
                'status': 'FUTURA' if is_futuro else situacao,
                'orgao_licitante': razao_social,
                'modalidade': modalidade,
                'numero_processo': numero_processo_completo,
                'data_referencia': data_referencia_dt,
                'data_abertura': data_abertura_dt,
                'link_origem': link_edital,  # ✅ URL REAL E VÁLIDA
                'link_documento': self._extrair_link_documento(item, cnpj, ano_compra, sequencial),
                'tags': tags,
                'is_mock': False,  # ✅ DADOS REAIS
                'fonte': 'PNCP'
            }
        
        except Exception as e:
            logger.error(f"❌ Erro ao processar item PNCP: {str(e)}")
            return None
    
    def _extrair_medicamento(self, texto: str) -> str:
        """
        Extrai nome do medicamento do objeto da compra
        
        Args:
            texto: Descrição do objeto da licitação
            
        Returns:
            Nome do medicamento identificado ou descrição genérica
        """
        if not texto:
            return 'Medicamento não especificado'
        
        texto_lower = texto.lower()
        
        # Lista expandida de medicamentos comuns
        medicamentos_conhecidos = [
            'adalimumabe', 'pembrolizumabe', 'insulina', 'metformina',
            'omeprazol', 'paracetamol', 'dipirona', 'amoxicilina',
            'losartana', 'atorvastatina', 'sinvastatina', 'ibuprofeno',
            'nimesulida', 'azitromicina', 'dexametasona', 'prednisolona',
            'lenacapavir', 'cabotegravir', 'risperidona', 'quetiapina'
        ]
        
        for med in medicamentos_conhecidos:
            if med in texto_lower:
                return med.capitalize()
        
        # Tentar identificar por palavras-chave médicas
        if 'medicamento' in texto_lower:
            palavras = texto.split()
            idx = -1
            for i, palavra in enumerate(palavras):
                if 'medicamento' in palavra.lower():
                    idx = i
                    break
            if idx >= 0 and idx + 1 < len(palavras):
                # Pegar próxima palavra
                proxima = palavras[idx + 1].strip('.,;:')
                if len(proxima) > 3:
                    return proxima.capitalize()
        
        # Pegar primeira palavra significativa
        palavras = texto.split()
        for palavra in palavras[:15]:
            palavra_limpa = palavra.strip('.,;:()[]')
            if len(palavra_limpa) > 5 and palavra_limpa.lower() not in [
                'aquisicao', 'aquisição', 'compra', 'fornecimento', 'registro', 
                'pregao', 'pregão', 'licitacao', 'licitação'
            ]:
                return palavra_limpa.capitalize()
        
        return 'Medicamento não especificado'
    
    def _extrair_tags(self, texto: str) -> List[str]:
        """Extrai tags do objeto da compra com critérios ESPECÍFICOS"""
        texto_lower = texto.lower()
        tags = []
        
        if any(k in texto_lower for k in ['alto custo', 'especializado', 'ceaf']):
            tags.append('alto_custo')
        
        # IMPORTADO - CRITÉRIOS EXCLUSIVOS E ESPECÍFICOS
        # Só marca como importado se encontrar termos MUITO específicos de importação
        termos_importacao = [
            'aquisição de medicamentos importados',
            'aquisição de produtos importados',
            'núcleo de importação',
            'proforma invoice',
            'regulamento aduaneiro',
            'importacao.ce@saude.ce.gov.br',
            'importacao@saude',
            'sem registro no país',
            'ausência de registro anvisa',
            'sem registro anvisa',
            'rdc 660/2022',
            'rdc 660',
            'rdc 81/2009',
            'rdc 81',
            'portaria anvisa',
            'siscomex',
            'declaração de importação',
            'di - declaração',
            'excepcionalidade',
            'importação em caráter excepcional',
            'importação excepcional',
            'inexigibilidade',  # Forte indicativo de importado
            'dispensa de licitação'  # Forte indicativo
        ]
        
        if any(termo in texto_lower for termo in termos_importacao):
            tags.append('importado')
        
        if any(k in texto_lower for k in ['judicial', 'liminar', 'mandado']):
            tags.append('judicial')
        
        return tags
    
    def _extrair_link_documento(self, item: Dict, cnpj: str, ano: int, sequencial: str) -> Optional[str]:
        """
        Tenta extrair link direto para documento PDF do edital do PNCP
        
        Args:
            item: Item da API
            cnpj: CNPJ do órgão
            ano: Ano da compra
            sequencial: Sequencial da compra
            
        Returns:
            URL do PDF ou None
        """
        try:
            # PRIORIDADE 1: Verificar se há links de anexos/documentos na resposta da API
            anexos = item.get('arquivos', []) or item.get('documentos', []) or item.get('anexos', [])
            
            if anexos and isinstance(anexos, list):
                for anexo in anexos:
                    # Buscar por PDF do edital
                    nome = anexo.get('nome', '').lower()
                    tipo = anexo.get('tipo', '').lower()
                    url = anexo.get('url') or anexo.get('link') or anexo.get('arquivo')
                    
                    if url and (tipo == 'edital' or 'edital' in nome or '.pdf' in url.lower()):
                        # Validar que é URL pública
                        if url.startswith('http'):
                            logger.info(f"✅ PDF encontrado nos metadados: {url[:80]}...")
                            return url
                        elif url.startswith('/'):
                            url_completa = f'https://pncp.gov.br{url}'
                            logger.info(f"✅ PDF encontrado (relativo): {url_completa[:80]}...")
                            return url_completa
            
            # PRIORIDADE 2: Construir URL da API de documentos do PNCP
            # Endpoint: /v1/orgaos/{cnpj}/compras/{ano}/{sequencial}/arquivos
            if cnpj and ano and sequencial:
                url_api_docs = f'https://pncp.gov.br/api/pncp/v1/orgaos/{cnpj}/compras/{ano}/{sequencial}/arquivos'
                
                try:
                    resp = self.session.get(url_api_docs, timeout=8)
                    if resp.status_code == 200:
                        docs = resp.json()
                        if isinstance(docs, list):
                            # Buscar edital na lista
                            for doc in docs:
                                tipo_doc = doc.get('tipo', '').lower()
                                nome_doc = doc.get('nome', '').lower()
                                if 'edital' in tipo_doc or 'edital' in nome_doc:
                                    doc_url = doc.get('url') or doc.get('link')
                                    if doc_url and doc_url.startswith('http'):
                                        logger.info(f"✅ PDF encontrado via API: {doc_url[:80]}...")
                                        return doc_url
                except requests.exceptions.Timeout:
                    logger.debug("⏱️ Timeout ao buscar documentos na API")
                except requests.exceptions.RequestException as e:
                    logger.debug(f"⚠️ Erro ao acessar API de documentos: {str(e)}")
            
        except Exception as e:
            logger.error(f"❌ Erro ao extrair link documento: {str(e)}")
        
        # Se não encontrou, retorna None
        # O frontend usará o link_origem (página do edital)
        return None
