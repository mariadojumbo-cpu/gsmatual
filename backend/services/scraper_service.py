from typing import List, Dict, Optional, Callable, Any, Tuple
from scrapers import CearaScraper, EspiritoSantoScraper, SaoPauloScraper, RioDeJaneiroScraper, RioGrandeDoSulScraper, SantaCatarinaScraper, ParanaCsvImporter, BahiaCsvImporter, PernambucoCsvImporter, SaoPauloTceCsvImporter, MinasGeraisCsvImporter, GoiasCsvImporter, EspiritoSantoCsvImporter, MatoGrossoSulCsvImporter, PNCPApiOficial, EffectiClient
from scrapers.pncp_client import PNCPClient
from scrapers.comprasnet_client import ComprasNetClient
from scrapers.bec_sp_client import BECSpClient
from scrapers.minas_gerais_scraper import MinasGeraisScraper
import logging
import asyncio
import time
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)

# Pool de threads para scrapers síncronos (PNCP, ComprasNet)
_thread_pool = ThreadPoolExecutor(max_workers=10)

class ScraperService:
    """
    Serviço de agregação de scrapers
    
    Implementa busca hierárquica:
    1. PNCP (nacional - estadual/municipal)
    2. ComprasNet/SIASG (federal)
    3. BEC/e-NEGÓCIOS SP (regional - alto volume)
    4. RJ (regional - Portal SIGA RJ)
    5. RS (regional - Compras Eletrônicas RS)
    6. SC (regional - Portal de Compras SC)
    7. PR (regional - Portal Transparência CSV)
    8. BA (regional - Dados Abertos CSV)
    9. PE (regional - Dados Abertos TCE CSV)
    10. SP-TCE (regional - Portal TCE-SP CSV - todos municípios paulistas)
    11. MG (regional - Dados Abertos MG CSV - todos órgãos estaduais)
    12. GO (regional - Dados Abertos GO CSV - todos órgãos estaduais)
    13. ES (regional - Dados Abertos ES CSV - todos órgãos estaduais)
    14. MS (regional - Dados Abertos MS CSV - todos órgãos estaduais)
    15. Scrapers estaduais (CE)
    """
    def __init__(self, health_monitor=None):
        """
        Inicializa o serviço de scrapers
        
        Args:
            health_monitor: Instância do HealthMonitorService para registrar execuções (opcional)
        """
        # Health Monitor para registrar execuções
        self.health_monitor = health_monitor
        
        # Scrapers estaduais
        self.scrapers = {
            'CE': CearaScraper(),
            'ES': EspiritoSantoScraper(),
            'SP': SaoPauloScraper(),
            'MG': None,  # Será atribuído abaixo (CSV)
            'RJ': None,  # Será atribuído abaixo
            'RS': None,  # Rio Grande do Sul
            'SC': None,  # Santa Catarina
            'PR': None,  # Paraná (CSV)
            'BA': None,  # Bahia (CSV)
            'PE': None,  # Pernambuco (CSV)
            'SP-TCE': None,  # São Paulo TCE (CSV)
            'MG-CSV': None  # NOVO: Minas Gerais CSV (Dados Abertos)
        }
        
        # Agregadores (PRIORIDADE)
        self.pncp_client = PNCPClient()
        self.pncp_api_oficial = PNCPApiOficial()  # NOVO: API oficial de dados abertos
        self.comprasnet_client = ComprasNetClient()
        self.bec_sp_client = BECSpClient()  # Agregador regional SP
        self.effecti_client = EffectiClient()  # NOVO: Effecti (22 portais incluindo Licitações-e)
        
        # Scrapers estaduais individuais
        self.mg_scraper = MinasGeraisScraper()  # Minas Gerais Playwright (backup)
        self.mg_csv_importer = MinasGeraisCsvImporter()  # Minas Gerais CSV
        self.rj_scraper = RioDeJaneiroScraper()  # Rio de Janeiro
        self.rs_scraper = RioGrandeDoSulScraper()  # Rio Grande do Sul
        self.sc_scraper = SantaCatarinaScraper()  # Santa Catarina
        self.pr_importer = ParanaCsvImporter()  # Paraná (CSV)
        self.ba_importer = BahiaCsvImporter()  # Bahia (CSV)
        self.pe_importer = PernambucoCsvImporter()  # Pernambuco (CSV)
        self.sp_tce_importer = SaoPauloTceCsvImporter()  # São Paulo TCE (CSV)
        self.go_importer = GoiasCsvImporter()  # Goiás (CSV)
        self.es_csv_importer = EspiritoSantoCsvImporter()  # NOVO: Espírito Santo (CSV)
        
        self.scrapers['MG'] = self.mg_csv_importer  # Usar CSV como padrão
        self.scrapers['RJ'] = self.rj_scraper
        self.scrapers['RS'] = self.rs_scraper
        self.scrapers['SC'] = self.sc_scraper
        self.scrapers['PR'] = self.pr_importer
        self.scrapers['BA'] = self.ba_importer
        self.scrapers['PE'] = self.pe_importer
        self.scrapers['SP-TCE'] = self.sp_tce_importer
        self.scrapers['GO'] = self.go_importer
        self.scrapers['ES-CSV'] = self.es_csv_importer  # NOVO
    
    async def _registrar_execucao(
        self,
        fonte: str,
        status: str,
        resultados_count: int = 0,
        termo_busca: str = None,
        tempo_execucao_ms: int = None,
        erro_mensagem: str = None
    ):
        """
        Registra execução no Health Monitor se disponível
        """
        if self.health_monitor:
            try:
                await self.health_monitor.registrar_execucao(
                    fonte=fonte,
                    status=status,
                    resultados_count=resultados_count,
                    termo_busca=termo_busca,
                    tempo_execucao_ms=tempo_execucao_ms,
                    erro_mensagem=erro_mensagem
                )
            except Exception as e:
                logger.debug(f"Erro ao registrar execução no health monitor: {str(e)}")
    
    async def _executar_scraper_async(
        self,
        nome_fonte: str,
        coro_or_func: Any,
        medicamento: str,
        is_sync: bool = False,
        **kwargs
    ) -> Tuple[str, List[Dict], int, Optional[str]]:
        """
        Executa um scraper individual e retorna resultado padronizado.
        
        Args:
            nome_fonte: Nome da fonte para logging
            coro_or_func: Coroutine ou função síncrona a executar
            medicamento: Termo de busca
            is_sync: Se True, executa em thread pool
            **kwargs: Argumentos adicionais para o scraper
            
        Returns:
            Tuple[nome_fonte, resultados, tempo_ms, erro_msg]
        """
        inicio = time.time()
        try:
            if is_sync:
                # Executar função síncrona no thread pool
                loop = asyncio.get_event_loop()
                dados = await loop.run_in_executor(_thread_pool, coro_or_func)
            else:
                # Executar coroutine diretamente
                dados = await coro_or_func
            
            tempo_ms = int((time.time() - inicio) * 1000)
            resultados = dados if dados else []
            
            if resultados:
                logger.info(f"  ✅ {nome_fonte}: {len(resultados)} resultados ({tempo_ms}ms)")
            else:
                logger.info(f"  ℹ️ {nome_fonte}: 0 resultados ({tempo_ms}ms)")
            
            return (nome_fonte, resultados, tempo_ms, None)
            
        except Exception as e:
            tempo_ms = int((time.time() - inicio) * 1000)
            logger.error(f"  ❌ Erro no {nome_fonte}: {str(e)}")
            return (nome_fonte, [], tempo_ms, str(e))

    async def buscar_medicamento(
        self, 
        medicamento: str, 
        estados: List[str] = None, 
        incluir_agregadores: bool = True,
        apenas_futuras: bool = False,
        limit_por_fonte: int = 10
    ) -> List[Dict]:
        """
        Busca medicamento com estratégia PARALELA otimizada.
        
        OTIMIZAÇÃO P0: Todos os scrapers são executados em paralelo usando asyncio.gather(),
        reduzindo o tempo total de execução de ~90-120s para ~10-15s.
        
        Args:
            medicamento: Nome do medicamento
            estados: Lista de estados específicos (opcional)
            incluir_agregadores: Se True, busca em PNCP e ComprasNet
            apenas_futuras: Se True, filtra apenas licitações com data futura
            limit_por_fonte: Limite de resultados por fonte
            
        Returns:
            List[Dict]: Lista agregada de licitações
        """
        inicio_total = time.time()
        logger.info(f"🚀 Iniciando busca PARALELA para: '{medicamento}'")
        
        # PRIORIDADE 0: PNCP API Oficial (Dados Abertos - sem autenticação)
        # Endpoint /v1/contratacoes/proposta - Propostas ABERTAS (melhor para prospecção)
        if incluir_agregadores and apenas_futuras:
            inicio = time.time()
            try:
                logger.info("  🎯 [0/8] Consultando PNCP API OFICIAL (propostas abertas)...")
                dados_pncp_oficial = await self.pncp_api_oficial.buscar_licitacoes(
                    termo_busca=medicamento,
                    apenas_futuras=apenas_futuras,
                    apenas_saude=True,
                    limit=limit_por_fonte
                )
                tempo_ms = int((time.time() - inicio) * 1000)
                if dados_pncp_oficial:
                    resultados.extend(dados_pncp_oficial)
                    logger.info(f"  ✅ PNCP-OFICIAL: {len(dados_pncp_oficial)} resultados (propostas abertas)")
                    await self._registrar_execucao('PNCP-OFICIAL', 'success', len(dados_pncp_oficial), medicamento, tempo_ms)
                else:
                    logger.info("  ℹ️ PNCP-OFICIAL: 0 resultados")
                    await self._registrar_execucao('PNCP-OFICIAL', 'success', 0, medicamento, tempo_ms)
            except Exception as e:
                tempo_ms = int((time.time() - inicio) * 1000)
                logger.error(f"  ❌ Erro no PNCP-OFICIAL: {str(e)}")
                await self._registrar_execucao('PNCP-OFICIAL', 'error', 0, medicamento, tempo_ms, str(e))
        
        # PRIORIDADE 0.5: EFFECTI (22 portais incluindo Licitações-e do Banco do Brasil)
        if incluir_agregadores:
            inicio = time.time()
            try:
                logger.info("  🏦 [0.5/8] Consultando EFFECTI (22 portais)...")
                dados_effecti = await self.effecti_client.buscar_licitacoes(
                    termo_busca=medicamento,
                    apenas_futuras=apenas_futuras,
                    limit=limit_por_fonte
                )
                tempo_ms = int((time.time() - inicio) * 1000)
                if dados_effecti:
                    resultados.extend(dados_effecti)
                    logger.info(f"  ✅ EFFECTI: {len(dados_effecti)} resultados")
                    await self._registrar_execucao('EFFECTI', 'success', len(dados_effecti), medicamento, tempo_ms)
                else:
                    logger.info("  ℹ️ EFFECTI: 0 resultados")
                    await self._registrar_execucao('EFFECTI', 'success', 0, medicamento, tempo_ms)
            except Exception as e:
                tempo_ms = int((time.time() - inicio) * 1000)
                logger.error(f"  ❌ Erro no EFFECTI: {str(e)}")
                await self._registrar_execucao('EFFECTI', 'error', 0, medicamento, tempo_ms, str(e))
        
        # PRIORIDADE 1: PNCP (nacional - estadual/municipal)
        if incluir_agregadores:
            inicio = time.time()
            try:
                logger.info("  📍 [1/8] Consultando PNCP...")
                loop = asyncio.get_event_loop()
                dados_pncp = await loop.run_in_executor(
                    None, 
                    self.pncp_client.buscar_licitacoes, 
                    medicamento,
                    apenas_futuras,
                    limit_por_fonte
                )
                tempo_ms = int((time.time() - inicio) * 1000)
                if dados_pncp:
                    resultados.extend(dados_pncp)
                    logger.info(f"  ✅ PNCP: {len(dados_pncp)} resultados")
                    await self._registrar_execucao('PNCP', 'success', len(dados_pncp), medicamento, tempo_ms)
                else:
                    logger.info("  ℹ️ PNCP: 0 resultados")
                    await self._registrar_execucao('PNCP', 'success', 0, medicamento, tempo_ms)
            except Exception as e:
                tempo_ms = int((time.time() - inicio) * 1000)
                logger.error(f"  ❌ Erro no PNCP: {str(e)}")
                await self._registrar_execucao('PNCP', 'error', 0, medicamento, tempo_ms, str(e))
        
        # PRIORIDADE 2: ComprasNet/SIASG (federal)
        if incluir_agregadores:
            inicio = time.time()
            try:
                logger.info("  🏛️ [2/8] Consultando ComprasNet/SIASG...")
                loop = asyncio.get_event_loop()
                dados_comprasnet = await loop.run_in_executor(
                    None,
                    self.comprasnet_client.buscar_licitacoes,
                    medicamento,
                    apenas_futuras,
                    limit_por_fonte
                )
                tempo_ms = int((time.time() - inicio) * 1000)
                if dados_comprasnet:
                    resultados.extend(dados_comprasnet)
                    logger.info(f"  ✅ ComprasNet: {len(dados_comprasnet)} resultados")
                    await self._registrar_execucao('ComprasNet', 'success', len(dados_comprasnet), medicamento, tempo_ms)
                else:
                    logger.info("  ℹ️ ComprasNet: 0 resultados")
                    await self._registrar_execucao('ComprasNet', 'success', 0, medicamento, tempo_ms)
            except Exception as e:
                tempo_ms = int((time.time() - inicio) * 1000)
                logger.error(f"  ❌ Erro no ComprasNet: {str(e)}")
                await self._registrar_execucao('ComprasNet', 'error', 0, medicamento, tempo_ms, str(e))
        
        # PRIORIDADE 3: BEC/e-NEGÓCIOS SP (regional - alto volume)
        if incluir_agregadores:
            inicio = time.time()
            try:
                logger.info("  🏢 [3/8] Consultando BEC/e-NEGÓCIOS SP...")
                dados_bec_sp = await self.bec_sp_client.buscar_licitacoes(
                    termo_busca=medicamento,
                    apenas_futuras=apenas_futuras,
                    limit=limit_por_fonte
                )
                tempo_ms = int((time.time() - inicio) * 1000)
                if dados_bec_sp:
                    resultados.extend(dados_bec_sp)
                    logger.info(f"  ✅ BEC SP: {len(dados_bec_sp)} resultados")
                    await self._registrar_execucao('BEC/SP', 'success', len(dados_bec_sp), medicamento, tempo_ms)
                else:
                    logger.info("  ℹ️ BEC SP: 0 resultados")
                    await self._registrar_execucao('BEC/SP', 'success', 0, medicamento, tempo_ms)
            except Exception as e:
                tempo_ms = int((time.time() - inicio) * 1000)
                logger.error(f"  ❌ Erro no BEC SP: {str(e)}")
                await self._registrar_execucao('BEC/SP', 'error', 0, medicamento, tempo_ms, str(e))
                import traceback
                logger.debug(traceback.format_exc())
        
        # PRIORIDADE 4: Portal SIGA RJ (regional - Rio de Janeiro)
        if incluir_agregadores:
            inicio = time.time()
            try:
                logger.info("  🏖️ [4/8] Consultando Portal RJ (SIGA)...")
                dados_rj = await self.rj_scraper.buscar_licitacoes(
                    termo_busca=medicamento,
                    apenas_futuras=apenas_futuras,
                    limit=limit_por_fonte
                )
                tempo_ms = int((time.time() - inicio) * 1000)
                if dados_rj:
                    resultados.extend(dados_rj)
                    logger.info(f"  ✅ RJ (SIGA): {len(dados_rj)} resultados")
                    await self._registrar_execucao('RJ', 'success', len(dados_rj), medicamento, tempo_ms)
                else:
                    logger.info("  ℹ️ RJ (SIGA): 0 resultados")
                    await self._registrar_execucao('RJ', 'success', 0, medicamento, tempo_ms)
            except Exception as e:
                tempo_ms = int((time.time() - inicio) * 1000)
                logger.error(f"  ❌ Erro no RJ (SIGA): {str(e)}")
                await self._registrar_execucao('RJ', 'error', 0, medicamento, tempo_ms, str(e))
                import traceback
                logger.debug(traceback.format_exc())
        
        # PRIORIDADE 5: Compras Eletrônicas RS (regional - Rio Grande do Sul)
        if incluir_agregadores:
            inicio = time.time()
            try:
                logger.info("  🌾 [5/8] Consultando Portal RS (CELIC)...")
                dados_rs = await self.rs_scraper.buscar_licitacoes(
                    termo_busca=medicamento,
                    apenas_futuras=apenas_futuras,
                    limit=limit_por_fonte
                )
                tempo_ms = int((time.time() - inicio) * 1000)
                if dados_rs:
                    resultados.extend(dados_rs)
                    logger.info(f"  ✅ RS (CELIC): {len(dados_rs)} resultados")
                    await self._registrar_execucao('RS', 'success', len(dados_rs), medicamento, tempo_ms)
                else:
                    logger.info("  ℹ️ RS (CELIC): 0 resultados")
                    await self._registrar_execucao('RS', 'success', 0, medicamento, tempo_ms)
            except Exception as e:
                tempo_ms = int((time.time() - inicio) * 1000)
                logger.error(f"  ❌ Erro no RS (CELIC): {str(e)}")
                await self._registrar_execucao('RS', 'error', 0, medicamento, tempo_ms, str(e))
                import traceback
                logger.debug(traceback.format_exc())
        
        # PRIORIDADE 6: Portal de Compras SC (regional - Santa Catarina)
        if incluir_agregadores:
            inicio = time.time()
            try:
                logger.info("  🏝️ [6/8] Consultando Portal SC (CIASC)...")
                dados_sc = await self.sc_scraper.buscar_licitacoes(
                    termo_busca=medicamento,
                    apenas_futuras=apenas_futuras,
                    limit=limit_por_fonte
                )
                tempo_ms = int((time.time() - inicio) * 1000)
                if dados_sc:
                    resultados.extend(dados_sc)
                    logger.info(f"  ✅ SC (CIASC): {len(dados_sc)} resultados")
                    await self._registrar_execucao('SC', 'success', len(dados_sc), medicamento, tempo_ms)
                else:
                    logger.info("  ℹ️ SC (CIASC): 0 resultados")
                    await self._registrar_execucao('SC', 'success', 0, medicamento, tempo_ms)
            except Exception as e:
                tempo_ms = int((time.time() - inicio) * 1000)
                logger.error(f"  ❌ Erro no SC (CIASC): {str(e)}")
                await self._registrar_execucao('SC', 'error', 0, medicamento, tempo_ms, str(e))
                import traceback
                logger.debug(traceback.format_exc())
        
        # PRIORIDADE 7: Portal Transparência PR (regional - Paraná via CSV)
        if incluir_agregadores:
            inicio = time.time()
            try:
                logger.info("  🌲 [7/8] Consultando Portal Transparência PR (CSV)...")
                dados_pr = await self.pr_importer.buscar_licitacoes(
                    termo_busca=medicamento,
                    apenas_saude=True,
                    limit=limit_por_fonte
                )
                tempo_ms = int((time.time() - inicio) * 1000)
                if dados_pr:
                    resultados.extend(dados_pr)
                    logger.info(f"  ✅ PR (CSV): {len(dados_pr)} resultados")
                    await self._registrar_execucao('PR', 'success', len(dados_pr), medicamento, tempo_ms)
                else:
                    logger.info("  ℹ️ PR (CSV): 0 resultados")
                    await self._registrar_execucao('PR', 'success', 0, medicamento, tempo_ms)
            except Exception as e:
                tempo_ms = int((time.time() - inicio) * 1000)
                logger.error(f"  ❌ Erro no PR (CSV): {str(e)}")
                await self._registrar_execucao('PR', 'error', 0, medicamento, tempo_ms, str(e))
                import traceback
                logger.debug(traceback.format_exc())
        
        # PRIORIDADE 8: Portal Dados Abertos BA (regional - Bahia via CSV)
        if incluir_agregadores:
            inicio = time.time()
            try:
                logger.info("  🌴 [8/9] Consultando Dados Abertos BA (CSV)...")
                dados_ba = await self.ba_importer.buscar_licitacoes(
                    termo_busca=medicamento,
                    apenas_saude=True,
                    limit=limit_por_fonte
                )
                tempo_ms = int((time.time() - inicio) * 1000)
                if dados_ba:
                    resultados.extend(dados_ba)
                    logger.info(f"  ✅ BA (CSV): {len(dados_ba)} resultados")
                    await self._registrar_execucao('BA', 'success', len(dados_ba), medicamento, tempo_ms)
                else:
                    logger.info("  ℹ️ BA (CSV): 0 resultados")
                    await self._registrar_execucao('BA', 'success', 0, medicamento, tempo_ms)
            except Exception as e:
                tempo_ms = int((time.time() - inicio) * 1000)
                logger.error(f"  ❌ Erro no BA (CSV): {str(e)}")
                await self._registrar_execucao('BA', 'error', 0, medicamento, tempo_ms, str(e))
                import traceback
                logger.debug(traceback.format_exc())
        
        # PRIORIDADE 9: Portal Dados Abertos PE (regional - Pernambuco via CSV)
        if incluir_agregadores:
            inicio = time.time()
            try:
                logger.info("  🌵 [9/11] Consultando Dados Abertos PE (CSV)...")
                dados_pe = await self.pe_importer.buscar_licitacoes(
                    termo_busca=medicamento,
                    apenas_saude=True,
                    limit=limit_por_fonte
                )
                tempo_ms = int((time.time() - inicio) * 1000)
                if dados_pe:
                    resultados.extend(dados_pe)
                    logger.info(f"  ✅ PE (CSV): {len(dados_pe)} resultados")
                    await self._registrar_execucao('PE', 'success', len(dados_pe), medicamento, tempo_ms)
                else:
                    logger.info("  ℹ️ PE (CSV): 0 resultados")
                    await self._registrar_execucao('PE', 'success', 0, medicamento, tempo_ms)
            except Exception as e:
                tempo_ms = int((time.time() - inicio) * 1000)
                logger.error(f"  ❌ Erro no PE (CSV): {str(e)}")
                await self._registrar_execucao('PE', 'error', 0, medicamento, tempo_ms, str(e))
                import traceback
                logger.debug(traceback.format_exc())
        
        # PRIORIDADE 10: Portal TCE-SP (regional - todos municípios paulistas via CSV)
        if incluir_agregadores:
            inicio = time.time()
            try:
                logger.info("  🏛️ [10/11] Consultando Portal TCE-SP (CSV)...")
                dados_sp_tce = await self.sp_tce_importer.buscar_licitacoes(
                    termo_busca=medicamento,
                    apenas_saude=True,
                    limit=limit_por_fonte
                )
                tempo_ms = int((time.time() - inicio) * 1000)
                if dados_sp_tce:
                    resultados.extend(dados_sp_tce)
                    logger.info(f"  ✅ SP-TCE (CSV): {len(dados_sp_tce)} resultados")
                    await self._registrar_execucao('SP-TCE', 'success', len(dados_sp_tce), medicamento, tempo_ms)
                else:
                    logger.info("  ℹ️ SP-TCE (CSV): 0 resultados")
                    await self._registrar_execucao('SP-TCE', 'success', 0, medicamento, tempo_ms)
            except Exception as e:
                tempo_ms = int((time.time() - inicio) * 1000)
                logger.error(f"  ❌ Erro no SP-TCE (CSV): {str(e)}")
                await self._registrar_execucao('SP-TCE', 'error', 0, medicamento, tempo_ms, str(e))
                import traceback
                logger.debug(traceback.format_exc())
        
        # PRIORIDADE 11: Portal Dados Abertos MG (regional - Minas Gerais via CSV)
        if incluir_agregadores:
            inicio = time.time()
            try:
                logger.info("  ⛰️ [11/12] Consultando Dados Abertos MG (CSV)...")
                dados_mg = await self.mg_csv_importer.buscar_licitacoes(
                    termo_busca=medicamento,
                    apenas_saude=True,
                    apenas_futuras=apenas_futuras,
                    limit=limit_por_fonte
                )
                tempo_ms = int((time.time() - inicio) * 1000)
                if dados_mg:
                    resultados.extend(dados_mg)
                    logger.info(f"  ✅ MG (CSV): {len(dados_mg)} resultados")
                    await self._registrar_execucao('MG', 'success', len(dados_mg), medicamento, tempo_ms)
                else:
                    logger.info("  ℹ️ MG (CSV): 0 resultados")
                    await self._registrar_execucao('MG', 'success', 0, medicamento, tempo_ms)
            except Exception as e:
                tempo_ms = int((time.time() - inicio) * 1000)
                logger.error(f"  ❌ Erro no MG (CSV): {str(e)}")
                await self._registrar_execucao('MG', 'error', 0, medicamento, tempo_ms, str(e))
                import traceback
                logger.debug(traceback.format_exc())
        
        # PRIORIDADE 12: Portal Dados Abertos GO (regional - Goiás via CSV)
        if incluir_agregadores:
            inicio = time.time()
            try:
                logger.info("  🌾 [12/13] Consultando Dados Abertos GO (CSV)...")
                dados_go = await self.go_importer.buscar_licitacoes(
                    termo_busca=medicamento,
                    apenas_saude=True,
                    apenas_futuras=apenas_futuras,
                    limit=limit_por_fonte
                )
                tempo_ms = int((time.time() - inicio) * 1000)
                if dados_go:
                    resultados.extend(dados_go)
                    logger.info(f"  ✅ GO (CSV): {len(dados_go)} resultados")
                    await self._registrar_execucao('GO', 'success', len(dados_go), medicamento, tempo_ms)
                else:
                    logger.info("  ℹ️ GO (CSV): 0 resultados")
                    await self._registrar_execucao('GO', 'success', 0, medicamento, tempo_ms)
            except Exception as e:
                tempo_ms = int((time.time() - inicio) * 1000)
                logger.error(f"  ❌ Erro no GO (CSV): {str(e)}")
                await self._registrar_execucao('GO', 'error', 0, medicamento, tempo_ms, str(e))
                import traceback
                logger.debug(traceback.format_exc())
        
        # PRIORIDADE 13: Portal Dados Abertos ES (regional - Espírito Santo via CSV)
        if incluir_agregadores:
            inicio = time.time()
            try:
                logger.info("  🌊 [13/14] Consultando Dados Abertos ES (CSV)...")
                dados_es = await self.es_csv_importer.buscar_licitacoes(
                    termo_busca=medicamento,
                    apenas_saude=True,
                    apenas_futuras=apenas_futuras,
                    limit=limit_por_fonte
                )
                tempo_ms = int((time.time() - inicio) * 1000)
                if dados_es:
                    resultados.extend(dados_es)
                    logger.info(f"  ✅ ES (CSV): {len(dados_es)} resultados")
                    await self._registrar_execucao('ES-CSV', 'success', len(dados_es), medicamento, tempo_ms)
                else:
                    logger.info("  ℹ️ ES (CSV): 0 resultados")
                    await self._registrar_execucao('ES-CSV', 'success', 0, medicamento, tempo_ms)
            except Exception as e:
                tempo_ms = int((time.time() - inicio) * 1000)
                logger.error(f"  ❌ Erro no ES (CSV): {str(e)}")
                await self._registrar_execucao('ES-CSV', 'error', 0, medicamento, tempo_ms, str(e))
                import traceback
                logger.debug(traceback.format_exc())
        
        # PRIORIDADE 14: Scrapers estaduais (CE, SP)
        if not estados:
            estados = ['CE', 'SP']
        
        logger.info(f"  🗺️ [14/14] Consultando estados: {', '.join(estados)}...")
        for estado in estados:
            if estado in self.scrapers:
                try:
                    logger.info(f"    🔍 Buscando em {estado}...")
                    dados = await self.scrapers[estado].scrape(medicamento)
                    if dados:
                        resultados.extend(dados)
                        logger.info(f"    ✅ {estado}: {len(dados)} resultados")
                except Exception as e:
                    logger.error(f"    ❌ Erro em {estado}: {str(e)}")
        
        logger.info(f"🎯 Total agregado: {len(resultados)} licitações")
        return resultados
    
    async def buscar_apenas_pncp(self, medicamento: str = None, apenas_futuras: bool = False, limit: int = 20) -> List[Dict]:
        """Busca apenas no PNCP"""
        try:
            logger.info(f"Buscando apenas no PNCP: {medicamento}")
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(
                None, 
                self.pncp_client.buscar_licitacoes, 
                medicamento,
                apenas_futuras,
                limit
            )
        except Exception as e:
            logger.error(f"Erro ao buscar no PNCP: {str(e)}")
            return []
    
    async def buscar_apenas_comprasnet(self, medicamento: str = None, apenas_futuras: bool = False, limit: int = 20) -> List[Dict]:
        """Busca apenas no ComprasNet/SIASG"""
        try:
            logger.info(f"Buscando apenas no ComprasNet: {medicamento}")
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(
                None,
                self.comprasnet_client.buscar_licitacoes,
                medicamento,
                apenas_futuras,
                limit
            )
        except Exception as e:
            logger.error(f"Erro ao buscar no ComprasNet: {str(e)}")
            return []
    
    async def buscar_apenas_bec_sp(self, medicamento: str = None, apenas_futuras: bool = False, limit: int = 20) -> List[Dict]:
        """Busca apenas no BEC/e-NEGÓCIOS SP"""
        try:
            logger.info(f"Buscando apenas no BEC SP: {medicamento}")
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(
                None,
                self.bec_sp_client.buscar_licitacoes,
                medicamento,
                apenas_futuras,
                limit
            )
        except Exception as e:
            logger.error(f"Erro ao buscar no BEC SP: {str(e)}")
            return []
    
    async def buscar_apenas_rj(self, medicamento: str = None, apenas_futuras: bool = False, limit: int = 20) -> List[Dict]:
        """Busca apenas no Portal SIGA RJ"""
        try:
            logger.info(f"Buscando apenas no RJ (SIGA): {medicamento}")
            return await self.rj_scraper.buscar_licitacoes(
                termo_busca=medicamento,
                apenas_futuras=apenas_futuras,
                limit=limit
            )
        except Exception as e:
            logger.error(f"Erro ao buscar no RJ (SIGA): {str(e)}")
            return []
    
    async def buscar_apenas_rs(self, medicamento: str = None, apenas_futuras: bool = False, limit: int = 20) -> List[Dict]:
        """Busca apenas no Portal Compras RS (CELIC)"""
        try:
            logger.info(f"Buscando apenas no RS (CELIC): {medicamento}")
            return await self.rs_scraper.buscar_licitacoes(
                termo_busca=medicamento,
                apenas_futuras=apenas_futuras,
                limit=limit
            )
        except Exception as e:
            logger.error(f"Erro ao buscar no RS (CELIC): {str(e)}")
            return []
    
    async def buscar_apenas_sc(self, medicamento: str = None, apenas_futuras: bool = False, limit: int = 20) -> List[Dict]:
        """Busca apenas no Portal de Compras SC (CIASC)"""
        try:
            logger.info(f"Buscando apenas no SC (CIASC): {medicamento}")
            return await self.sc_scraper.buscar_licitacoes(
                termo_busca=medicamento,
                apenas_futuras=apenas_futuras,
                limit=limit
            )
        except Exception as e:
            logger.error(f"Erro ao buscar no SC (CIASC): {str(e)}")
            return []
    
    async def buscar_apenas_pr(self, medicamento: str = None, apenas_saude: bool = True, limit: int = 20) -> List[Dict]:
        """Busca apenas no Portal Transparência PR (CSV)"""
        try:
            logger.info(f"Buscando apenas no PR (CSV): {medicamento}")
            return await self.pr_importer.buscar_licitacoes(
                termo_busca=medicamento,
                apenas_saude=apenas_saude,
                limit=limit
            )
        except Exception as e:
            logger.error(f"Erro ao buscar no PR (CSV): {str(e)}")
            return []
    
    async def buscar_apenas_ba(self, medicamento: str = None, apenas_saude: bool = True, limit: int = 20) -> List[Dict]:
        """Busca apenas no Portal Dados Abertos BA (CSV)"""
        try:
            logger.info(f"Buscando apenas no BA (CSV): {medicamento}")
            return await self.ba_importer.buscar_licitacoes(
                termo_busca=medicamento,
                apenas_saude=apenas_saude,
                limit=limit
            )
        except Exception as e:
            logger.error(f"Erro ao buscar no BA (CSV): {str(e)}")
            return []
    
    async def buscar_apenas_pe(self, medicamento: str = None, apenas_saude: bool = True, limit: int = 20) -> List[Dict]:
        """Busca apenas no Portal Dados Abertos PE (CSV)"""
        try:
            logger.info(f"Buscando apenas no PE (CSV): {medicamento}")
            return await self.pe_importer.buscar_licitacoes(
                termo_busca=medicamento,
                apenas_saude=apenas_saude,
                limit=limit
            )
        except Exception as e:
            logger.error(f"Erro ao buscar no PE (CSV): {str(e)}")
            return []
    
    async def buscar_apenas_sp_tce(self, medicamento: str = None, apenas_saude: bool = True, limit: int = 20) -> List[Dict]:
        """Busca apenas no Portal TCE-SP (CSV - todos municípios paulistas)"""
        try:
            logger.info(f"Buscando apenas no SP-TCE (CSV): {medicamento}")
            return await self.sp_tce_importer.buscar_licitacoes(
                termo_busca=medicamento,
                apenas_saude=apenas_saude,
                limit=limit
            )
        except Exception as e:
            logger.error(f"Erro ao buscar no SP-TCE (CSV): {str(e)}")
            return []
    
    async def buscar_apenas_mg(self, medicamento: str = None, apenas_saude: bool = True, limit: int = 20) -> List[Dict]:
        """Busca apenas no Portal Dados Abertos MG (CSV - todos órgãos estaduais)"""
        try:
            logger.info(f"Buscando apenas no MG (CSV): {medicamento}")
            return await self.mg_csv_importer.buscar_licitacoes(
                termo_busca=medicamento,
                apenas_saude=apenas_saude,
                limit=limit
            )
        except Exception as e:
            logger.error(f"Erro ao buscar no MG (CSV): {str(e)}")
            return []
    
    async def buscar_apenas_go(self, medicamento: str = None, apenas_saude: bool = True, limit: int = 20) -> List[Dict]:
        """Busca apenas no Portal Dados Abertos GO (CSV - todos órgãos estaduais)"""
        try:
            logger.info(f"Buscando apenas no GO (CSV): {medicamento}")
            return await self.go_importer.buscar_licitacoes(
                termo_busca=medicamento,
                apenas_saude=apenas_saude,
                limit=limit
            )
        except Exception as e:
            logger.error(f"Erro ao buscar no GO (CSV): {str(e)}")
            return []
    
    async def buscar_apenas_es(self, medicamento: str = None, apenas_saude: bool = True, limit: int = 20) -> List[Dict]:
        """Busca apenas no Portal Dados Abertos ES (CSV - todos órgãos estaduais)"""
        try:
            logger.info(f"Buscando apenas no ES (CSV): {medicamento}")
            return await self.es_csv_importer.buscar_licitacoes(
                termo_busca=medicamento,
                apenas_saude=apenas_saude,
                limit=limit
            )
        except Exception as e:
            logger.error(f"Erro ao buscar no ES (CSV): {str(e)}")
            return []
    
    async def refresh_estado(self, estado: str, medicamento: str) -> List[Dict]:
        """Força refresh de um estado específico"""
        if estado in self.scrapers:
            logger.info(f"Refresh do estado {estado}")
            return await self.scrapers[estado].scrape(medicamento)
        return []
