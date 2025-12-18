"""
Classificador de Oportunidades - Padrão Effecti
=================================================

🎯 OBJETIVO:
Classificar CORRETAMENTE cada licitação como:
- ATIVA: Oportunidade real, acionável agora
- FUTURA: Publicada, mas abertura distante
- ENCERRADA: Prazo já passou

🚫 PROBLEMA ANTERIOR:
O sistema tratava qualquer publicação como "válida", misturando:
- Processos antigos
- Processos futuros distantes  
- Processos encerrados
...como se fossem oportunidades acionáveis.

✅ SOLUÇÃO (PADRÃO EFFECTI):
Classificar ANTES de exibir, NUNCA misturar por padrão.

📌 REGRAS OFICIAIS DE STATUS:

ATIVA:
- data_abertura >= agora
- OU credenciamento com janela aberta
- Prazo máximo: 90 dias para abertura

FUTURA:
- publicada
- abertura > 90 dias no futuro

ENCERRADA:
- abertura já ocorreu
- OU status "encerrado" no PNCP/fonte
"""

from datetime import datetime, timezone, timedelta
from enum import Enum
from typing import Dict, Optional, List
import logging

logger = logging.getLogger(__name__)


class StatusOportunidade(str, Enum):
    """
    ENUM obrigatório de status de oportunidade
    
    🟢 ATIVA - Oportunidade real, acionável
    🟡 FUTURA - Publicada, abertura distante
    🔴 ENCERRADA - Prazo já passou
    """
    ATIVA = "ATIVA"
    FUTURA = "FUTURA"
    ENCERRADA = "ENCERRADA"


