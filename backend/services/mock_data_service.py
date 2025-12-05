from typing import List, Dict
from datetime import datetime, timedelta
import random

class MockDataService:
    def __init__(self):
        # 24 estados mockados (exceto CE, ES, SP)
        self.estados_mock = [
            'AC', 'AL', 'AP', 'AM', 'BA', 'DF', 'GO', 'MA', 'MT', 'MS', 
            'MG', 'PA', 'PB', 'PR', 'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 
            'RR', 'SC', 'SE', 'TO'
        ]
        
        self.status_list = [
            'Em Licitação',
            'Contratado',
            'Fornecimento Judicial',
            'Em Análise',
            'Suspenso'
        ]
        
        self.modalidades = [
            'Pregão Eletrônico',
            'Dispensa de Licitação',
            'Inexigibilidade',
            'Concorrência',
            'Sistema de Registro de Preços'
        ]
        
        self.tags_pool = [
            ['alto_custo'],
            ['importado'],
            ['judicial'],
            ['alto_custo', 'importado'],
            ['alto_custo', 'judicial'],
            []
        ]
    
    def gerar_dados_mock(self, medicamento: str, quantidade: int = 10) -> List[Dict]:
        """Gera dados mockados para estados sem scraping real"""
        resultados = []
        
        # Selecionar estados aleatórios
        estados_selecionados = random.sample(self.estados_mock, min(quantidade, len(self.estados_mock)))
        
        for estado in estados_selecionados:
            dias_atras = random.randint(1, 90)
            data_ref = datetime.now() - timedelta(days=dias_atras)
            
            resultado = {
                'medicamento': medicamento,
                'principio_ativo': None,
                'estado': estado,
                'status': random.choice(self.status_list),
                'orgao_licitante': f'Secretaria de Saúde do Estado - {estado}',
                'modalidade': random.choice(self.modalidades),
                'numero_processo': f'{estado}-{datetime.now().year}-{random.randint(1000, 9999)}',
                'data_referencia': data_ref,
                'link_origem': f'https://compras.{estado.lower()}.gov.br',
                'tags': random.choice(self.tags_pool),
                'is_mock': True
            }
            resultados.append(resultado)
        
        return resultados
