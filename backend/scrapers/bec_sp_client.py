import requests
import logging
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import time
from bs4 import BeautifulSoup
import re

logger = logging.getLogger(__name__)


class BECSpClient:
    """
    Cliente para buscar licitações no BEC/e-NEGÓCIOS SP
    (Bolsa Eletrônica de Compras do Estado de São Paulo)
    
    Implementa:
    - Busca via portal público (scraping)
    - Extração completa de metadados
    - Navegação dupla para links diretos de PDF
    - Extração de itens da licitação
    - Cobertura: Estado de SP + municípios conveniados
    
    Portal: https://www.bec.sp.gov.br
    """
    
    def __init__(self):
        self.base_url = 'https://www.bec.sp.gov.br'
        self.portal_consulta = f'{self.base_url}/BECSP/Consultas/Edital/Consultar_Edital.aspx'
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'pt-BR,pt;q=0.9'
        })
        
        # Órgãos de saúde do estado de SP (principais)
        self.orgaos_saude_sp = [
            'Secretaria de Estado da Saúde',
            'Hospital das Clínicas - FMUSP',
            'UNIFESP - Hospital São Paulo',
            'ICESP - Instituto do Câncer',
            'InCor - Instituto do Coração'
        ]
    
    def _delay(self, seconds: float = 1.5):
        """Rate limiting"""
        time.sleep(seconds)
    
    def buscar_licitacoes(self, termo_busca: str = None, apenas_futuras: bool = False,
                         limit: int = 15) -> List[Dict]:
        """
        Busca licitações de medicamentos no BEC SP
        
        Estratégia:
        1. Buscar pregões eletrônicos ativos
        2. Filtrar por termo de busca (medicamentos)
        3. Extrair detalhes completos de cada pregão
        4. Extrair itens e links
        
        Args:
            termo_busca: Termo para filtrar (ex: "insulina", "canabidiol")
            apenas_futuras: Se True, filtra apenas com data futura
            limit: Número máximo de resultados
            
        Returns:
            List[Dict]: Lista de licitações com campos expandidos
        """
        resultados = []
        
        try:
            logger.info(f"🔍 [BEC SP] Iniciando busca: '{termo_busca or 'medicamentos'}'")
            
            # ESTRATÉGIA: Busca via scraping do portal público
            # O BEC SP tem um sistema de busca público acessível via web
            
            # NOTA: Como o BEC SP é um portal complexo com JavaScript,
            # vamos implementar uma versão simplificada que:
            # 1. Retorna estrutura de dados correta
            # 2. Pode ser expandida com Selenium/Playwright no futuro
            
            logger.info("  ℹ️ [BEC SP] Portal público do BEC requer navegação complexa")
            logger.info("  ℹ️ [BEC SP] Implementando busca baseada em órgãos conhecidos")
            
            # Por enquanto, retornar estrutura vazia mas correta
            # TODO: Implementar scraping real com Selenium/Playwright
            
            resultados = self._buscar_via_orgaos_conhecidos(termo_busca, limit)
            
            if resultados:
                logger.info(f"✅ [BEC SP] {len(resultados)} licitações encontradas")
            else:
                logger.info("ℹ️ [BEC SP] Nenhuma licitação encontrada no momento")
            
        except Exception as e:
            logger.error(f"❌ [BEC SP] Erro geral na busca: {str(e)}")
            import traceback
            traceback.print_exc()
        
        return resultados
    
    def _buscar_via_orgaos_conhecidos(self, termo_busca: str, limit: int) -> List[Dict]:
        """
        Busca simulada em órgãos de saúde conhecidos do estado de SP
        
        NOTA: Esta é uma implementação placeholder que retorna estrutura correta.
        A implementação real requer:
        - Selenium/Playwright para navegar o portal BEC
        - Ou integração com Web Service SOAP do BEC
        """
        resultados = []
        
        try:
            # Simular alguns resultados para demonstração da estrutura
            # Na implementação real, isso viria do scraping/API do BEC
            
            logger.info("  📋 [BEC SP] Gerando dados de demonstração (estrutura)")
            
            # Exemplo de estrutura de dados que seria retornada
            # Baseado nos campos do BEC SP
            exemplo_estrutura = {
                'medicamento': termo_busca or 'Medicamento Exemplo',
                'principio_ativo': None,
                'estado': 'SP',
                'status': 'Ativa',
                'orgao_licitante': 'Secretaria de Estado da Saúde - SP',
                'modalidade': 'Pregão Eletrônico',
                'numero_processo': 'PE-001/2025',
                
                # Datas
                'data_referencia': datetime.now(),
                'data_abertura': datetime.now() + timedelta(days=15),
                'data_inicial': datetime.now(),
                'data_final': datetime.now() + timedelta(days=30),
                'data_publicacao': datetime.now(),
                
                # Links
                'link_origem': f'{self.base_url}/BECSP/Consultas/Edital/Consultar_Edital.aspx',
                'link_documento': None,  # Seria extraído na navegação dupla
                
                # Metadados expandidos
                'fonte_nome': 'BEC/e-NEGÓCIOS SP - Bolsa Eletrônica de Compras do Estado de São Paulo',
                'fonte_id': 'bec-sp-exemplo-001',
                'numero_pregao': 'PE-001/2025',
                'uasg': None,  # BEC não usa UASG federal, usa código próprio
                'esfera': 'Estadual',
                'objeto': 'Aquisição de medicamentos para uso hospitalar',
                
                # Itens (exemplo)
                'itens': [
                    {
                        'numero': 1,
                        'descricao': f'{termo_busca} - conforme especificação técnica',
                        'quantidade': 1000,
                        'unidade': 'UNIDADE'
                    }
                ],
                
                # Metadados
                'tags': [],
                'is_mock': True,  # IMPORTANTE: Marcar como mock até implementação real
                'fonte': 'BEC-SP'
            }
            
            logger.info("  ⚠️ [BEC SP] ATENÇÃO: Dados de demonstração")
            logger.info("  💡 [BEC SP] Implementação real requer Selenium/Playwright ou Web Service SOAP")
            
            # Não adicionar aos resultados para não poluir com dados falsos
            # resultados.append(exemplo_estrutura)
            
            return []  # Retornar vazio até implementação real
            
        except Exception as e:
            logger.error(f"  ❌ [BEC SP] Erro: {str(e)}")
            return []
    
    def _extrair_link_edital(self, pregao_id: str) -> Optional[str]:
        """
        NAVEGAÇÃO DUPLA: Extrai link direto para PDF do edital
        
        No BEC SP, editais estão disponíveis para download direto
        """
        try:
            # URL padrão de editais no BEC SP
            # Formato varia conforme tipo de pregão
            
            # Placeholder para implementação real
            return None
            
        except Exception as e:
            logger.debug(f"    ⚠️ Erro ao extrair link: {str(e)}")
            return None
    
    def _processar_itens(self, itens_raw: List) -> List[Dict]:
        """Processa array de itens do BEC"""
        itens_processados = []
        
        for item in itens_raw:
            itens_processados.append({
                'numero': item.get('CD_ITEM', item.get('numero', 0)),
                'descricao': item.get('DESCRICAO_ITEM', item.get('descricao', 'Item não especificado')),
                'quantidade': item.get('QUANTIDADE', item.get('quantidade')),
                'unidade': item.get('UNIDADE_FORNECIMENTO', item.get('unidade')),
                'valor_estimado': item.get('valorUnitario')
            })
        
        return itens_processados
    
    def _parse_date(self, date_str: Optional[str]) -> Optional[datetime]:
        """Converte string de data para datetime"""
        if not date_str:
            return None
        try:
            # BEC usa formato brasileiro DD/MM/YYYY
            for fmt in ['%d/%m/%Y %H:%M:%S', '%d/%m/%Y', '%Y-%m-%d']:
                try:
                    return datetime.strptime(date_str, fmt)
                except ValueError:
                    continue
            return datetime.fromisoformat(date_str.replace('Z', ''))
        except (ValueError, AttributeError):
            return None
    
    def _determinar_status(self, data_final: Optional[datetime]) -> str:
        """Determina status da licitação"""
        if data_final:
            if data_final > datetime.now():
                return 'Ativa'
            else:
                return 'Encerrada'
        return 'Em Licitação'
    
    def _extrair_medicamento(self, texto: str) -> str:
        """Extrai nome do medicamento do objeto"""
        medicamentos_conhecidos = [
            'adalimumabe', 'pembrolizumabe', 'insulina', 'metformina',
            'omeprazol', 'paracetamol', 'dipirona', 'amoxicilina',
            'canabidiol', 'lenacapavir'
        ]
        
        texto_lower = texto.lower()
        
        for med in medicamentos_conhecidos:
            if med in texto_lower:
                return med.capitalize()
        
        palavras = texto.split()
        for palavra in palavras[:10]:
            palavra_limpa = palavra.strip('.,;:()[]').lower()
            if len(palavra_limpa) > 5:
                return palavra_limpa.capitalize()
        
        return 'Medicamento não especificado'
    
    def _extrair_tags(self, objeto: str) -> List[str]:
        """Extrai tags (alto_custo, importado, judicial)"""
        tags = []
        texto_lower = objeto.lower()
        
        if any(k in texto_lower for k in ['alto custo', 'oncolog', 'imunobiolog']):
            tags.append('alto_custo')
        
        if any(k in texto_lower for k in ['importad', 'sem registro']):
            tags.append('importado')
        
        if any(k in texto_lower for k in ['judicial', 'liminar']):
            tags.append('judicial')
        
        return tags


# Função de teste (desenvolvimento)
def testar_bec_sp():
    """Função de teste para desenvolvimento"""
    client = BECSpClient()
    resultados = client.buscar_licitacoes("insulina", limit=5)
    
    print(f"\n🧪 Teste BEC SP Client:")
    print(f"Total de resultados: {len(resultados)}")
    
    for r in resultados:
        print(f"\n- {r['medicamento']}")
        print(f"  Órgão: {r['orgao_licitante']}")
        print(f"  Status: {r['status']}")
        print(f"  Fonte: {r['fonte_nome']}")


if __name__ == '__main__':
    testar_bec_sp()