class ClassificadorOportunidade:
    """
    Classificador de oportunidades conforme Padrão Effecti
    
    Responsabilidades:
    1. Classificar status_oportunidade para cada edital
    2. Garantir que apenas ATIVAS apareçam no default
    3. Fornecer metadados para badges visuais
    """
    
    # Limite em dias para considerar "próxima" (ATIVA)
    LIMITE_DIAS_ATIVA = 90
    
    # Modalidades que são credenciamentos (sempre abertos enquanto vigentes)
    MODALIDADES_CREDENCIAMENTO = [
        "credenciamento",
        "chamamento público",
        "chamamento",
        "inexigibilidade",
    ]
    
    def __init__(self):
        pass
    
    def classificar(self, edital: Dict) -> Dict:
        """
        Classifica uma licitação e retorna com campos enriquecidos
        
        Adiciona:
        - status_oportunidade: ATIVA | FUTURA | ENCERRADA
        - badge_status: Dados para renderização do badge
        - is_acionavel: Boolean para filtro rápido
        
        Args:
            edital: Dict com dados da licitação
            
        Returns:
            edital enriquecido com classificação
        """
        agora = datetime.now(timezone.utc)
        
        # Extrair datas
        data_abertura = self._parse_data(edital.get('data_abertura'))
        data_publicacao = self._parse_data(edital.get('data_publicacao'))
        
        # Extrair modalidade
        modalidade = (edital.get('modalidade') or '').lower().strip()
        objeto = (edital.get('objeto') or '').lower()
        
        # Status da fonte (PNCP)
        status_fonte = (edital.get('status') or '').lower()
        
        # Classificar
        status = self._determinar_status(
            data_abertura=data_abertura,
            data_publicacao=data_publicacao,
            modalidade=modalidade,
            objeto=objeto,
            status_fonte=status_fonte,
            agora=agora
        )
        
        # Calcular dias até abertura
        dias_ate_abertura = None
        if data_abertura:
            delta = data_abertura - agora
            dias_ate_abertura = delta.days
        
        # Enriquecer edital
        edital['status_oportunidade'] = status.value
        edital['is_acionavel'] = status == StatusOportunidade.ATIVA
        edital['dias_ate_abertura'] = dias_ate_abertura
        
        # Badge para frontend
        edital['badge_status'] = self._gerar_badge(status, dias_ate_abertura)
        
        return edital
    
    def _determinar_status(
        self,
        data_abertura: Optional[datetime],
        data_publicacao: Optional[datetime],
        modalidade: str,
        objeto: str,
        status_fonte: str,
        agora: datetime
    ) -> StatusOportunidade:
        """
        Determina o status da oportunidade conforme regras Effecti
        """
        # Se status da fonte indica encerrado
        if status_fonte in ['encerrado', 'cancelado', 'revogado', 'anulado', 'homologado', 'adjudicado']:
            return StatusOportunidade.ENCERRADA
        
        # Se é credenciamento, verificar se ainda está vigente
        is_credenciamento = any(c in modalidade for c in self.MODALIDADES_CREDENCIAMENTO)
        is_credenciamento = is_credenciamento or 'credenciamento' in objeto
        
        if is_credenciamento:
            # Credenciamentos: se data_abertura é futura, está ATIVO
            if data_abertura and data_abertura >= agora:
                return StatusOportunidade.ATIVA
            # Se não tem data_abertura mas foi publicado recentemente, assume ATIVO
            if not data_abertura and data_publicacao:
                dias_desde_pub = (agora - data_publicacao).days
                if dias_desde_pub <= 365:  # Credenciamentos podem ficar abertos por 1 ano
                    return StatusOportunidade.ATIVA
        
        # Para outras modalidades
        if not data_abertura:
            # Sem data de abertura: verificar data de publicação
            if data_publicacao:
                dias_desde_pub = (agora - data_publicacao).days
                if dias_desde_pub <= self.LIMITE_DIAS_ATIVA:
                    return StatusOportunidade.FUTURA  # Recém publicado, sem data
                else:
                    return StatusOportunidade.ENCERRADA
            return StatusOportunidade.ENCERRADA
        
        # Com data de abertura
        dias_ate_abertura = (data_abertura - agora).days
        
        if dias_ate_abertura < 0:
            # Abertura já passou
            return StatusOportunidade.ENCERRADA
        
        if dias_ate_abertura <= self.LIMITE_DIAS_ATIVA:
            # Abertura dentro de 90 dias
            return StatusOportunidade.ATIVA
        
        # Abertura muito distante
        return StatusOportunidade.FUTURA
    
    def _parse_data(self, valor) -> Optional[datetime]:
        """Parse de data para datetime com timezone"""
        if not valor:
            return None
        
        if isinstance(valor, datetime):
            if valor.tzinfo is None:
                return valor.replace(tzinfo=timezone.utc)
            return valor
        
        if isinstance(valor, str):
            try:
                # Tentar ISO format
                dt = datetime.fromisoformat(valor.replace('Z', '+00:00'))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt
            except:
                pass
        
        return None
    
    def _gerar_badge(self, status: StatusOportunidade, dias: Optional[int]) -> Dict:
        """
        Gera dados para o badge visual no frontend
        """
        badges = {
            StatusOportunidade.ATIVA: {
                "cor": "green",
                "icone": "🟢",
                "texto": "ATIVA",
                "classe_css": "bg-green-100 text-green-800 border-green-200",
            },
            StatusOportunidade.FUTURA: {
                "cor": "yellow",
                "icone": "🟡",
                "texto": "FUTURA",
                "classe_css": "bg-yellow-100 text-yellow-800 border-yellow-200",
            },
            StatusOportunidade.ENCERRADA: {
                "cor": "red",
                "icone": "🔴",
                "texto": "ENCERRADA",
                "classe_css": "bg-red-100 text-red-800 border-red-200",
            },
        }
        
        badge = badges[status].copy()
        
        # Adicionar info de dias se disponível
        if dias is not None:
            if dias == 0:
                badge["subtexto"] = "Hoje!"
            elif dias == 1:
                badge["subtexto"] = "Amanhã"
            elif dias > 0:
                badge["subtexto"] = f"Em {dias} dias"
            else:
                badge["subtexto"] = f"Há {abs(dias)} dias"
        
        return badge
    
    def classificar_lote(self, editais: List[Dict]) -> List[Dict]:
        """Classifica uma lista de editais"""
        return [self.classificar(e) for e in editais]
    
    def filtrar_ativos(self, editais: List[Dict]) -> List[Dict]:
        """Retorna apenas editais com status ATIVO"""
        classificados = self.classificar_lote(editais)
        return [e for e in classificados if e.get('status_oportunidade') == StatusOportunidade.ATIVA.value]
    
    def filtrar_por_status(
        self, 
        editais: List[Dict], 
        incluir_ativas: bool = True,
        incluir_futuras: bool = False,
        incluir_encerradas: bool = False
    ) -> List[Dict]:
        """
        Filtra editais por status
        
        DEFAULT: Apenas ATIVAS (comportamento Effecti)
        """
        classificados = self.classificar_lote(editais)
        
        status_permitidos = set()
        if incluir_ativas:
            status_permitidos.add(StatusOportunidade.ATIVA.value)
        if incluir_futuras:
            status_permitidos.add(StatusOportunidade.FUTURA.value)
        if incluir_encerradas:
            status_permitidos.add(StatusOportunidade.ENCERRADA.value)
        
        return [e for e in classificados if e.get('status_oportunidade') in status_permitidos]


# Singleton
_instance = None

def get_classificador() -> ClassificadorOportunidade:
    """Retorna instância do classificador"""
    global _instance
    if _instance is None:
        _instance = ClassificadorOportunidade()
    return _instance
