"""
LinkResolverService - Resolução de Links de Editais
====================================================

🔐 DIRETRIZ OBRIGATÓRIA (Padrão Effecti)

Este serviço centraliza TODA a lógica de resolução de links de editais,
garantindo que o usuário SEMPRE consiga acessar o processo real.

Regra de Ouro: Link Útil ou Nada
- É proibido exibir links para datasets, portais de dados abertos ou páginas genéricas
- Se não houver link útil, indicar claramente ou usar fallback do PNCP

Prioridade de Resolução (OBRIGATÓRIA):
1. Link direto do processo no PNCP
2. Página oficial do processo no portal do órgão
3. PDF do edital ou aviso
4. Fallback documentado (portal do órgão com orientação)

Baseado no padrão Effecti - Sistema de referência para licitações.

Autor: GSM Buscador de Editais
Data: 2025-12-18
"""

import re
import logging
from typing import Dict, Optional, Tuple
from urllib.parse import urlencode, quote

logger = logging.getLogger(__name__)


class LinkResolverService:
    """
    Serviço centralizado para resolução de links de editais.
    
    TODA resolução de link deve passar por este serviço.
    Nenhum outro componente deve construir URLs de editais diretamente.
    """
    
    # Padrões de URL por portal/fonte
    PORTAL_PATTERNS = {
        # PNCP - Portal Nacional de Contratações Públicas
        'pncp': {
            'base': 'https://pncp.gov.br/app/editais',
            'busca': 'https://pncp.gov.br/app/editais?q={query}',
            'detalhe': 'https://pncp.gov.br/app/editais/{cnpj}/{ano}/{sequencial}',
        },
        # ComprasNet - Portal Federal
        'comprasnet': {
            'base': 'https://cnetmobile.estaleiro.serpro.gov.br',
            'pregao': 'https://cnetmobile.estaleiro.serpro.gov.br/comprasnet-web/public/compras/acompanhamento-compra?compra={uasg}/{numero}/{ano}',
            'busca': 'https://cnetmobile.estaleiro.serpro.gov.br/comprasnet-web/public/compras?q={query}',
        },
        # Licitações-e (Banco do Brasil)
        'licitacoes_e': {
            'base': 'https://www.licitacoes-e.com.br',
            'detalhe': 'https://www.licitacoes-e.com.br/aop/lct/licitacao/consulta.do?licitacao={numero}',
        },
        # BEC/SP - Bolsa Eletrônica de Compras SP
        'bec_sp': {
            'base': 'https://www.bec.sp.gov.br',
            'busca': 'https://www.bec.sp.gov.br/BEC_Pesquisa_OC.aspx?chave={numero}',
        },
        # Portais Estaduais
        'mg': {
            'base': 'https://www.compras.mg.gov.br',
            'busca': 'https://www.compras.mg.gov.br/index.php?option=com_pesquisa&view=pesquisa&Itemid=105&q={query}',
        },
        'sp_tce': {
            'base': 'https://www.tce.sp.gov.br',
            'transparencia': 'https://www.transparencia.tce.sp.gov.br/conjunto-de-dados',
        },
        'pr': {
            'base': 'https://www.comprasparana.pr.gov.br',
            'busca': 'https://www.comprasparana.pr.gov.br/consultas?q={query}',
        },
        'go': {
            'base': 'https://www.comprasgovernamentais.go.gov.br',
        },
    }
    
    # URLs inválidas que devem ser rejeitadas
    INVALID_URL_PATTERNS = [
        r'dados\.gov\.br',  # Datasets
        r'transparencia.*conjunto-de-dados',  # Portais de dados abertos
        r'github\.com',  # Repositórios
        r'\.csv$',  # Arquivos CSV diretos
        r'\.json$',  # Arquivos JSON diretos
        r'#$',  # Hash vazio
        r'javascript:',  # JavaScript void
    ]
    
    def __init__(self):
        """Inicializa o serviço de resolução de links."""
        self._cache = {}  # Cache de links resolvidos
    
    def resolver_link(self, edital: Dict) -> Dict[str, Optional[str]]:
        """
        Resolve o melhor link disponível para um edital.
        
        Segue a prioridade obrigatória:
        1. Link direto do processo no PNCP
        2. Página oficial do processo no portal do órgão
        3. PDF do edital ou aviso
        4. Fallback documentado
        
        Args:
            edital: Dict com dados do edital
            
        Returns:
            Dict com:
                - link_principal: URL principal (melhor disponível)
                - link_pncp: URL do PNCP (se disponível)
                - link_portal: URL do portal do órgão
                - link_pdf: URL do PDF (se disponível)
                - link_fallback: URL de fallback
                - tipo_link: Tipo do link principal ('pncp', 'portal', 'pdf', 'fallback')
                - aviso: Mensagem de aviso se link não ideal
        """
        resultado = {
            'link_principal': None,
            'link_pncp': None,
            'link_portal': None,
            'link_pdf': None,
            'link_fallback': None,
            'tipo_link': None,
            'aviso': None,
        }
        
        # Extrair dados do edital
        fonte = (edital.get('fonte') or '').upper()
        link_origem = edital.get('link_origem') or edital.get('link_edital')
        link_documento = edital.get('link_documento')
        numero_processo = edital.get('numero_processo') or edital.get('numero_pregao')
        cnpj = edital.get('cnpj_orgao')
        uasg = edital.get('uasg')
        id_externo = edital.get('id_externo') or edital.get('fonte_id')
        
        # 1. Tentar PNCP primeiro (PRIORIDADE MÁXIMA)
        link_pncp = self._resolver_pncp(edital)
        if link_pncp:
            resultado['link_pncp'] = link_pncp
            resultado['link_principal'] = link_pncp
            resultado['tipo_link'] = 'pncp'
        
        # 2. Tentar portal do órgão
        link_portal = self._resolver_portal(edital)
        if link_portal and self._validar_url(link_portal):
            resultado['link_portal'] = link_portal
            if not resultado['link_principal']:
                resultado['link_principal'] = link_portal
                resultado['tipo_link'] = 'portal'
        
        # 3. Verificar link de documento/PDF
        if link_documento and self._validar_url(link_documento):
            resultado['link_pdf'] = link_documento
            if not resultado['link_principal']:
                resultado['link_principal'] = link_documento
                resultado['tipo_link'] = 'pdf'
        
        # 4. Usar link de origem se válido
        if link_origem and self._validar_url(link_origem):
            if not resultado['link_portal']:
                resultado['link_portal'] = link_origem
            if not resultado['link_principal']:
                resultado['link_principal'] = link_origem
                resultado['tipo_link'] = 'portal'
        
        # 5. Fallback: construir busca no PNCP
        if not resultado['link_principal']:
            resultado['link_fallback'] = self._construir_fallback(edital)
            resultado['link_principal'] = resultado['link_fallback']
            resultado['tipo_link'] = 'fallback'
            resultado['aviso'] = 'Link direto indisponível. Busca no PNCP.'
        
        return resultado
    
    def _resolver_pncp(self, edital: Dict) -> Optional[str]:
        """
        Constrói URL do PNCP para o edital.
        
        Formatos suportados:
        - CNPJ + Ano + Sequencial: /editais/{cnpj}/{ano}/{sequencial}
        - ID externo PNCP: /editais?q={id}
        - Número do processo: /editais?q={numero}
        """
        cnpj = edital.get('cnpj_orgao')
        id_externo = edital.get('id_externo') or edital.get('fonte_id')
        numero_processo = edital.get('numero_processo')
        
        # Se tem ID externo do PNCP, usar busca direta
        if id_externo and 'pncp' in str(edital.get('fonte', '')).lower():
            return f"https://pncp.gov.br/app/editais?q={quote(str(id_externo))}"
        
        # Se tem CNPJ, tentar construir URL estruturada
        if cnpj:
            # Extrair ano e sequencial do número do processo
            if numero_processo:
                match = re.search(r'(\d{4})[/\-]?(\d+)', str(numero_processo))
                if match:
                    ano = match.group(1)
                    sequencial = match.group(2)
                    return f"https://pncp.gov.br/app/editais/{cnpj}/{ano}/{sequencial}"
        
        # Fallback: busca por número
        if numero_processo:
            return f"https://pncp.gov.br/app/editais?q={quote(str(numero_processo))}"
        
        return None
    
    def _resolver_portal(self, edital: Dict) -> Optional[str]:
        """
        Resolve URL do portal específico do órgão.
        
        Suporta:
        - ComprasNet (Federal)
        - BEC/SP
        - Compras MG
        - Compras Paraná
        - Licitações-e
        """
        fonte = (edital.get('fonte') or '').upper()
        link_origem = edital.get('link_origem')
        numero = edital.get('numero_processo') or edital.get('numero_pregao')
        uasg = edital.get('uasg')
        
        # Se já tem link de origem válido, usar
        if link_origem and self._validar_url(link_origem):
            return link_origem
        
        # ComprasNet
        if 'COMPRASNET' in fonte and uasg and numero:
            # Extrair ano do número
            match = re.search(r'(\d+)[/\-](\d{4})', str(numero))
            if match:
                num = match.group(1)
                ano = match.group(2)
                return f"https://cnetmobile.estaleiro.serpro.gov.br/comprasnet-web/public/compras/acompanhamento-compra?compra={uasg}/{num}/{ano}"
        
        # BEC/SP
        if 'BEC' in fonte or 'SP' in fonte:
            if numero:
                return f"https://www.bec.sp.gov.br/BEC_Pesquisa_OC.aspx?chave={quote(str(numero))}"
        
        # Licitações-e
        if 'LICITACOES-E' in fonte or 'BB' in fonte:
            if numero:
                return f"https://www.licitacoes-e.com.br/aop/lct/licitacao/consulta.do?licitacao={quote(str(numero))}"
        
        return None
    
    def _construir_fallback(self, edital: Dict) -> str:
        """
        Constrói URL de fallback quando não há link direto.
        
        Sempre direciona para busca no PNCP.
        """
        numero = edital.get('numero_processo') or edital.get('numero_pregao') or ''
        orgao = edital.get('orgao') or edital.get('orgao_licitante') or ''
        
        # Construir query de busca
        query_parts = []
        if numero:
            query_parts.append(str(numero))
        if orgao and len(orgao) > 5:
            # Pegar primeiras palavras do órgão
            palavras = orgao.split()[:3]
            query_parts.extend(palavras)
        
        query = ' '.join(query_parts) if query_parts else 'licitação'
        return f"https://pncp.gov.br/app/editais?q={quote(query)}"
    
    def _validar_url(self, url: str) -> bool:
        """
        Valida se URL é útil (não é dataset, página genérica, etc).
        
        Rejeita:
        - Portais de dados abertos
        - Datasets
        - Links vazios ou inválidos
        """
        if not url or not isinstance(url, str):
            return False
        
        url = url.strip()
        
        # Verificar se é URL válida
        if not url.startswith(('http://', 'https://')):
            return False
        
        # Verificar padrões inválidos
        for pattern in self.INVALID_URL_PATTERNS:
            if re.search(pattern, url, re.IGNORECASE):
                logger.debug(f"URL rejeitada (padrão inválido): {url}")
                return False
        
        # Verificar se URL não está incompleta
        if url.endswith('=') or url.endswith('chave='):
            return False
        
        return True
    
    def enriquecer_edital(self, edital: Dict) -> Dict:
        """
        Enriquece edital com links resolvidos.
        
        Este método deve ser chamado pelo NormalizadorGenerico
        durante o processo de normalização.
        
        Args:
            edital: Dict do edital
            
        Returns:
            Dict do edital com campos de link enriquecidos
        """
        links = self.resolver_link(edital)
        
        # Atualizar campos do edital
        edital['link_edital'] = links['link_principal']
        edital['link_pncp'] = links['link_pncp']
        edital['link_portal_orgao'] = links['link_portal']
        edital['link_pdf'] = links['link_pdf']
        edital['tipo_link'] = links['tipo_link']
        
        if links['aviso']:
            edital['aviso_link'] = links['aviso']
        
        return edital
    
    def formatar_numero_effecti(self, edital: Dict) -> str:
        """
        Formata número no padrão Effecti.
        
        Formato: {Portal} - {Número}/{Ano} - {UASG}
        Exemplo: CN - 90029/2025 - 160143
        
        Args:
            edital: Dict do edital
            
        Returns:
            String formatada no padrão Effecti
        """
        fonte = (edital.get('fonte') or 'OUTRO').upper()
        numero = edital.get('numero_processo') or edital.get('numero_pregao') or ''
        uasg = edital.get('uasg') or ''
        
        # Mapear fonte para sigla
        siglas = {
            'COMPRASNET': 'CN',
            'PNCP': 'PNCP',
            'BEC': 'BEC',
            'LICITACOES-E': 'LIC-E',
            'ESTADUAL': 'EST',
            'MUNICIPAL': 'MUN',
        }
        
        sigla = 'OUTRO'
        for key, value in siglas.items():
            if key in fonte:
                sigla = value
                break
        
        # Formatar número
        if uasg:
            return f"{sigla} - {numero} - {uasg}"
        else:
            return f"{sigla} - {numero}"


# Instância global (singleton)
_link_resolver_instance = None


def get_link_resolver() -> LinkResolverService:
    """Retorna instância do LinkResolverService (singleton)."""
    global _link_resolver_instance
    if _link_resolver_instance is None:
        _link_resolver_instance = LinkResolverService()
    return _link_resolver_instance
