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
        """Busca licitações com data de abertura futura"""
        resultados = []
        
        try:
            # Data atual e data futura
            data_atual = datetime.now()
            data_futura = data_atual + timedelta(days=dias_futuros)
            
            # Parâmetros de busca
            params = {
                'dataInicial': data_atual.strftime('%Y%m%d'),
                'dataFinal': data_futura.strftime('%Y%m%d'),
                'pagina': 1,
                'tamanhoPagina': 50
            }
            
            logger.info(f"Buscando no PNCP: {termo_busca if termo_busca else 'todas licitações'}")
            
            # Fazer requisição à API PNCP
            response = self.session.get(
                f'{self.base_url}/v1/contratacoes',
                params=params,
                timeout=15
            )
            
            if response.status_code == 200:
                data = response.json()
                items = data.get('data', []) if isinstance(data, dict) else data
                
                for item in items[:20]:  # Limitar a 20 resultados
                    # Filtrar por termo de busca se fornecido
                    objeto = item.get('objetoCompra', '').lower()
                    
                    if termo_busca:
                        if termo_busca.lower() not in objeto and \
                           'medicamento' not in objeto and \
                           'farmac' not in objeto:
                            continue
                    
                    # Extrair dados
                    resultado = self._processar_item_pncp(item)
                    if resultado:
                        resultados.append(resultado)
                
                logger.info(f"PNCP: {len(resultados)} resultados encontrados")
            else:
                logger.warning(f"PNCP API retornou status {response.status_code}")
            
            self._delay()
            
        except Exception as e:
            logger.error(f"Erro ao consultar PNCP: {str(e)}")
        
        return resultados
    
    def _processar_item_pncp(self, item: Dict) -> Optional[Dict]:
        """Processa um item da API PNCP para formato padronizado"""
        try:
            # Extrair informações principais
            numero_controle = item.get('numeroControlePNCP', '')
            ano_compra = item.get('anoCompra', datetime.now().year)
            sequencial = item.get('sequencialCompra', '')
            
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
            
            # Link direto para o edital no PNCP
            link_edital = f'https://pncp.gov.br/app/editais/{ano_compra}/{numero_controle}'
            
            # Verificar se é medicamento
            objeto = item.get('objetoCompra', '')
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
                'numero_processo': f'{ano_compra}/{sequencial}',
                'data_referencia': datetime.fromisoformat(data_publicacao.replace('Z', '')) if data_publicacao else datetime.now(),
                'data_abertura': datetime.fromisoformat(data_abertura.replace('Z', '')) if data_abertura else None,
                'link_origem': link_edital,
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
        """Extrai tags do objeto da compra"""
        texto_lower = texto.lower()
        tags = []
        
        if any(k in texto_lower for k in ['alto custo', 'especializado', 'ceaf']):
            tags.append('alto_custo')
        
        if 'importado' in texto_lower or 'importação' in texto_lower:
            tags.append('importado')
        
        if any(k in texto_lower for k in ['judicial', 'liminar', 'mandado']):
            tags.append('judicial')
        
        return tags
    
    def _extrair_link_documento(self, item: Dict) -> Optional[str]:
        """Tenta extrair link direto para documento PDF do edital"""
        # Verificar se há links de anexos/documentos
        anexos = item.get('arquivos', [])
        
        for anexo in anexos:
            if anexo.get('tipo') == 'edital' or 'edital' in anexo.get('nome', '').lower():
                return anexo.get('url')
        
        # Se não houver, retornar link da página
        return None
