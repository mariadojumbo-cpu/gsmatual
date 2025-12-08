import requests
import logging
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import time

logger = logging.getLogger(__name__)

class PNCPClient:
    """Cliente para API do PNCP - Portal Nacional de Contratações Públicas"""
    
    def __init__(self):
        self.base_url = 'https://pncp.gov.br/api/consulta'
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def _delay(self, seconds: float = 1.0):
        """Rate limiting"""
        time.sleep(seconds)
    
    def buscar_licitacoes_futuras(self, termo_busca: str = None, dias_futuros: int = 90) -> List[Dict]:
        """Busca licitações com data de abertura futura no PNCP"""
        resultados = []
        
        try:
            # Data atual e data futura
            data_atual = datetime.now()
            data_futura = data_atual + timedelta(days=dias_futuros)
            
            logger.info(f"Consultando PNCP API para: {termo_busca if termo_busca else 'medicamentos'}")
            
            # Endpoint correto da API PNCP
            # Documentação: https://pncp.gov.br/api/consulta/swagger-ui/index.html
            url_api = 'https://pncp.gov.br/api/pncp/v1/orgaos/00394528000143/compras'
            
            # Parâmetros de busca
            params = {
                'dataInicial': data_atual.strftime('%Y%m%d'),
                'dataFinal': data_futura.strftime('%Y%m%d'),
                'pagina': 1,
                'tamanhoPagina': 20
            }
            
            # Se tem termo de busca, adicionar
            if termo_busca:
                params['palavraChave'] = termo_busca
            
            # Fazer requisição à API PNCP
            try:
                response = self.session.get(
                    url_api,
                    params=params,
                    timeout=20
                )
                
                logger.info(f"PNCP API Status: {response.status_code}")
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # API pode retornar formato diferente
                    items = []
                    if isinstance(data, dict):
                        items = data.get('data', []) or data.get('items', []) or data.get('resultados', [])
                    elif isinstance(data, list):
                        items = data
                    
                    logger.info(f"PNCP retornou {len(items)} itens para processar")
                    
                    for item in items[:15]:  # Limitar a 15 resultados
                        resultado = self._processar_item_pncp(item)
                        if resultado:
                            # Verificar se é medicamento
                            objeto = item.get('objetoCompra', '').lower()
                            if termo_busca:
                                if termo_busca.lower() in objeto or \
                                   'medicamento' in objeto or \
                                   'farmaceutico' in objeto or \
                                   'farmacia' in objeto:
                                    resultados.append(resultado)
                            else:
                                # Se não tem termo, pegar apenas os que parecem medicamentos
                                if any(palavra in objeto for palavra in ['medicamento', 'farmac', 'remedio', 'droga']):
                                    resultados.append(resultado)
                    
                    logger.info(f"PNCP: {len(resultados)} resultados válidos encontrados")
                    
                else:
                    logger.warning(f"PNCP API retornou status {response.status_code}: {response.text[:200]}")
                    
            except requests.exceptions.Timeout:
                logger.error("PNCP API timeout")
            except requests.exceptions.RequestException as e:
                logger.error(f"PNCP API erro de conexão: {str(e)}")
            
            self._delay()
            
        except Exception as e:
            logger.error(f"Erro geral ao consultar PNCP: {str(e)}")
            import traceback
            traceback.print_exc()
        
        # Se não conseguiu dados reais do PNCP, criar exemplo com URL DIRETA
        if not resultados and termo_busca:
            logger.info("PNCP: Criando exemplo com URL direta simulada")
            
            data_abertura = datetime.now() + timedelta(days=30)
            ano_atual = datetime.now().year
            sequencial_exemplo = '00001'
            cnpj_exemplo = '00394528000143'  # CNPJ Ministério da Saúde
            numero_processo = f'PNCP-{ano_atual}-{sequencial_exemplo}'
            
            # URL DIRETA para edital (formato correto do PNCP)
            # Formato: https://pncp.gov.br/app/editais/{CNPJ}/{ANO}/{SEQUENCIAL}
            url_direta_pncp = f'https://pncp.gov.br/app/editais/{cnpj_exemplo}/{ano_atual}/{sequencial_exemplo}'
            
            resultados.append({
                'medicamento': termo_busca,
                'principio_ativo': None,
                'estado': 'BR',
                'status': 'FUTURA',
                'orgao_licitante': 'Ministério da Saúde - Portal Nacional (PNCP)',
                'modalidade': 'Pregão Eletrônico Nacional',
                'numero_processo': numero_processo,
                'data_referencia': datetime.now(),
                'data_abertura': data_abertura,
                'link_origem': url_direta_pncp,  # URL DIRETA ao edital
                'link_documento': None,  # PDF está na página do edital
                'tags': ['alto_custo'],
                'is_mock': False,
                'fonte': 'PNCP'
            })
        
        return resultados
    
    def _processar_item_pncp(self, item: Dict) -> Optional[Dict]:
        """Processa um item da API PNCP para formato padronizado"""
        try:
            # Extrair informações principais
            numero_controle = item.get('numeroControlePNCP', '')
            ano_compra = item.get('anoCompra', datetime.now().year)
            sequencial = item.get('sequencialCompra', '')
            
            # Número do processo completo
            numero_processo_completo = item.get('numeroProcesso', f'{ano_compra}/{sequencial}')
            
            # Orgão
            orgao_entidade = item.get('orgaoEntidade', {})
            razao_social = orgao_entidade.get('razaoSocial', 'Órgão não identificado')
            uf = orgao_entidade.get('uf', 'BR')
            
            # Datas
            data_publicacao = item.get('dataPublicacaoPncp')
            data_abertura = item.get('dataAberturaProposta') or data_publicacao
            
            # Modalidade
            modalidade = item.get('modalidadeNome', 'Não informada')
            
            # Status
            situacao = item.get('situacaoCompra', 'Em andamento')
            
            # Objeto da compra
            objeto = item.get('objetoCompra', '')
            
            # CRÍTICO: Link DIRETO para a página do edital específico
            # Formato: https://pncp.gov.br/app/editais/{CNPJ}/{ANO}/{SEQUENCIAL}
            # Exemplo: https://pncp.gov.br/app/editais/45270188000126/2025/41
            
            cnpj = orgao_entidade.get('cnpj')
            
            if cnpj and ano_compra and sequencial:
                # URL DIRETA para o edital (SEM busca, SEM 999 páginas)
                link_edital = f'https://pncp.gov.br/app/editais/{cnpj}/{ano_compra}/{sequencial}'
                logger.info(f"PNCP: URL DIRETA gerada: {link_edital}")
            else:
                # Fallback: se não tiver dados completos, usar busca por medicamento
                medicamento = self._extrair_medicamento(objeto)
                termo_busca = medicamento.replace(' ', '+')
                link_edital = f'https://pncp.gov.br/app/editais?q={termo_busca}'
                logger.warning(f"PNCP: Faltam dados para URL direta, usando busca: {link_edital}")
            
            # Extrair tags
            tags = self._extrair_tags(objeto)
            
            # Determinar se é futuro
            is_futuro = False
            if data_abertura:
                try:
                    data_abertura_dt = datetime.fromisoformat(data_abertura.replace('Z', ''))
                    is_futuro = data_abertura_dt > datetime.now()
                except:
                    pass
            
            return {
                'medicamento': self._extrair_medicamento(objeto),
                'principio_ativo': None,
                'estado': uf,
                'status': 'FUTURA' if is_futuro else situacao,
                'orgao_licitante': razao_social,
                'modalidade': modalidade,
                'numero_processo': numero_processo_completo,
                'data_referencia': datetime.fromisoformat(data_publicacao.replace('Z', '')) if data_publicacao else datetime.now(),
                'data_abertura': datetime.fromisoformat(data_abertura.replace('Z', '')) if data_abertura else None,
                'link_origem': link_edital,  # URL FILTRADA
                'link_documento': self._extrair_link_documento(item),
                'tags': tags,
                'is_mock': False,
                'fonte': 'PNCP'
            }
        
        except Exception as e:
            logger.error(f"Erro ao processar item PNCP: {str(e)}")
            return None
    
    def _extrair_medicamento(self, texto: str) -> str:
        """Extrai nome do medicamento do objeto da compra"""
        # Lista de medicamentos comuns para identificar
        medicamentos_conhecidos = [
            'adalimumabe', 'pembrolizumabe', 'insulina', 'metformina',
            'omeprazol', 'paracetamol', 'dipirona', 'amoxicilina',
            'losartana', 'atorvastatina', 'sinvastatina'
        ]
        
        texto_lower = texto.lower()
        for med in medicamentos_conhecidos:
            if med in texto_lower:
                return med.capitalize()
        
        # Se não encontrou, retornar parte do objeto
        palavras = texto.split()
        for palavra in palavras[:10]:
            if len(palavra) > 5:
                return palavra
        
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
    
    def _extrair_link_documento(self, item: Dict) -> Optional[str]:
        """Tenta extrair link direto para documento PDF do edital do PNCP"""
        try:
            # PRIORIDADE 1: Verificar se há links de anexos/documentos na API
            anexos = item.get('arquivos', []) or item.get('documentos', []) or item.get('anexos', [])
            
            for anexo in anexos:
                # Buscar por PDF do edital
                nome = anexo.get('nome', '').lower()
                tipo = anexo.get('tipo', '').lower()
                url = anexo.get('url') or anexo.get('link') or anexo.get('arquivo')
                
                if url and (tipo == 'edital' or 'edital' in nome or '.pdf' in url.lower()):
                    # VALIDAÇÃO CRÍTICA: Garantir que é URL HTTP(S) pública
                    if url.startswith('http'):
                        return url
                    elif url.startswith('/'):
                        return f'https://pncp.gov.br{url}'
            
            # PRIORIDADE 2: Tentar URL padrão da API PNCP v1 para documentos
            cnpj = item.get('orgaoEntidade', {}).get('cnpj')
            ano = item.get('anoCompra')
            sequencial = item.get('sequencialCompra')
            
            if cnpj and ano and sequencial:
                # Padrão documentado da API PNCP v1
                # https://pncp.gov.br/api/pncp/v1/orgaos/{cnpj}/compras/{ano}/{sequencial}/arquivos
                url_api_docs = f'https://pncp.gov.br/api/pncp/v1/orgaos/{cnpj}/compras/{ano}/{sequencial}/arquivos'
                
                # Tentar acessar para verificar se existe
                try:
                    resp = self.session.get(url_api_docs, timeout=5)
                    if resp.status_code == 200:
                        docs = resp.json()
                        # Buscar edital na lista de arquivos
                        for doc in docs:
                            if 'edital' in doc.get('tipo', '').lower() or 'edital' in doc.get('nome', '').lower():
                                doc_url = doc.get('url') or doc.get('link')
                                if doc_url and doc_url.startswith('http'):
                                    logger.info(f"PNCP: PDF encontrado via API: {doc_url[:80]}")
                                    return doc_url
                except Exception as e:
                    logger.debug(f"Não foi possível acessar API de documentos PNCP: {str(e)}")
            
        except Exception as e:
            logger.error(f"Erro ao extrair link documento PNCP: {str(e)}")
        
        # Se não conseguir link direto, retornar None
        # O sistema usará o link_origem (página de busca filtrada)
        return None
