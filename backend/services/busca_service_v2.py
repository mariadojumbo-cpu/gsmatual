"""
BuscaService V2 - Busca com Alto Recall (Padrão Effecti)
=========================================================

🎯 OBJETIVO: Maximizar recall (encontrar todos os editais relevantes)

PROBLEMA ANTERIOR:
- Busca limitada a campo 'objeto' em 'editais_normalizados'
- Não considerava tags, medicamentos, categorias
- Não expandia termos de saúde
- RESULTADO: "canabidiol" e "insulina" não retornavam resultados

SOLUÇÃO IMPLEMENTADA:
1. Busca em MÚLTIPLAS COLLECTIONS (editais_normalizados + licitacoes)
2. Busca em MÚLTIPLOS CAMPOS (objeto, medicamento, tags, orgao)
3. EXPANSÃO DE TERMOS para domínio de saúde
4. FALLBACK por tags quando não há match textual direto
5. RESOLUÇÃO PNCP até arquivos (Padrão Effecti)

CRITÉRIO DE SUCESSO:
Buscar "canabidiol", "insulina", "medicamento hospitalar" e encontrar editais reais.
"""

import asyncio
import logging
import re
import time
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, Set
from motor.motor_asyncio import AsyncIOMotorDatabase

# Importar o classificador de oportunidades (Padrão Effecti)
from services.classificador_oportunidade import get_classificador, StatusOportunidade

# Importar o serviço de extração de itens (Padrão Effecti)
from services.item_extractor_service import get_item_extractor

# Importar o scorer de relevância (P2)
from services.relevance_scorer import get_relevance_scorer

# Importar serviços P3 - Confiabilidade de Dados
from services.data_audit_service import get_data_audit_service
from services.quality_scorer import get_quality_scorer

# Importar resolver de links V2 (Padrão Effecti)
from services.link_resolver_service_v2 import get_link_resolver_v2

# Importar resolver PNCP (Padrão Effecti - resolve até arquivos)
from services.pncp_resolver_service import get_pncp_resolver

# Importar busca direta PNCP (fallback quando dados locais insuficientes)
from services.pncp_search_service import get_pncp_search

# 🆕 v4.1: Importar novas fontes (ComprasNet e BNC)
from services.comprasnet_search_service import get_comprasnet_search
from services.bnc_search_service import get_bnc_search
from services.search_audit_service import get_search_audit

logger = logging.getLogger(__name__)


# ==================== EXPANSÃO DE TERMOS (DOMÍNIO SAÚDE) ====================

EXPANSAO_TERMOS_SAUDE = {
    # Canabidiol e derivados
    'canabidiol': ['cbd', 'cannabis', 'cannabidiol', 'medicamento controlado', 'mevatyl', 'epidiolex'],
    'cbd': ['canabidiol', 'cannabis', 'cannabidiol'],
    
    # Insulina e diabetes
    'insulina': ['diabetes', 'medicamento biológico', 'medicamento injetável', 'glicemia', 'lantus', 'novorapid', 'humalog'],
    'diabetes': ['insulina', 'glicemia', 'antidiabético'],
    
    # 🆕 v4.1: Prolia/Denosumabe (medicamento para osteoporose)
    # 🔴 v4.4: Removido 'imunobiologico' (muito genérico) e 'osteoporose' (categoria, não medicamento)
    'prolia': ['denosumabe', 'denosumab', 'xgeva'],
    'denosumabe': ['prolia', 'denosumab', 'xgeva'],
    'denosumab': ['prolia', 'denosumabe', 'xgeva'],
    
    # Medicamentos genéricos
    'medicamento': ['fármaco', 'insumo farmacêutico', 'produto farmacêutico', 'remédio', 'droga'],
    'farmaco': ['medicamento', 'insumo farmacêutico'],
    'fármaco': ['medicamento', 'insumo farmacêutico'],
    
    # Hospitalar/Saúde
    'hospitalar': ['saúde', 'assistência médica', 'hospital', 'uti', 'upa'],
    'hospital': ['hospitalar', 'saúde', 'assistência médica', 'uti', 'upa', 'ubs'],
    'saude': ['saúde', 'hospitalar', 'médico', 'assistência médica'],
    'saúde': ['saude', 'hospitalar', 'médico', 'assistência médica'],
    
    # Equipamentos e insumos
    'equipamento médico': ['equipamento hospitalar', 'aparelho médico', 'dispositivo médico'],
    'insumo': ['material', 'consumível', 'descartável'],
    
    # Medicamentos específicos
    'adalimumabe': ['humira', 'biológico', 'artrite', 'imunobiológico'],
    'pembrolizumabe': ['keytruda', 'oncológico', 'imunoterapia'],
    'rituximabe': ['mabthera', 'biológico', 'linfoma'],
    
    # Categorias amplas
    'oncologia': ['oncológico', 'quimioterapia', 'radioterapia', 'câncer', 'tumor'],
    'cardiologia': ['cardiológico', 'coração', 'cardiovascular'],
    'odontologia': ['odontológico', 'dental', 'dentista'],
}

# Tags de saúde para fallback
TAGS_SAUDE = [
    'saude_geral', 'hospitalar', 'medicamentos', 'equipamentos_medicos',
    'laboratorio', 'insumos', 'odontologia', 'oftalmologia', 'oncologia',
    'cardiologia', 'saúde', 'médico', 'farmacêutico'
]


