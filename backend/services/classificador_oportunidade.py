"""
Classificador de Oportunidades - Padrão Effecti V2
====================================================

🎯 OBJETIVO:
Classificar CORRETAMENTE cada licitação considerando TIPO DE MODALIDADE.

📌 REGRAS V2 (REFINADAS):

1) MODALIDADES COMPETITIVAS (Pregão, Concorrência, RDC, Tomada de Preços, etc.)
   - ATIVA: data_abertura >= hoje E data_abertura <= hoje + 60 dias
   - FUTURA: data_abertura > hoje + 60 dias
   - ENCERRADA: data_abertura < hoje
   - DESCARTE: Se (data_abertura - data_publicacao) > 60 dias → Não é ATIVA

2) MODALIDADES ADMINISTRATIVAS/CONTÍNUAS (Credenciamento, Chamamento, Cadastro, etc.)
   - NUNCA são ATIVAS por default
   - Classificadas como: REGISTRO_CONTINUO
   - Só aparecem se usuário marcar explicitamente "Incluir credenciamentos"

3) COMPORTAMENTO DEFAULT:
   - Feed principal = SOMENTE oportunidades competitivas realmente acionáveis
   - Nenhum credenciamento antigo aparece por padrão

🚫 PROBLEMA ANTERIOR:
Credenciamentos de 2023/2024 com vigência até 31/12/2025 apareciam como ATIVOS,
quando na verdade são processos administrativos contínuos, NÃO oportunidades competitivas.
"""

from datetime import datetime, timezone, timedelta
from enum import Enum
from typing import Dict, Optional, List
import logging

logger = logging.getLogger(__name__)


class StatusOportunidade(str, Enum):
    """
    ENUM de status de oportunidade - V2 com REGISTRO_CONTINUO
    
    🟢 ATIVA - Oportunidade competitiva real, acionável agora (até 60 dias)
    🟡 FUTURA - Oportunidade competitiva publicada, abertura > 60 dias
    🔴 ENCERRADA - Prazo já passou ou status encerrado
    🔵 REGISTRO_CONTINUO - Credenciamento/Chamamento (não aparece por default)
    """
    ATIVA = "ATIVA"
    FUTURA = "FUTURA"
    ENCERRADA = "ENCERRADA"
    REGISTRO_CONTINUO = "REGISTRO_CONTINUO"


class TipoModalidade(str, Enum):
    """Tipos de modalidade para classificação"""
    COMPETITIVA = "COMPETITIVA"
    ADMINISTRATIVA = "ADMINISTRATIVA"