class BuscaServiceV2:
    """
    Serviço de Busca com Alto Recall
    
    Combina múltiplas estratégias para maximizar a chance de encontrar editais relevantes.
    """
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        # Collections para busca
        self.editais_normalizados = db.editais_normalizados
        self.licitacoes = db.licitacoes
        self.editais_sync = db.editais_sync
        
    def expandir_termos(self, termo: str) -> Set[str]:
        """
        Expande termo de busca incluindo sinônimos e termos relacionados
        
        Args:
            termo: Termo original da busca
            
        Returns:
            Set com termo original + expansões
        """
        termos = {termo.lower().strip()}
        
        # Normalizar (remover acentos para matching)
        termo_normalizado = self._normalizar_texto(termo)
        termos.add(termo_normalizado)
        
        # Buscar expansões
        for chave, expansoes in EXPANSAO_TERMOS_SAUDE.items():
            chave_norm = self._normalizar_texto(chave)
            
            # Se o termo contém a chave ou vice-versa
            if chave_norm in termo_normalizado or termo_normalizado in chave_norm:
                termos.update([self._normalizar_texto(e) for e in expansoes])
                termos.add(chave_norm)
        
        # Também buscar o termo em expansões de outras chaves
        for chave, expansoes in EXPANSAO_TERMOS_SAUDE.items():
            for exp in expansoes:
                if self._normalizar_texto(exp) in termo_normalizado:
                    termos.add(self._normalizar_texto(chave))
                    termos.update([self._normalizar_texto(e) for e in expansoes])
        
        return termos
    
    def _normalizar_texto(self, texto: str) -> str:
        """Remove acentos e converte para minúsculo"""
        if not texto:
            return ""
        import unicodedata
        texto = unicodedata.normalize('NFKD', texto)
        texto = ''.join(c for c in texto if not unicodedata.combining(c))
        return texto.lower().strip()
    
    async def buscar(
        self,
        termo_busca: str = None,
        keywords: List[str] = None,
        estados: List[str] = None,
        municipio: str = None,  # 🏙️ NOVO: Filtro por município (v3.6)
        modalidade: str = None,
        esfera: str = None,
        apenas_saude: bool = False,
        limit: int = 50,
        skip: int = 0,
        expandir_termos: bool = True,
        incluir_historico: bool = False,
        periodo_dias: int = 90,
        # 🎯 CLASSIFICAÇÃO DE OPORTUNIDADES V3 (PADRÃO EFFECTI)
        incluir_ativas: bool = True,
        incluir_futuras: bool = False,
        incluir_encerradas: bool = False,
        excluir_credenciamentos: bool = False,  # V3: INVERTIDO - excluir, não incluir!
        # 🔒 P3: CAMADA DE CONFIABILIDADE DE DADOS
        incluir_suspeitos: bool = False,  # P3: Incluir DATA_SUSPEITA no resultado
        incluir_planejamento: bool = False,  # P3: Incluir PLANEJAMENTO_LONGO no resultado
        limite_quality_score: int = 70  # P3: Score mínimo para feed default
    ) -> Dict[str, Any]:
        """
        Busca editais com alto recall, filtro temporal e CLASSIFICAÇÃO DE OPORTUNIDADES
        
        🎯 PADRÃO EFFECTI - CLASSIFICAÇÃO DE OPORTUNIDADES:
        - Por DEFAULT retorna APENAS oportunidades ATIVAS (acionáveis agora)
        - FUTURAS e ENCERRADAS só aparecem se explicitamente solicitadas
        
        🔒 FILTRO TEMPORAL (OBRIGATÓRIO POR DEFAULT):
        - Retorna APENAS processos recentes (últimos 90 dias) ou com abertura futura
        - Processos antigos só aparecem com incluir_historico=True
        
        Estratégia:
        1. Busca em editais_normalizados (PNCP) - FONTE PRINCIPAL
        2. Busca em licitacoes SOMENTE se tiver datas válidas
        3. Aplica filtro temporal rigoroso
        4. CLASSIFICA cada resultado (ATIVA/FUTURA/ENCERRADA)
        5. FILTRA por status_oportunidade (DEFAULT: apenas ATIVAS)
        6. Merge e deduplica resultados
        
        Args:
            termo_busca: Termo de busca principal
            keywords: Lista de keywords adicionais (busca híbrida)
            estados: Filtro por UF
            modalidade: Filtro por modalidade
            esfera: Filtro por esfera
            apenas_saude: Se True, filtra apenas editais de saúde
            limit: Máximo de resultados
            skip: Offset para paginação
            expandir_termos: Se True, expande termos com sinônimos
            incluir_historico: Se True, inclui processos antigos (DEFAULT: False)
            periodo_dias: Período em dias para considerar "recente" (DEFAULT: 90)
            incluir_ativas: Se True, inclui oportunidades ATIVAS (DEFAULT: True)
            incluir_futuras: Se True, inclui oportunidades FUTURAS (DEFAULT: False)
            incluir_encerradas: Se True, inclui oportunidades ENCERRADAS (DEFAULT: False)
            
        Returns:
            Dict com resultados classificados, total, metadados
        """
        inicio = datetime.now()
        
        # 🔒 CALCULAR LIMITES TEMPORAIS
        from datetime import timedelta
        agora = datetime.now(timezone.utc)
        limite_publicacao = agora - timedelta(days=periodo_dias)
        
        # 🎯 OBTER CLASSIFICADOR
        classificador = get_classificador()
        
        logger.info(f"🔍 [BUSCA-V2] Filtro temporal: {'DESATIVADO (histórico)' if incluir_historico else f'últimos {periodo_dias} dias'}")
        logger.info(f"🎯 [BUSCA-V2] Filtro status: ATIVAS={incluir_ativas}, FUTURAS={incluir_futuras}, ENCERRADAS={incluir_encerradas}")
        
        # Preparar termos de busca
        termos_originais = []
        if termo_busca and termo_busca.strip():
            termos_originais.append(termo_busca.strip())
        if keywords:
            termos_originais.extend([k.strip() for k in keywords if k.strip()])
        
        # Expandir termos se habilitado
        termos_expandidos = set()
        for termo in termos_originais:
            if expandir_termos:
                termos_expandidos.update(self.expandir_termos(termo))
            else:
                termos_expandidos.add(termo.lower())
        
        logger.info(f"🔍 [BUSCA-V2] Termos originais: {termos_originais}")
        logger.info(f"🔍 [BUSCA-V2] Termos expandidos: {list(termos_expandidos)[:10]}...")
        
        # Executar buscas em paralelo
        resultados_total = []
        
        # 1. Busca em editais_normalizados (FONTE PRINCIPAL - PNCP)
        r1 = await self._buscar_normalizados(
            termos=list(termos_expandidos),
            estados=estados,
            modalidade=modalidade,
            esfera=esfera,
            apenas_saude=apenas_saude,
            limit=limit * 3  # Buscar mais para ter margem após filtros
        )
        resultados_total.extend(r1)
        
        # 2. Busca em licitacoes SEMPRE (contém dados importantes como medicamentos)
        r2 = await self._buscar_licitacoes(
            termos=list(termos_expandidos),
            estados=estados,
            apenas_saude=apenas_saude,
            limit=limit * 3
        )
        resultados_total.extend(r2)
        
        # 3. Fallback: busca por tags se poucos resultados
        if len(resultados_total) < limit and termos_originais:
            r3 = await self._buscar_por_tags(
                termos=termos_originais,
                limite=limit
            )
            resultados_total.extend(r3)
        
        # 🔒 APLICAR FILTRO TEMPORAL (se não incluir histórico)
        if not incluir_historico:
            resultados_total = self._filtrar_por_data(
                resultados_total,
                limite_publicacao,
                agora
            )
        
        # Deduplicar resultados
        resultados_unicos = self._deduplicar_resultados(resultados_total)
        
        # 🏙️ FILTRO POR MUNICÍPIO (v3.6)
        if municipio and municipio.strip():
            municipio_lower = municipio.strip().lower()
            resultados_unicos = [
                r for r in resultados_unicos
                if municipio_lower in (r.get('municipio', '') or '').lower()
            ]
            logger.info(f"🏙️ [BUSCA-V2] Filtro por município '{municipio}': {len(resultados_unicos)} resultados")
        
        # 🎯 CLASSIFICAR CADA RESULTADO (PADRÃO EFFECTI)
        resultados_classificados = classificador.classificar_lote(resultados_unicos)
        
        # 🎯 FILTRAR POR STATUS DE OPORTUNIDADE V3
        resultados_filtrados = classificador.filtrar_por_status(
            resultados_classificados,
            incluir_ativas=incluir_ativas,
            incluir_futuras=incluir_futuras,
            incluir_encerradas=incluir_encerradas,
            excluir_credenciamentos=excluir_credenciamentos  # V3: Excluir se solicitado
        )
        
        # 📊 ESTATÍSTICAS PRÉ-FILTRO (para informação completa)
        contagem_pre_filtro = self._contar_por_status(resultados_classificados)
        
        logger.info(f"🎯 [BUSCA-V2] Pré-filtro: {contagem_pre_filtro}")
        
        # =====================================================================
        # 🎯 EXTRAÇÃO DE ITENS CORRESPONDENTES (PADRÃO EFFECTI)
        # =====================================================================
        tempo_itens_inicio = time.time()
        
        item_extractor = get_item_extractor()
        
        # Enriquecer com itens E filtrar sem match (Regra Anti-Erro)
        if termos_originais:
            resultados_com_itens = item_extractor.enriquecer_editais_com_itens(
                resultados_filtrados,
                termos_originais,
                filtrar_sem_match=True  # 🔴 Regra anti-erro: remove sem match
            )
        else:
            # Sem termos específicos, apenas enriquecer
            resultados_com_itens = item_extractor.enriquecer_editais_com_itens(
                resultados_filtrados,
                [],
                filtrar_sem_match=False
            )
        
        tempo_itens_ms = (time.time() - tempo_itens_inicio) * 1000
        logger.info(f"📦 [BUSCA-V2] Extração de itens: {len(resultados_com_itens)} com match em {tempo_itens_ms:.1f}ms")
        
        # =====================================================================
        # 📊 RANKING DE RELEVÂNCIA (P2)
        # =====================================================================
        tempo_ranking_inicio = time.time()
        
        relevance_scorer = get_relevance_scorer()
        
        # Calcular score e ordenar por relevância
        resultados_ordenados = relevance_scorer.ordenar_por_relevancia(
            resultados_com_itens,
            termos_originais
        )
        
        # Estatísticas de relevância
        estatisticas_relevancia = relevance_scorer.get_estatisticas(resultados_ordenados)
        
        tempo_ranking_ms = (time.time() - tempo_ranking_inicio) * 1000
        logger.info(f"📊 [BUSCA-V2] Ranking: {estatisticas_relevancia['alta']} alta, {estatisticas_relevancia['media']} média, {estatisticas_relevancia['baixa']} baixa em {tempo_ranking_ms:.1f}ms")
        
        # =====================================================================
        # 🔒 P3: CAMADA DE CONFIABILIDADE DE DADOS
        # =====================================================================
        tempo_p3_inicio = time.time()
        
        data_audit = get_data_audit_service()
        quality_scorer = get_quality_scorer()
        
        # Etapa 1: Auditoria temporal (classifica, NÃO elimina)
        resultados_auditados = data_audit.auditar_lote(resultados_ordenados)
        
        # Etapa 2: Calcular quality_score
        resultados_com_quality = quality_scorer.calcular_lote(resultados_auditados)
        
        # Estatísticas de auditoria (ANTES do filtro)
        estatisticas_auditoria = data_audit.get_estatisticas(resultados_com_quality)
        estatisticas_qualidade = quality_scorer.get_estatisticas(resultados_com_quality)
        
        # Etapa 3: Filtrar por quality_score (REGRA DE OURO)
        # ⚠️ CRÍTICO: quality_score é o gatekeeper final, não a auditoria de datas
        resultados_filtrados_p3 = []
        
        for r in resultados_com_quality:
            quality_score = r.get('quality_score', 0)
            audit_status = r.get('audit_status', 'DADOS_VALIDOS')
            is_credenciamento = r.get('is_credenciamento', False)
            
            # REGRA 1: Credenciamentos vigentes NUNCA são excluídos por auditoria
            if is_credenciamento and r.get('status_oportunidade') == 'ATIVA':
                # Credenciamento ativo = sempre incluir se quality_score >= limite
                if quality_score >= limite_quality_score:
                    resultados_filtrados_p3.append(r)
                continue
            
            # REGRA 2: quality_score é o gatekeeper final
            if quality_score < limite_quality_score:
                continue  # Excluir do default
            
            # REGRA 3: DATA_SUSPEITA só aparece com filtro explícito
            if audit_status == 'DATA_SUSPEITA' and not incluir_suspeitos:
                continue
            
            # REGRA 4: PLANEJAMENTO_LONGO só aparece com filtro explícito
            if audit_status == 'PLANEJAMENTO_LONGO' and not incluir_planejamento:
                continue
            
            # REGRA 5: DATA_INCONSISTENTE nunca aparece no default
            if audit_status == 'DATA_INCONSISTENTE':
                continue
            
            resultados_filtrados_p3.append(r)
        
        tempo_p3_ms = (time.time() - tempo_p3_inicio) * 1000
        logger.info(f"🔒 [P3] Qualidade: {len(resultados_com_quality)} → {len(resultados_filtrados_p3)} (score >= {limite_quality_score}) em {tempo_p3_ms:.1f}ms")
        
        # =====================================================================
        # 🔗 RESOLUÇÃO DE LINKS (PADRÃO EFFECTI)
        # =====================================================================
        # REGRA: Resolver PNCP até arquivos, priorizar links funcionais diretos
        tempo_links_inicio = time.time()
        resultados_com_links = await self._resolver_links_effecti(resultados_filtrados_p3)
        tempo_links_ms = (time.time() - tempo_links_inicio) * 1000
        
        logger.info(f"🔗 [LINKS] Resolução: {len(resultados_filtrados_p3)} → {len(resultados_com_links)} funcionais em {tempo_links_ms:.1f}ms")
        
        # =====================================================================
        # 🌐 FALLBACK: BUSCA DIRETA NA API PNCP (PADRÃO EFFECTI)
        # =====================================================================
        # Se poucos resultados locais, buscar diretamente no PNCP
        fontes = ["editais_normalizados", "licitacoes"]
        
        if len(resultados_com_links) < limit and termos_originais:
            logger.info(f"🌐 [PNCP-FALLBACK] Poucos resultados locais ({len(resultados_com_links)}), buscando no PNCP...")
            
            tempo_pncp_inicio = time.time()
            pncp_search = get_pncp_search()
            
            # 🆕 v4.1: Buscar por termos ORIGINAIS + EXPANDIDOS (para prolia → denosumabe)
            # 🎯 v4.0 ELITE: Usar termos JÁ EXPANDIDOS para buscar no PNCP
            # Isso permite que "denosu" busque "denosumabe" diretamente
            termos_busca_pncp = []
            
            # Adicionar termos originais
            termos_busca_pncp.extend(termos_originais)
            
            # Adicionar termos expandidos que são nomes de medicamentos (>5 chars, sem espaço)
            for exp in termos_expandidos:
                if len(exp) > 5 and ' ' not in exp and exp not in termos_busca_pncp:
                    termos_busca_pncp.append(exp)
            
            # Limitar a 5 termos mais relevantes
            termos_busca_pncp = termos_busca_pncp[:5]
            logger.info(f"🌐 [PNCP-BUSCA] Termos para busca: {termos_busca_pncp}")
            
            editais_pncp_brutos = []
            for termo in termos_busca_pncp:
                try:
                    editais_termo = await pncp_search.buscar_e_resolver(
                        termo=termo,
                        limite=limit,
                        apenas_ativas=incluir_ativas and not incluir_encerradas
                    )
                    editais_pncp_brutos.extend(editais_termo)
                    logger.info(f"🌐 [PNCP] Termo '{termo}': {len(editais_termo)} editais")
                except Exception as e:
                    logger.warning(f"⚠️ [PNCP] Erro ao buscar '{termo}': {e}")
            
            # 🔴 v4.0 MATA-LIXO: Aplicar filtro nos resultados PNCP também
            # Só adicionar se o termo existe no objeto ou nos itens
            # 🆕 v4.1: Usar termos EXPANDIDOS para match (prolia → denosumabe)
            ids_existentes = {r.get('id_externo') or r.get('numero_controle_pncp') for r in resultados_com_links}
            
            # Criar lista de termos para match (originais + expandidos)
            termos_para_match = set(t.lower() for t in termos_originais if t)
            termos_para_match.update(t.lower() for t in termos_expandidos if t)
            
            for edital in editais_pncp_brutos:
                edital_id = edital.get('id_externo') or edital.get('numero_controle_pncp')
                if edital_id and edital_id not in ids_existentes:
                    # 🔴 MATA-LIXO v4.1: Verificar se QUALQUER termo (original ou expandido) existe no objeto ou itens
                    objeto = (edital.get('objeto') or '').lower()
                    itens = edital.get('itens_edital') or edital.get('itens_correspondentes') or []
                    
                    tem_match_objeto = any(t in objeto for t in termos_para_match)
                    tem_match_itens = any(
                        any(t in (i.get('descricao') or '').lower() for t in termos_para_match)
                        for i in itens
                    )
                    
                    if not (tem_match_objeto or tem_match_itens):
                        logger.debug(f"🔴 [PNCP-MATA-LIXO] Edital {edital_id} REMOVIDO: sem match para termos expandidos")
                        continue
                    
                    # Classificar o edital
                    edital_classificado = classificador.classificar(edital)
                    
                    # Verificar se deve incluir baseado nos filtros
                    status = edital_classificado.get('status_oportunidade', '')
                    
                    if status == 'ATIVA' and incluir_ativas:
                        resultados_com_links.append(edital_classificado)
                        ids_existentes.add(edital_id)
                    elif status == 'FUTURA' and incluir_futuras:
                        resultados_com_links.append(edital_classificado)
                        ids_existentes.add(edital_id)
                    elif status == 'ENCERRADA' and incluir_encerradas:
                        resultados_com_links.append(edital_classificado)
                        ids_existentes.add(edital_id)
            
            tempo_pncp_ms = (time.time() - tempo_pncp_inicio) * 1000
            logger.info(f"🌐 [PNCP-FALLBACK] +{len(resultados_com_links) - len(resultados_filtrados_p3)} do PNCP (após Mata-Lixo) em {tempo_pncp_ms:.1f}ms")
            fontes.append("PNCP_API")
        
        # =====================================================================
        # 🆕 v4.1: FALLBACK COMPRASNET (Fonte de Prolia/Denosumabe)
        # =====================================================================
        if len(resultados_com_links) < limit and termos_originais:
            logger.info(f"🏛️ [COMPRASNET-FALLBACK] Buscando no ComprasNet...")
            
            tempo_comprasnet_inicio = time.time()
            comprasnet_search = get_comprasnet_search()
            
            try:
                for termo in termos_originais[:2]:  # Limitar requisições
                    editais_comprasnet = await comprasnet_search.buscar_por_termo(
                        termo=termo,
                        limite=limit,
                        apenas_ativas=incluir_ativas and not incluir_encerradas
                    )
                    
                    # Aplicar filtro Mata-Lixo e deduplicar
                    ids_existentes = {r.get('id_externo') or r.get('hash_dedup') for r in resultados_com_links}
                    
                    for edital in editais_comprasnet:
                        edital_id = edital.get('id_externo') or edital.get('hash_dedup')
                        if edital_id and edital_id not in ids_existentes:
                            # Verificar match no objeto
                            objeto = (edital.get('objeto') or '').lower()
                            tem_match = any(t.lower() in objeto for t in termos_originais if t)
                            
                            if tem_match:
                                edital_classificado = classificador.classificar(edital)
                                status = edital_classificado.get('status_oportunidade', '')
                                
                                if (status == 'ATIVA' and incluir_ativas) or \
                                   (status == 'FUTURA' and incluir_futuras) or \
                                   (status == 'ENCERRADA' and incluir_encerradas):
                                    resultados_com_links.append(edital_classificado)
                                    ids_existentes.add(edital_id)
                
                tempo_comprasnet_ms = (time.time() - tempo_comprasnet_inicio) * 1000
                logger.info(f"🏛️ [COMPRASNET] +{len(resultados_com_links) - len(resultados_filtrados_p3)} em {tempo_comprasnet_ms:.1f}ms")
                fontes.append("ComprasNet")
                
            except Exception as e:
                logger.warning(f"⚠️ [COMPRASNET] Erro: {e}")
        
        # =====================================================================
        # 🆕 v4.1: FALLBACK BNC (Bolsa Nacional de Compras)
        # =====================================================================
        if len(resultados_com_links) < limit and termos_originais:
            logger.info(f"📦 [BNC-FALLBACK] Buscando na BNC...")
            
            tempo_bnc_inicio = time.time()
            bnc_search = get_bnc_search()
            
            try:
                for termo in termos_originais[:2]:
                    editais_bnc = await bnc_search.buscar_por_termo(
                        termo=termo,
                        limite=limit,
                        apenas_ativas=incluir_ativas and not incluir_encerradas
                    )
                    
                    ids_existentes = {r.get('id_externo') or r.get('hash_dedup') for r in resultados_com_links}
                    
                    for edital in editais_bnc:
                        edital_id = edital.get('id_externo') or edital.get('hash_dedup')
                        if edital_id and edital_id not in ids_existentes:
                            objeto = (edital.get('objeto') or '').lower()
                            tem_match = any(t.lower() in objeto for t in termos_originais if t)
                            
                            if tem_match:
                                edital_classificado = classificador.classificar(edital)
                                status = edital_classificado.get('status_oportunidade', '')
                                
                                if (status == 'ATIVA' and incluir_ativas) or \
                                   (status == 'FUTURA' and incluir_futuras) or \
                                   (status == 'ENCERRADA' and incluir_encerradas):
                                    resultados_com_links.append(edital_classificado)
                                    ids_existentes.add(edital_id)
                
                tempo_bnc_ms = (time.time() - tempo_bnc_inicio) * 1000
                logger.info(f"📦 [BNC] +{len(resultados_com_links) - len(resultados_filtrados_p3)} em {tempo_bnc_ms:.1f}ms")
                fontes.append("BNC")
                
            except Exception as e:
                logger.warning(f"⚠️ [BNC] Erro: {e}")
        
        # =====================================================================
        # 🆕 v4.1: AUDITORIA DE BUSCAS SEM RESULTADO
        # =====================================================================
        try:
            search_audit = get_search_audit(self.db)
            await search_audit.registrar_busca(
                termo=termos_originais[0] if termos_originais else "",
                total_resultados=len(resultados_com_links),
                fontes_consultadas=fontes,
                filtros={
                    "estados": estados,
                    "municipio": municipio,
                    "modalidade": modalidade,
                    "esfera": esfera
                },
                tempo_ms=tempo_ms if 'tempo_ms' in dir() else None
            )
        except Exception as e:
            logger.debug(f"Erro ao registrar auditoria: {e}")
        
        # =====================================================================
        # 📊 CONTAGEM FINAL CONSISTENTE (APÓS TODOS OS FILTROS)
        # =====================================================================
        contagem_status_final = self._contar_por_status(resultados_com_links)
        
        # Aplicar paginação
        total = len(resultados_com_links)
        resultados_paginados = resultados_com_links[skip:skip + limit]
        
        tempo_ms = (datetime.now() - inicio).total_seconds() * 1000
        
        # Validação de consistência
        soma_status = (
            contagem_status_final.get('ATIVA', 0) + 
            contagem_status_final.get('FUTURA', 0) + 
            contagem_status_final.get('ENCERRADA', 0)
        )
        if soma_status != total:
            logger.warning(f"⚠️ [CONSISTÊNCIA] soma_status={soma_status} != total={total}")
        
        logger.info(f"✅ [BUSCA-V2] {total} resultados finais (ATIVA:{contagem_status_final.get('ATIVA',0)} | FUTURA:{contagem_status_final.get('FUTURA',0)} | ENCERRADA:{contagem_status_final.get('ENCERRADA',0)}) em {tempo_ms:.1f}ms")
        
        return {
            "resultados": resultados_paginados,
            "total": total,
            "tempo_ms": tempo_ms,
            "tempo_itens_ms": round(tempo_itens_ms, 2),
            "tempo_ranking_ms": round(tempo_ranking_ms, 2),
            "tempo_p3_ms": round(tempo_p3_ms, 2),
            "termos_originais": termos_originais,
            "termos_expandidos": list(termos_expandidos)[:20],
            "origem": "BuscaService V2 (P0 + P1 + P2 + P3 + PNCP)",
            "fontes_consultadas": fontes,
            # 🎯 ESTATÍSTICAS DE CLASSIFICAÇÃO (PÓS-FILTRO = CONSISTENTE COM TOTAL)
            "contagem_status": contagem_status_final,
            # 📊 ESTATÍSTICAS PRÉ-FILTRO (para referência)
            "contagem_pre_filtro": contagem_pre_filtro,
            # 📊 ESTATÍSTICAS DE RELEVÂNCIA P2
            "relevancia": estatisticas_relevancia,
            # 🔒 ESTATÍSTICAS P3 - CONFIABILIDADE
            "auditoria": estatisticas_auditoria,
            "qualidade": estatisticas_qualidade,
            "filtros_aplicados": {
                "incluir_ativas": incluir_ativas,
                "incluir_futuras": incluir_futuras,
                "incluir_encerradas": incluir_encerradas,
                "excluir_credenciamentos": excluir_credenciamentos,
                "incluir_suspeitos": incluir_suspeitos,
                "incluir_planejamento": incluir_planejamento,
                "limite_quality_score": limite_quality_score
            }
        }
    
    def _contar_por_status(self, resultados: List[Dict]) -> Dict[str, int]:
        """Conta resultados por status de oportunidade V3"""
        contagem = {
            StatusOportunidade.ATIVA.value: 0,
            StatusOportunidade.FUTURA.value: 0,
            StatusOportunidade.ENCERRADA.value: 0,
            "CREDENCIAMENTOS": 0  # V3: Contagem separada para credenciamentos (subset de ATIVA)
        }
        for r in resultados:
            status = r.get('status_oportunidade', StatusOportunidade.ENCERRADA.value)
            if status in contagem:
                contagem[status] += 1
            # Contar credenciamentos separadamente (são ATIVA mas com badge diferente)
            if r.get('is_credenciamento', False):
                contagem["CREDENCIAMENTOS"] += 1
        return contagem
    
    async def _buscar_normalizados(
        self,
        termos: List[str],
        estados: List[str] = None,
        modalidade: str = None,
        esfera: str = None,
        apenas_saude: bool = False,
        limit: int = 100
    ) -> List[Dict]:
        """Busca em editais_normalizados usando múltiplas estratégias"""
        resultados = []
        
        try:
            # Estratégia 1: Full Text Search (se houver termos)
            if termos:
                query_text = {"$text": {"$search": " ".join(termos)}}
                if estados:
                    query_text["uf"] = {"$in": [e.upper() for e in estados]}
                if esfera:
                    query_text["esfera"] = esfera
                if apenas_saude:
                    query_text["is_saude"] = True
                
                cursor = self.editais_normalizados.find(
                    query_text,
                    {"_id": 0}
                ).limit(limit)
                
                async for doc in cursor:
                    # 🛡️ GARANTIR CONTRATO: tags sempre array
                    doc = self._garantir_arrays(doc)
                    doc['_origem'] = 'editais_normalizados'
                    doc['_match_type'] = 'full_text'
                    resultados.append(doc)
            
            # Estratégia 2: Busca por filtros (esfera, estados) SEM termos de texto
            # 🔒 P4: Permitir buscar por esfera=Municipal mesmo sem termo de busca
            if not termos and (esfera or estados):
                query_filtros = {}
                if estados:
                    query_filtros["uf"] = {"$in": [e.upper() for e in estados]}
                if esfera:
                    query_filtros["esfera"] = esfera
                if apenas_saude:
                    query_filtros["is_saude"] = True
                
                cursor = self.editais_normalizados.find(
                    query_filtros,
                    {"_id": 0}
                ).sort([("created_at", -1), ("data_abertura", -1)]).limit(limit)
                
                async for doc in cursor:
                    doc = self._garantir_arrays(doc)
                    doc['_origem'] = 'editais_normalizados'
                    doc['_match_type'] = 'filtros_apenas'
                    resultados.append(doc)
                
                logger.info(f"📋 [BUSCA-V2] Busca por filtros (sem termo): {len(resultados)} resultados")
            
            # Estratégia 3: Regex em múltiplos campos (para termos não indexados)
            # 🆕 v4.0 ELITE: Busca por SIMILARIDADE (partial match LIKE %termo%)
            # Removido word boundary \b para permitir buscas como "Denosu" → "Denosumabe"
            for termo in termos[:5]:  # Limitar para performance
                # Escapar caracteres especiais de regex
                termo_escaped = re.escape(termo)
                # 🎯 v4.0 ELITE: Partial match - sem word boundary para aceitar "Denosu" em "Denosumabe"
                regex_pattern = termo_escaped
                regex = {"$regex": regex_pattern, "$options": "i"}
                
                # Busca em objeto
                query_regex = {"objeto": regex}
                if estados:
                    query_regex["uf"] = {"$in": [e.upper() for e in estados]}
                if esfera:
                    query_regex["esfera"] = esfera
                
                cursor = self.editais_normalizados.find(
                    query_regex,
                    {"_id": 0}
                ).limit(limit // 2)
                
                async for doc in cursor:
                    # 🛡️ GARANTIR CONTRATO: tags sempre array
                    doc = self._garantir_arrays(doc)
                    doc['_origem'] = 'editais_normalizados'
                    doc['_match_type'] = 'regex_objeto'
                    resultados.append(doc)
                
                # Busca em tags - partial match também
                query_tags = {"tags": {"$regex": termo_escaped, "$options": "i"}}
                cursor = self.editais_normalizados.find(
                    query_tags,
                    {"_id": 0}
                ).limit(limit // 2)
                
                async for doc in cursor:
                    # 🛡️ GARANTIR CONTRATO: tags sempre array
                    doc = self._garantir_arrays(doc)
                    doc['_origem'] = 'editais_normalizados'
                    doc['_match_type'] = 'regex_tags'
                    resultados.append(doc)
        
        except Exception as e:
            logger.error(f"❌ [BUSCA-V2] Erro em _buscar_normalizados: {e}")
        
        return resultados
    
    def _garantir_arrays(self, doc: Dict) -> Dict:
        """
        🛡️ CONTRATO DE DADOS: Garante que campos de array são SEMPRE arrays
        
        Campos garantidos:
        - tags: sempre array
        - tags_saude: sempre array
        """
        # Garantir tags
        raw_tags = doc.get('tags')
        if isinstance(raw_tags, list):
            doc['tags'] = raw_tags
        elif isinstance(raw_tags, str):
            doc['tags'] = [raw_tags] if raw_tags else []
        else:
            doc['tags'] = []
        
        # Garantir tags_saude
        raw_tags_saude = doc.get('tags_saude')
        if isinstance(raw_tags_saude, list):
            doc['tags_saude'] = raw_tags_saude
        elif isinstance(raw_tags_saude, str):
            doc['tags_saude'] = [raw_tags_saude] if raw_tags_saude else []
        else:
            doc['tags_saude'] = []
        
        return doc
    
    async def _buscar_licitacoes(
        self,
        termos: List[str],
        estados: List[str] = None,
        apenas_saude: bool = False,
        limit: int = 100
    ) -> List[Dict]:
        """
        Busca em collection licitacoes (dados históricos/mockados)
        
        ESTRATÉGIA: Buscar TODOS os termos nos campos medicamento E objeto
        🔴 v4.0 MATA-LIXO: Usar word boundary para palavra exata
        """
        resultados = []
        ids_vistos = set()  # Evitar duplicatas
        
        try:
            # Buscar com TODOS os termos em múltiplos campos
            for termo in termos[:20]:  # Limitar a 20 termos
                # 🔴 v4.0: Usar word boundary para busca de palavra exata
                termo_escaped = re.escape(termo)
                regex_pattern = f"\\b{termo_escaped}\\b"
                regex = {"$regex": regex_pattern, "$options": "i"}
                
                # Buscar em medicamento E objeto
                query = {
                    "$or": [
                        {"medicamento": regex},
                        {"objeto": regex},
                    ]
                }
                
                if estados:
                    # Buscar em ambos os campos (estado OU uf) para compatibilidade
                    query["$and"] = query.get("$and", [])
                    query["$and"].append({
                        "$or": [
                            {"estado": {"$in": [e.upper() for e in estados]}},
                            {"uf": {"$in": [e.upper() for e in estados]}}
                        ]
                    })
                
                cursor = self.licitacoes.find(
                    query,
                    {"_id": 0}
                ).limit(limit)
                
                async for doc in cursor:
                    # Evitar duplicatas usando ID
                    doc_id = doc.get('id', doc.get('fonte_id', str(doc)))
                    if doc_id in ids_vistos:
                        continue
                    ids_vistos.add(doc_id)
                    
                    normalizado = self._normalizar_licitacao(doc)
                    normalizado['_origem'] = 'licitacoes'
                    normalizado['_match_type'] = 'regex_licitacoes'
                    normalizado['_termo_match'] = termo
                    resultados.append(normalizado)
                
                if len(resultados) >= limit:
                    break
        
        except Exception as e:
            logger.error(f"❌ [BUSCA-V2] Erro em _buscar_licitacoes: {e}")
        
        return resultados
    
    async def _buscar_por_tags(
        self,
        termos: List[str],
        limite: int = 50
    ) -> List[Dict]:
        """
        Fallback: busca por tags de saúde quando não há match textual direto
        
        Se o usuário busca "canabidiol" e não encontra, retorna editais
        que têm tags de saúde/medicamentos relacionados.
        """
        resultados = []
        
        try:
            # Verificar se algum termo está relacionado a saúde
            termos_saude = False
            for termo in termos:
                termo_lower = termo.lower()
                if any(s in termo_lower for s in ['saude', 'saúde', 'medic', 'hospital', 'farm']):
                    termos_saude = True
                    break
                if termo_lower in EXPANSAO_TERMOS_SAUDE:
                    termos_saude = True
                    break
            
            if termos_saude:
                # Buscar editais com tags de saúde
                query = {
                    "$or": [
                        {"is_saude": True},
                        {"tags": {"$in": TAGS_SAUDE}},
                    ]
                }
                
                cursor = self.editais_normalizados.find(
                    query,
                    {"_id": 0}
                ).sort([("data_abertura", -1)]).limit(limite)
                
                async for doc in cursor:
                    doc['_origem'] = 'editais_normalizados'
                    doc['_match_type'] = 'fallback_tags_saude'
                    resultados.append(doc)
        
        except Exception as e:
            logger.error(f"❌ [BUSCA-V2] Erro em _buscar_por_tags: {e}")
        
        return resultados
    
    def _normalizar_licitacao(self, doc: Dict) -> Dict:
        """
        Normaliza documento da collection licitacoes para formato padrão
        
        🛡️ CONTRATO GARANTIDO:
        - tags: SEMPRE array (nunca None, string ou objeto)
        - tags_saude: SEMPRE array
        """
        # 🛡️ Garantir que tags é SEMPRE array
        raw_tags = doc.get('tags_display') or doc.get('tags')
        if isinstance(raw_tags, list):
            tags = raw_tags
        elif isinstance(raw_tags, str):
            tags = [raw_tags] if raw_tags else []
        else:
            tags = []
        
        return {
            "id_externo": doc.get('id', doc.get('fonte_id', '')),
            "objeto": doc.get('medicamento', '') or doc.get('objeto', ''),
            "orgao": doc.get('orgao_licitante', ''),
            "uf": doc.get('estado', ''),
            "municipio": doc.get('municipio', ''),
            "esfera": doc.get('esfera', ''),
            "modalidade": doc.get('modalidade', ''),
            "status": doc.get('status', ''),
            "data_publicacao": doc.get('data_publicacao'),
            "data_abertura": doc.get('data_final') or doc.get('data_abertura'),
            "link_edital": doc.get('link_origem', ''),
            "link_status": 'VALIDO' if doc.get('link_origem') else 'INVALIDO',
            "numero_processo": doc.get('numero_processo', doc.get('numero_pregao', '')),
            "fonte": doc.get('fonte', 'HISTORICO'),
            "is_saude": doc.get('is_saude', True),
            "tags": tags,  # 🛡️ GARANTIDO: sempre array
            "tags_saude": [],  # 🛡️ GARANTIDO: sempre array (será preenchido por matcher)
            "medicamento": doc.get('medicamento', ''),
        }
    
    async def _resolver_links_effecti(self, resultados: List[Dict]) -> List[Dict]:
        """
        🔗 RESOLUÇÃO DE LINKS (PADRÃO EFFECTI)
        
        LÓGICA DO EFFECTI:
        1. Links diretos (ComprasNet, BB, etc.) → usar diretamente
        2. Links PNCP → resolver até arquivos (PDFs)
        3. Sem link funcional → DESCARTAR
        
        ACEITOS:
        - Links diretos para portais (ComprasNet, Licitações-e, etc.)
        - Links PNCP RESOLVIDOS (com arquivos acessíveis)
        - PDFs diretos
        
        DESCARTADOS:
        - PNCP SPA genérico (sem resolver até arquivos)
        - Links sem arquivos disponíveis
        """
        # =====================================================================
        # ✅ LISTA DE LINKS FUNCIONAIS DIRETOS (não precisam resolver)
        # =====================================================================
        links_funcionais_diretos = [
            'cnetmobile.estaleiro.serpro.gov.br',
            'comprasnet-web/public/landing',
            'licitacoes-e.com.br',
            'licitacoes-e2.bb.com.br',
            'portaldecompraspublicas.com.br',
            'bll.org.br',
            'bllcompras.com',
            'bbmnetlicitacoes.com.br',
            'pregaobanrisul.com.br',
            'licitardigital.com.br',
            'licitanet.com.br',
            'compras.fortaleza.ce.gov.br',
        ]
        
        # =====================================================================
        # 🔗 ETAPA 1: Separar editais por tipo de link
        # =====================================================================
        editais_com_link_direto = []
        editais_para_resolver_pncp = []
        
        for r in resultados:
            link_sistema = r.get('link_sistema_origem', '') or ''
            link_edital = r.get('link_edital', '') or ''
            link_pdf = r.get('link_pdf', '') or ''
            
            # Verificar se tem link direto funcional
            link_candidato = link_sistema or link_edital or link_pdf
            
            if link_candidato:
                link_lower = link_candidato.lower()
                
                # É um link direto funcional?
                is_direto = False
                for pattern in links_funcionais_diretos:
                    if pattern.lower() in link_lower:
                        is_direto = True
                        break
                
                # É um PDF direto?
                if '.pdf' in link_lower:
                    is_direto = True
                
                if is_direto:
                    # Link direto funcional - usar diretamente
                    r['link_edital'] = link_candidato if link_candidato.startswith('http') else f'https://{link_candidato}'
                    r['link_status'] = 'VALIDO'
                    r['tipo_link'] = 'portal_direto'
                    editais_com_link_direto.append(r)
                    continue
            
            # Verificar se é PNCP (pode ser resolvido)
            item_url = r.get('item_url', '')
            numero_controle = r.get('numero_controle_pncp', '')
            orgao_cnpj = r.get('orgao_cnpj', '')
            
            # Se tem dados PNCP, tentar resolver
            if item_url or numero_controle or orgao_cnpj or (link_edital and 'pncp.gov.br' in link_edital.lower()):
                editais_para_resolver_pncp.append(r)
            else:
                # Sem link funcional e sem dados PNCP - descartar
                logger.debug(f"🚫 [LINKS] Descartado (sem link): {r.get('objeto', '?')[:40]}")
        
        # =====================================================================
        # 🔗 ETAPA 2: Resolver editais PNCP até arquivos
        # =====================================================================
        editais_pncp_resolvidos = []
        
        if editais_para_resolver_pncp:
            pncp_resolver = get_pncp_resolver()
            
            # Resolver em lote (com limite de concorrência)
            editais_resolvidos = await pncp_resolver.resolver_lote(
                editais_para_resolver_pncp,
                max_concurrent=10
            )
            
            # Filtrar apenas os que foram resolvidos com sucesso
            for r in editais_resolvidos:
                if r.get('link_status') == 'VALIDO' and r.get('link_edital'):
                    editais_pncp_resolvidos.append(r)
                else:
                    logger.debug(f"🚫 [PNCP] Descartado (sem arquivos): {r.get('objeto', '?')[:40]}")
        
        # =====================================================================
        # 📊 RESULTADO FINAL
        # =====================================================================
        resultados_funcionais = editais_com_link_direto + editais_pncp_resolvidos
        
        logger.info(f"🔗 [EFFECTI] {len(resultados)} editais: {len(editais_com_link_direto)} diretos + {len(editais_pncp_resolvidos)} PNCP resolvidos = {len(resultados_funcionais)} funcionais")
        
        return resultados_funcionais
    
    def _normalizar_links(self, resultados: List[Dict]) -> List[Dict]:
        """
        DEPRECATED: Use _resolver_links_effecti
        Mantido para compatibilidade.
        """
        logger.warning("⚠️ _normalizar_links está deprecated. Use _resolver_links_effecti")
        # Fallback síncrono simples
        return [r for r in resultados if r.get('link_sistema_origem') or r.get('link_edital')]
    
    def _filtrar_por_data(
        self,
        resultados: List[Dict],
        limite_publicacao: datetime,
        data_atual: datetime
    ) -> List[Dict]:
        """
        🔒 FILTRO TEMPORAL OBRIGATÓRIO
        
        Retorna APENAS processos que atendam a pelo menos UM critério:
        - Data de publicação >= limite_publicacao (últimos N dias)
        - Data de abertura >= data_atual (abertura futura)
        
        Processos sem datas válidas são EXCLUÍDOS por default.
        """
        filtrados = []
        
        for r in resultados:
            # Extrair datas
            pub_str = r.get('data_publicacao')
            ab_str = r.get('data_abertura')
            
            is_recente = False
            
            # Verificar data de publicação
            if pub_str:
                try:
                    if isinstance(pub_str, datetime):
                        pub_date = pub_str
                    elif isinstance(pub_str, str):
                        pub_date = datetime.fromisoformat(
                            pub_str.replace('Z', '+00:00').split('T')[0]
                        )
                    else:
                        pub_date = None
                    
                    if pub_date:
                        # Normalizar timezone
                        if pub_date.tzinfo is None:
                            from datetime import timezone
                            pub_date = pub_date.replace(tzinfo=timezone.utc)
                        
                        if pub_date >= limite_publicacao:
                            is_recente = True
                except Exception:
                    pass
            
            # Verificar data de abertura (oportunidade acionável)
            if ab_str and not is_recente:
                try:
                    if isinstance(ab_str, datetime):
                        ab_date = ab_str
                    elif isinstance(ab_str, str):
                        ab_date = datetime.fromisoformat(
                            ab_str.replace('Z', '+00:00').split('T')[0]
                        )
                    else:
                        ab_date = None
                    
                    if ab_date:
                        # Normalizar timezone
                        if ab_date.tzinfo is None:
                            from datetime import timezone
                            ab_date = ab_date.replace(tzinfo=timezone.utc)
                        
                        if ab_date >= data_atual:
                            is_recente = True
                except Exception:
                    pass
            
            # Incluir se atende aos critérios OU se não tem datas (dados importantes)
            # 🔄 FALLBACK: Dados sem data de origem 'licitacoes' são mantidos
            # porque contêm medicamentos específicos que são valiosos
            sem_datas = not pub_str and not ab_str
            e_licitacoes = r.get('_origem') == 'licitacoes'
            
            if is_recente or (sem_datas and e_licitacoes):
                filtrados.append(r)
        
        logger.info(f"🔒 [FILTRO-TEMPORAL] {len(resultados)} → {len(filtrados)} (removidos {len(resultados) - len(filtrados)} antigos)")
        
        return filtrados
    
    def _deduplicar_resultados(self, resultados: List[Dict]) -> List[Dict]:
        """Remove duplicatas mantendo o resultado mais relevante"""
        vistos = {}
        
        for r in resultados:
            # Chave de deduplicação
            chave = (
                r.get('numero_processo', ''),
                r.get('orgao', r.get('orgao_licitante', '')),
                str(r.get('data_abertura', '')),
            )
            
            # Se já vimos, comparar qual é melhor
            if chave in vistos:
                existente = vistos[chave]
                # Preferir o que tem link válido
                if r.get('link_status') == 'VALIDO' and existente.get('link_status') != 'VALIDO':
                    vistos[chave] = r
            else:
                vistos[chave] = r
        
        return list(vistos.values())
    
    def _ordenar_por_relevancia(
        self,
        resultados: List[Dict],
        termos_busca: List[str]
    ) -> List[Dict]:
        """Ordena resultados por relevância (considera itens correspondentes)"""
        def calcular_score(doc):
            score = 0
            
            # 🎯 SCORE PRINCIPAL: Itens correspondentes (Padrão Effecti)
            total_itens_match = doc.get('total_itens_match', 0)
            score += total_itens_match * 100  # Cada item com match vale muito
            
            # Score baseado no tipo de match
            match_type = doc.get('_match_type', '')
            if match_type == 'full_text':
                score += 50
            elif match_type == 'regex_objeto':
                score += 40
            elif match_type == 'regex_tags':
                score += 30
            elif match_type == 'fallback_tags_saude':
                score += 20
            
            # Bonus para link válido
            if doc.get('link_status') == 'VALIDO':
                score += 15
            
            # Bonus para oportunidade ativa
            if doc.get('status_oportunidade') == 'ATIVA':
                score += 25
            
            # Bonus para match direto no termo
            objeto = str(doc.get('objeto', '') or doc.get('medicamento', '')).lower()
            for termo in termos_busca:
                if termo.lower() in objeto:
                    score += 30
            
            # Score do MongoDB (se disponível)
            score += doc.get('score', 0) * 5
            
            return score
        
        return sorted(resultados, key=calcular_score, reverse=True)


# Singleton
_instance = None

def get_busca_service_v2(db: AsyncIOMotorDatabase) -> BuscaServiceV2:
    """Retorna instância do BuscaServiceV2"""
    global _instance
    if _instance is None:
        _instance = BuscaServiceV2(db)
    return _instance