class ClassificadorOportunidade:
    """
    Classificador de oportunidades V2 - Com distinção por TIPO DE MODALIDADE
    
    🎯 PADRÃO EFFECTI V2:
    - Separa modalidades COMPETITIVAS de ADMINISTRATIVAS
    - Credenciamentos NUNCA aparecem como ATIVAS por default
    - Apenas processos competitivos com abertura próxima são ATIVAS
    """
    
    # Limite em dias para considerar ATIVA (modalidades competitivas)
    LIMITE_DIAS_ATIVA = 60  # Reduzido de 90 para 60 dias
    
    # Limite máximo entre publicação e abertura para ser considerado válido
    MAX_DIAS_PUB_ABERTURA = 60
    
    # =====================================================================
    # MODALIDADES COMPETITIVAS - Oportunidades reais
    # =====================================================================
    MODALIDADES_COMPETITIVAS = [
        "pregão",
        "pregao",
        "pregão eletrônico",
        "pregao eletronico",
        "concorrência",
        "concorrencia",
        "concorrência pública",
        "concorrencia publica",
        "tomada de preços",
        "tomada de precos",
        "convite",
        "leilão",
        "leilao",
        "rdc",
        "regime diferenciado",
        "diálogo competitivo",
        "dialogo competitivo",
        "cotação eletrônica",
        "cotacao eletronica",
        "dispensa eletrônica",
        "dispensa eletronica",
        "dispensa de licitação",
        "dispensa",
    ]
    
    # =====================================================================
    # MODALIDADES ADMINISTRATIVAS/CONTÍNUAS - NÃO são oportunidades competitivas
    # =====================================================================
    MODALIDADES_ADMINISTRATIVAS = [
        "credenciamento",
        "chamamento",
        "chamamento público",
        "chamamento publico",
        "cadastro",
        "registro de preços",  # Pode ser ambíguo, mas geralmente é contínuo
        "inexigibilidade",
        "ata de registro",
        "adesão",
        "adesao",
        "sistema de registro",
        "srp",
    ]
    
    def __init__(self):
        pass
    
    def _identificar_tipo_modalidade(self, modalidade: str, objeto: str) -> TipoModalidade:
        """
        Identifica se a modalidade é COMPETITIVA ou ADMINISTRATIVA
        
        Prioriza identificar ADMINISTRATIVA (para excluir do default)
        """
        modalidade_lower = modalidade.lower().strip()
        objeto_lower = objeto.lower() if objeto else ""
        
        # Primeiro verificar se é ADMINISTRATIVA
        for admin in self.MODALIDADES_ADMINISTRATIVAS:
            if admin in modalidade_lower:
                return TipoModalidade.ADMINISTRATIVA
            if admin in objeto_lower:
                return TipoModalidade.ADMINISTRATIVA
        
        # Se contém "credenciamento" em qualquer lugar
        if "credenciamento" in modalidade_lower or "credenciamento" in objeto_lower:
            return TipoModalidade.ADMINISTRATIVA
        
        # Se contém "chamamento" em qualquer lugar
        if "chamamento" in modalidade_lower or "chamamento" in objeto_lower:
            return TipoModalidade.ADMINISTRATIVA
        
        # Verificar se é COMPETITIVA conhecida
        for comp in self.MODALIDADES_COMPETITIVAS:
            if comp in modalidade_lower:
                return TipoModalidade.COMPETITIVA
        
        # Default: assume competitiva (para não perder oportunidades)
        return TipoModalidade.COMPETITIVA
    
    def classificar(self, edital: Dict) -> Dict:
        """
        Classifica uma licitação considerando TIPO DE MODALIDADE
        
        Adiciona:
        - status_oportunidade: ATIVA | FUTURA | ENCERRADA | REGISTRO_CONTINUO
        - tipo_modalidade: COMPETITIVA | ADMINISTRATIVA
        - badge_status: Dados para renderização do badge
        - is_acionavel: Boolean - True SOMENTE para ATIVAS competitivas
        - is_registro_continuo: Boolean - True para credenciamentos/chamamentos
        
        Args:
            edital: Dict com dados da licitação
            
        Returns:
            edital enriquecido com classificação
        """
        agora = datetime.now(timezone.utc)
        
        # Extrair datas
        data_abertura = self._parse_data(edital.get('data_abertura'))
        data_publicacao = self._parse_data(edital.get('data_publicacao'))
        
        # Extrair modalidade e objeto
        modalidade = edital.get('modalidade') or edital.get('tipo_modalidade') or ''
        objeto = edital.get('objeto') or ''
        
        # Status da fonte (PNCP)
        status_fonte = (edital.get('status') or '').lower()
        
        # =====================================================================
        # 1. IDENTIFICAR TIPO DE MODALIDADE
        # =====================================================================
        tipo_modalidade = self._identificar_tipo_modalidade(modalidade, objeto)
        
        # =====================================================================
        # 2. CLASSIFICAR BASEADO NO TIPO
        # =====================================================================
        if tipo_modalidade == TipoModalidade.ADMINISTRATIVA:
            status = self._classificar_administrativa(
                data_abertura=data_abertura,
                data_publicacao=data_publicacao,
                status_fonte=status_fonte,
                agora=agora
            )
        else:
            status = self._classificar_competitiva(
                data_abertura=data_abertura,
                data_publicacao=data_publicacao,
                status_fonte=status_fonte,
                agora=agora
            )
        
        # =====================================================================
        # 3. CALCULAR METADADOS
        # =====================================================================
        dias_ate_abertura = None
        if data_abertura:
            delta = data_abertura - agora
            dias_ate_abertura = delta.days
        
        # =====================================================================
        # 4. ENRIQUECER EDITAL
        # =====================================================================
        edital['status_oportunidade'] = status.value
        edital['tipo_modalidade'] = tipo_modalidade.value
        
        # is_acionavel = True SOMENTE para ATIVAS competitivas
        edital['is_acionavel'] = (
            status == StatusOportunidade.ATIVA and 
            tipo_modalidade == TipoModalidade.COMPETITIVA
        )
        
        # Flag específica para registros contínuos
        edital['is_registro_continuo'] = (
            tipo_modalidade == TipoModalidade.ADMINISTRATIVA or 
            status == StatusOportunidade.REGISTRO_CONTINUO
        )
        
        edital['dias_ate_abertura'] = dias_ate_abertura
        
        # Badge para frontend
        edital['badge_status'] = self._gerar_badge(status, dias_ate_abertura, tipo_modalidade)
        
        return edital
    
    def _classificar_competitiva(
        self,
        data_abertura: Optional[datetime],
        data_publicacao: Optional[datetime],
        status_fonte: str,
        agora: datetime
    ) -> StatusOportunidade:
        """
        Classifica MODALIDADE COMPETITIVA
        
        Regras:
        - ATIVA: abertura >= hoje E abertura <= hoje + 60 dias
        - FUTURA: abertura > hoje + 60 dias
        - ENCERRADA: abertura < hoje OU status encerrado
        - DESCARTE: Se (abertura - publicação) > 60 dias → FUTURA (não ATIVA)
        """
        # Status da fonte indica encerrado
        if status_fonte in ['encerrado', 'cancelado', 'revogado', 'anulado', 'homologado', 'adjudicado']:
            return StatusOportunidade.ENCERRADA
        
        # Sem data de abertura
        if not data_abertura:
            if data_publicacao:
                dias_desde_pub = (agora - data_publicacao).days
                if dias_desde_pub <= 30:  # Publicação muito recente
                    return StatusOportunidade.FUTURA
            return StatusOportunidade.ENCERRADA
        
        # Com data de abertura
        dias_ate_abertura = (data_abertura - agora).days
        
        # Abertura já passou
        if dias_ate_abertura < 0:
            return StatusOportunidade.ENCERRADA
        
        # Verificar intervalo publicação-abertura (anti-fraude)
        if data_publicacao:
            dias_pub_abertura = (data_abertura - data_publicacao).days
            if dias_pub_abertura > self.MAX_DIAS_PUB_ABERTURA:
                # Intervalo muito longo = provavelmente vigência, não oportunidade
                logger.debug(f"Descartando como ATIVA: intervalo pub-abertura = {dias_pub_abertura} dias")
                return StatusOportunidade.FUTURA
        
        # Abertura dentro do limite de 60 dias
        if dias_ate_abertura <= self.LIMITE_DIAS_ATIVA:
            return StatusOportunidade.ATIVA
        
        # Abertura distante
        return StatusOportunidade.FUTURA
    
    def _classificar_administrativa(
        self,
        data_abertura: Optional[datetime],
        data_publicacao: Optional[datetime],
        status_fonte: str,
        agora: datetime
    ) -> StatusOportunidade:
        """
        Classifica MODALIDADE ADMINISTRATIVA (Credenciamento, Chamamento, etc.)
        
        🚫 NUNCA retorna ATIVA - sempre REGISTRO_CONTINUO ou ENCERRADA
        
        Regras:
        - REGISTRO_CONTINUO: Se vigência ainda não expirou
        - ENCERRADA: Se vigência expirou ou status encerrado
        """
        # Status da fonte indica encerrado
        if status_fonte in ['encerrado', 'cancelado', 'revogado', 'anulado', 'homologado', 'adjudicado', 'suspenso']:
            return StatusOportunidade.ENCERRADA
        
        # Para credenciamentos, data_abertura geralmente é data de vigência/encerramento
        if data_abertura:
            dias_ate_encerramento = (data_abertura - agora).days
            if dias_ate_encerramento < 0:
                return StatusOportunidade.ENCERRADA
        
        # Se publicação é muito antiga (> 2 anos), considerar encerrado
        if data_publicacao:
            dias_desde_pub = (agora - data_publicacao).days
            if dias_desde_pub > 730:  # 2 anos
                return StatusOportunidade.ENCERRADA
        
        # Credenciamento/Chamamento vigente = REGISTRO_CONTINUO (não ATIVA!)
        return StatusOportunidade.REGISTRO_CONTINUO
    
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
    
    def _gerar_badge(
        self, 
        status: StatusOportunidade, 
        dias: Optional[int],
        tipo_modalidade: TipoModalidade = TipoModalidade.COMPETITIVA
    ) -> Dict:
        """
        Gera dados para o badge visual no frontend
        """
        badges = {
            StatusOportunidade.ATIVA: {
                "cor": "green",
                "icone": "🟢",
                "texto": "ATIVA",
                "classe_css": "bg-green-500 text-white border-green-600",
            },
            StatusOportunidade.FUTURA: {
                "cor": "yellow",
                "icone": "🟡",
                "texto": "FUTURA",
                "classe_css": "bg-yellow-500 text-white border-yellow-600",
            },
            StatusOportunidade.ENCERRADA: {
                "cor": "gray",
                "icone": "🔴",
                "texto": "ENCERRADA",
                "classe_css": "bg-gray-400 text-white border-gray-500",
            },
            StatusOportunidade.REGISTRO_CONTINUO: {
                "cor": "blue",
                "icone": "🔵",
                "texto": "REGISTRO CONTÍNUO",
                "classe_css": "bg-blue-400 text-white border-blue-500",
            },
        }
        
        badge = badges.get(status, badges[StatusOportunidade.ENCERRADA]).copy()
        
        # Adicionar info de dias se disponível
        if dias is not None:
            if status == StatusOportunidade.REGISTRO_CONTINUO:
                if dias > 0:
                    badge["subtexto"] = f"Vigente até {dias} dias"
                else:
                    badge["subtexto"] = "Vigência expirada"
            else:
                if dias == 0:
                    badge["subtexto"] = "Hoje!"
                elif dias == 1:
                    badge["subtexto"] = "Amanhã"
                elif dias > 0:
                    badge["subtexto"] = f"Em {dias} dias"
                else:
                    badge["subtexto"] = f"Há {abs(dias)} dias"
        
        # Adicionar info de tipo de modalidade
        badge["tipo_modalidade"] = tipo_modalidade.value
        
        return badge
    
    def classificar_lote(self, editais: List[Dict]) -> List[Dict]:
        """Classifica uma lista de editais"""
        return [self.classificar(e) for e in editais]
    
    def filtrar_ativos(self, editais: List[Dict]) -> List[Dict]:
        """
        Retorna apenas editais com status ATIVO E tipo COMPETITIVO
        
        🚫 EXCLUI credenciamentos/chamamentos por default
        """
        classificados = self.classificar_lote(editais)
        return [
            e for e in classificados 
            if e.get('status_oportunidade') == StatusOportunidade.ATIVA.value
            and e.get('tipo_modalidade') == TipoModalidade.COMPETITIVA.value
        ]
    
    def filtrar_por_status(
        self, 
        editais: List[Dict], 
        incluir_ativas: bool = True,
        incluir_futuras: bool = False,
        incluir_encerradas: bool = False,
        incluir_registros_continuos: bool = False  # NOVO PARÂMETRO
    ) -> List[Dict]:
        """
        Filtra editais por status
        
        DEFAULT V2: 
        - Apenas ATIVAS competitivas
        - NÃO inclui credenciamentos/chamamentos por padrão
        """
        classificados = self.classificar_lote(editais)
        
        status_permitidos = set()
        if incluir_ativas:
            status_permitidos.add(StatusOportunidade.ATIVA.value)
        if incluir_futuras:
            status_permitidos.add(StatusOportunidade.FUTURA.value)
        if incluir_encerradas:
            status_permitidos.add(StatusOportunidade.ENCERRADA.value)
        if incluir_registros_continuos:
            status_permitidos.add(StatusOportunidade.REGISTRO_CONTINUO.value)
        
        resultado = []
        for e in classificados:
            status = e.get('status_oportunidade')
            tipo = e.get('tipo_modalidade')
            
            # Se é ATIVA, verificar se é competitiva (exceto se incluir_registros_continuos)
            if status == StatusOportunidade.ATIVA.value:
                if tipo == TipoModalidade.ADMINISTRATIVA.value and not incluir_registros_continuos:
                    continue  # Pular credenciamentos mesmo que "ativos"
            
            if status in status_permitidos:
                resultado.append(e)
        
        return resultado


# Singleton
_instance = None

def get_classificador() -> ClassificadorOportunidade:
    """Retorna instância do classificador"""
    global _instance
    if _instance is None:
        _instance = ClassificadorOportunidade()
    return _instance
