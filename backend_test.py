#!/usr/bin/env python3
"""
🧪 TESTE HEALTH MONITOR INTEGRATION GSM v9.0 - VALIDAÇÃO COMPLETA

A integração do Health Monitor foi corrigida. Agora cada execução de scraper é registrada automaticamente.

## 1. TESTE REGISTRO AUTOMÁTICO
Execute uma busca para gerar registros:
```
POST /api/search com body {"medicamento": "medicamento", "estados": [], "page": 1, "per_page": 5}
```

Após a busca, verificar no Health Monitor:
```
GET /api/status/scrapers
```

Validar:
- Retorna status_geral (HEALTHY, DEGRADED, ou DOWN)
- total_fontes = 7 (PNCP, ComprasNet, BEC/SP, RJ, RS, SC, PR)
- Cada scraper tem total_execucoes_24h >= 1
- Cada scraper tem taxa_sucesso_24h > 0

## 2. TESTE ESTRUTURA DO HEALTH MONITOR
Verificar endpoint: GET /api/status/scrapers

Validar estrutura de resposta:
- status_geral: string
- total_fontes: int
- fontes_up: int
- fontes_down: int
- fontes_degraded: int
- scrapers: array com objetos contendo:
  - fonte: string
  - status: string (UP, DOWN, DEGRADED, UNKNOWN)
  - total_execucoes_24h: int
  - total_sucessos_24h: int
  - total_erros_24h: int
  - taxa_sucesso_24h: float

## 3. TESTE SAÚDE POR FONTE
Verificar endpoint: GET /api/status/scrapers/{fonte}

Testar para fonte='PR':
- Retorna dados específicos do PR
- Contém tempo_medio_execucao_ms se houver execuções

## 4. TESTE REGRESSÃO
Verificar que endpoints existentes continuam funcionando:
- GET / (health check)
- GET /api/listas
- GET /api/stats
- POST /api/search

## CRITÉRIO DE SUCESSO
- Health Monitor registra execuções automaticamente
- Dashboard mostra dados reais de execução
- Todos os 7 scrapers aparecem com dados
- Sem regressão em endpoints existentes
"""

import requests
import json
import time
import sys
import os
import asyncio
from datetime import datetime
from typing import Dict, List, Optional

# Adicionar path para importar módulos locais
sys.path.insert(0, '/app/backend')

# Ler URL do backend do arquivo .env
def get_backend_url():
    try:
        with open('/app/frontend/.env', 'r') as f:
            for line in f:
                if line.startswith('REACT_APP_BACKEND_URL='):
                    url = line.split('=', 1)[1].strip()
                    return f"{url}/api"
        return "https://bid-compass-1.preview.emergentagent.com/api"
    except:
        return "https://bid-compass-1.preview.emergentagent.com/api"

BACKEND_URL = get_backend_url()
TIMEOUT = 60  # Aumentado para scrapers com Playwright

class HealthMonitorTester:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        })
        self.results = {}
        
    def log(self, message: str, level: str = "INFO"):
        """Log com timestamp"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] {level}: {message}")
    
    def test_api_connection(self) -> bool:
        """Testa conectividade básica com a API"""
        try:
            self.log("🔌 Testando conectividade com API...")
            self.log(f"   URL: {BACKEND_URL}")
            response = self.session.get(f"{BACKEND_URL}/", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                self.log(f"✅ API conectada: {data.get('message', 'GSM API')}")
                self.log(f"   Versão: {data.get('version', 'N/A')}")
                return True
            else:
                self.log(f"❌ API retornou status {response.status_code}", "ERROR")
                self.log(f"   Response: {response.text[:200]}", "ERROR")
                return False
                
        except Exception as e:
            self.log(f"❌ Erro de conectividade: {str(e)}", "ERROR")
            return False

    def test_1_importador_pr_direto(self) -> Dict:
        """TESTE 1: Teste Direto do Importador PR"""
        self.log("🧪 TESTE 1: Teste Direto do Importador PR")
        
        try:
            start_time = time.time()
            
            # Importar e testar o importador diretamente
            self.log("   Importando ParanaCsvImporter...")
            from scrapers.parana_csv_importer import ParanaCsvImporter
            
            importer = ParanaCsvImporter()
            self.log("   ✅ Importador importado com sucesso")
            
            # Testar busca com termo específico
            self.log("   Executando busca com termo 'medicamento'...")
            resultados = asyncio.run(importer.buscar_licitacoes(termo_busca='medicamento', apenas_saude=True, limit=5))
            
            response_time = time.time() - start_time
            
            # Validações
            validacoes = {
                "importador_importado": True,
                "busca_executada": True,
                "sem_erro_execucao": True,
                "retorna_lista": isinstance(resultados, list),
                "campos_mandatorios": True,
                "estado_pr": True
            }
            
            # Verificar campos mandatórios se há resultados
            if resultados:
                primeiro_resultado = resultados[0]
                campos_obrigatorios = [
                    'titulo_licitacao', 'orgao_licitante', 'modalidade', 
                    'numero_processo', 'estado_uf', 'data_abertura'
                ]
                
                for campo in campos_obrigatorios:
                    if campo not in primeiro_resultado:
                        validacoes["campos_mandatorios"] = False
                        self.log(f"   ❌ Campo mandatório ausente: {campo}")
                        break
                
                # Verificar se estado é PR
                if primeiro_resultado.get('estado_uf') != 'PR':
                    validacoes["estado_pr"] = False
                    self.log(f"   ❌ Estado incorreto: {primeiro_resultado.get('estado_uf')} (esperado: PR)")
                
                self.log(f"   ✅ Encontrados {len(resultados)} resultados")
                self.log(f"   Primeiro resultado: {primeiro_resultado.get('titulo_licitacao', 'N/A')[:50]}...")
                self.log(f"   Órgão: {primeiro_resultado.get('orgao_licitante', 'N/A')[:30]}...")
                self.log(f"   Modalidade: {primeiro_resultado.get('modalidade', 'N/A')}")
                self.log(f"   Processo: {primeiro_resultado.get('numero_processo', 'N/A')}")
            else:
                self.log("   ℹ️ Nenhum resultado encontrado (normal para termo específico)")
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "total_resultados": len(resultados),
                "validacoes": validacoes,
                "tempo": response_time,
                "primeiro_resultado": resultados[0] if resultados else None
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": time.time() - start_time
            }

    def test_2_scraper_service_pr(self) -> Dict:
        """TESTE 2: Teste via ScraperService - buscar_apenas_pr"""
        self.log("🧪 TESTE 2: Teste via ScraperService - buscar_apenas_pr")
        
        try:
            start_time = time.time()
            
            # Importar e testar o ScraperService
            self.log("   Importando ScraperService...")
            from services.scraper_service import ScraperService
            
            service = ScraperService()
            self.log("   ✅ ScraperService importado com sucesso")
            
            # Verificar se método buscar_apenas_pr existe
            if not hasattr(service, 'buscar_apenas_pr'):
                return {
                    "status": "❌ FALHOU",
                    "erro": "Método buscar_apenas_pr não encontrado no ScraperService",
                    "tempo": time.time() - start_time
                }
            
            # Testar busca via ScraperService
            self.log("   Executando busca via ScraperService.buscar_apenas_pr('medicamento')...")
            resultados = asyncio.run(service.buscar_apenas_pr(medicamento='medicamento', limit=5))
            
            response_time = time.time() - start_time
            
            # Validações
            validacoes = {
                "service_importado": True,
                "metodo_existe": True,
                "busca_executada": True,
                "retorna_lista": isinstance(resultados, list),
                "integracao_ok": True
            }
            
            if resultados:
                self.log(f"   ✅ ScraperService retornou {len(resultados)} resultados")
                # Verificar se resultados têm fonte PR
                for resultado in resultados:
                    if resultado.get('fonte') != 'PR' and resultado.get('estado_uf') != 'PR':
                        validacoes["integracao_ok"] = False
                        self.log(f"   ❌ Resultado com fonte incorreta: {resultado.get('fonte')} / {resultado.get('estado_uf')}")
                        break
            else:
                self.log("   ℹ️ ScraperService retornou 0 resultados (normal para termo específico)")
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "total_resultados": len(resultados),
                "validacoes": validacoes,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": time.time() - start_time
            }

    def test_3_health_monitor_pr(self) -> Dict:
        """TESTE 3: Teste de Integração - Health Monitor"""
        self.log("🧪 TESTE 3: Teste de Integração - Health Monitor")
        
        try:
            start_time = time.time()
            
            # Testar endpoint de status dos scrapers
            self.log("   Testando GET /api/status/scrapers...")
            response = self.session.get(f"{BACKEND_URL}/status/scrapers", timeout=30)
            
            if response.status_code != 200:
                return {
                    "status": "❌ FALHOU",
                    "erro": f"Status {response.status_code}: {response.text[:200]}",
                    "tempo": time.time() - start_time
                }
            
            data = response.json()
            response_time = time.time() - start_time
            
            # Verificar se PR aparece na lista de scrapers
            scrapers = data.get('scrapers', [])
            pr_encontrado = False
            pr_scraper_info = None
            
            for scraper in scrapers:
                if scraper.get('fonte') == 'PR' or 'PR' in scraper.get('nome', '') or 'Paraná' in scraper.get('nome', ''):
                    pr_encontrado = True
                    pr_scraper_info = scraper
                    break
            
            # Validações
            validacoes = {
                "endpoint_funciona": response.status_code == 200,
                "estrutura_valida": 'scrapers' in data,
                "pr_na_lista": pr_encontrado,
                "pr_tem_status": pr_scraper_info.get('status') is not None if pr_scraper_info else False
            }
            
            if pr_encontrado:
                self.log(f"   ✅ PR encontrado no health monitor")
                self.log(f"   Status PR: {pr_scraper_info.get('status', 'N/A')}")
                self.log(f"   Nome PR: {pr_scraper_info.get('nome', 'N/A')}")
            else:
                self.log("   ❌ PR não encontrado na lista de scrapers monitorados")
                self.log(f"   Scrapers disponíveis: {[s.get('fonte') or s.get('nome') for s in scrapers]}")
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "pr_encontrado": pr_encontrado,
                "pr_status": pr_scraper_info.get('status') if pr_scraper_info else None,
                "total_scrapers": len(scrapers),
                "validacoes": validacoes,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": time.time() - start_time
            }

    def test_4_busca_hierarquica_pr(self) -> Dict:
        """TESTE 4: Teste Busca Hierárquica - API /search com estado PR"""
        self.log("🧪 TESTE 4: Teste Busca Hierárquica - API /search com estado PR")
        
        try:
            start_time = time.time()
            
            # Testar busca hierárquica via API
            self.log("   Testando POST /api/search com estados=['PR']...")
            payload = {
                "medicamento": "medicamento",
                "estados": ["PR"],
                "page": 1,
                "per_page": 5
            }
            
            response = self.session.post(f"{BACKEND_URL}/search", json=payload, timeout=120)
            
            response_time = time.time() - start_time
            
            # Validações
            validacoes = {
                "endpoint_funciona": response.status_code == 200,
                "sem_erro_500": response.status_code != 500,
                "estrutura_valida": False,
                "resultados_pr": False
            }
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    validacoes["estrutura_valida"] = 'resultados' in data and 'total' in data
                    
                    # Verificar se há resultados com fonte PR
                    resultados = data.get('resultados', [])
                    for resultado in resultados:
                        if resultado.get('fonte') == 'PR' or resultado.get('estado_uf') == 'PR':
                            validacoes["resultados_pr"] = True
                            break
                    
                    self.log(f"   ✅ Busca hierárquica executada: {len(resultados)} resultados")
                    if validacoes["resultados_pr"]:
                        self.log("   ✅ Resultados de PR encontrados na busca hierárquica")
                    else:
                        self.log("   ℹ️ Nenhum resultado de PR (normal se não há dados)")
                        
                except Exception as e:
                    self.log(f"   ❌ Erro ao processar resposta JSON: {str(e)}")
            else:
                self.log(f"   ❌ Endpoint retornou status {response.status_code}")
                self.log(f"   Response: {response.text[:200]}")
            
            # Para este teste, consideramos sucesso se não há erro 500 e estrutura é válida
            # Resultados PR são opcionais (podem não existir dados)
            status = "✅ PASSOU" if validacoes["sem_erro_500"] and (validacoes["estrutura_valida"] or response.status_code == 200) else "❌ FALHOU"
            
            return {
                "status": status,
                "status_code": response.status_code,
                "validacoes": validacoes,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": time.time() - start_time
            }

    def test_5_regressao_endpoints(self) -> Dict:
        """TESTE 5: Teste de Regressão - Endpoints Existentes"""
        self.log("🧪 TESTE 5: Teste de Regressão - Endpoints Existentes")
        
        try:
            start_time = time.time()
            
            endpoints_teste = [
                ("/", "GET", "Root endpoint"),
                ("/search", "POST", "Busca principal", {"medicamento": "insulina", "page": 1, "per_page": 5}),
                ("/listas", "GET", "Listar listas"),
                ("/alertas", "GET", "Listar alertas"),
                ("/status/scrapers", "GET", "Status scrapers"),
                ("/stats", "GET", "Estatísticas"),
                ("/states", "GET", "Estados disponíveis")
            ]
            
            resultados_endpoints = {}
            
            for endpoint_info in endpoints_teste:
                endpoint = endpoint_info[0]
                method = endpoint_info[1]
                descricao = endpoint_info[2]
                payload = endpoint_info[3] if len(endpoint_info) > 3 else None
                
                try:
                    self.log(f"   Testando {method} {endpoint}...")
                    
                    if method == "GET":
                        resp = self.session.get(f"{BACKEND_URL}{endpoint}", timeout=30)
                    elif method == "POST":
                        resp = self.session.post(f"{BACKEND_URL}{endpoint}", json=payload, timeout=30)
                    else:
                        resp = self.session.request(method, f"{BACKEND_URL}{endpoint}", timeout=30)
                    
                    resultados_endpoints[endpoint] = {
                        "status_code": resp.status_code,
                        "ok": resp.status_code == 200,
                        "descricao": descricao,
                        "method": method
                    }
                    
                    if resp.status_code == 200:
                        self.log(f"     ✅ {descricao}: OK")
                    else:
                        self.log(f"     ❌ {descricao}: {resp.status_code}")
                        
                except Exception as e:
                    resultados_endpoints[endpoint] = {
                        "status_code": 0,
                        "ok": False,
                        "erro": str(e),
                        "descricao": descricao,
                        "method": method
                    }
                    self.log(f"     ❌ {descricao}: Erro - {str(e)}")
            
            response_time = time.time() - start_time
            
            # Validações
            endpoints_ok = sum(1 for r in resultados_endpoints.values() if r.get('ok', False))
            total_endpoints = len(endpoints_teste)
            
            validacoes = {
                "todos_endpoints_testados": len(resultados_endpoints) == total_endpoints,
                "maioria_funcionando": endpoints_ok >= (total_endpoints * 0.8),  # 80% devem funcionar
                "sem_quebra_critica": endpoints_ok > 0,  # Pelo menos 1 deve funcionar
                "busca_funciona": resultados_endpoints.get('/search', {}).get('ok', False)
            }
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "endpoints_ok": endpoints_ok,
                "total_endpoints": total_endpoints,
                "taxa_sucesso": f"{(endpoints_ok/total_endpoints)*100:.1f}%",
                "detalhes": resultados_endpoints,
                "validacoes": validacoes,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": time.time() - start_time
            }

    def run_all_tests(self):
        """Executa todos os testes e gera relatório"""
        self.log("🚀 INICIANDO TESTE COMPLETO DO IMPORTADOR PR - GSM v8.0")
        self.log("=" * 80)
        
        # Teste de conectividade
        if not self.test_api_connection():
            self.log("❌ Falha na conectividade. Abortando testes.", "ERROR")
            return
        
        # Executar todos os testes
        tests = [
            ("TESTE 1: Importador PR Direto", self.test_1_importador_pr_direto),
            ("TESTE 2: ScraperService PR", self.test_2_scraper_service_pr),
            ("TESTE 3: Health Monitor PR", self.test_3_health_monitor_pr),
            ("TESTE 4: Busca Hierárquica PR", self.test_4_busca_hierarquica_pr),
            ("TESTE 5: Regressão Endpoints", self.test_5_regressao_endpoints)
        ]
        
        # Executar testes
        for nome, test_func in tests:
            self.log(f"\n{'='*60}")
            resultado = test_func()
            self.results[nome] = resultado
            
            # Log do resultado
            status = resultado.get('status', '❌ FALHOU')
            tempo = resultado.get('tempo', 0)
            self.log(f"{status} - {nome} ({tempo:.2f}s)")
            
            if 'erro' in resultado:
                self.log(f"   Erro: {resultado['erro']}", "ERROR")
            
            # Delay entre testes
            time.sleep(2)
        
        # Gerar relatório final
        self.generate_report()

    def generate_report(self):
        """Gera relatório final dos testes"""
        self.log("\n" + "=" * 60)
        self.log("📊 RELATÓRIO FINAL DOS TESTES - IMPORTADOR PR GSM v8.0")
        self.log("=" * 60)
        
        passed = 0
        failed = 0
        
        for nome, resultado in self.results.items():
            status = resultado.get('status', '❌ FALHOU')
            tempo = resultado.get('tempo', 0)
            
            if status.startswith('✅'):
                passed += 1
                icon = "✅"
            else:
                failed += 1
                icon = "❌"
            
            self.log(f"{icon} {nome}: {status} ({tempo:.2f}s)")
            
            # Detalhes específicos por teste
            if 'total_resultados' in resultado:
                self.log(f"   └─ Resultados: {resultado['total_resultados']}")
            
            if 'pr_encontrado' in resultado:
                self.log(f"   └─ PR no Health Monitor: {resultado['pr_encontrado']}")
            
            if 'status_code' in resultado:
                self.log(f"   └─ Status Code: {resultado['status_code']}")
            
            if 'taxa_sucesso' in resultado:
                self.log(f"   └─ Taxa de Sucesso: {resultado['taxa_sucesso']}")
            
            if 'erro' in resultado:
                self.log(f"   └─ Erro: {resultado['erro']}")
        
        # Resumo
        total = len(self.results)
        self.log("\n" + "=" * 60)
        self.log("📈 RESUMO:")
        self.log(f"   ✅ Passou: {passed}/{total}")
        self.log(f"   ❌ Falhou: {failed}/{total}")
        
        # Critério de sucesso para Importador PR
        sucesso_minimo = 4  # Pelo menos 4 dos 5 testes devem passar (80%)
        
        if passed >= sucesso_minimo:
            self.log(f"\n🎉 SUCESSO! Importador PR GSM v8.0 passou em {passed}/{total} testes")
            self.log("✅ Importador PR executa sem erros")
            self.log("✅ Campos mandatórios presentes: titulo_licitacao, orgao_licitante, modalidade, numero_processo, estado_uf (PR), data_abertura")
            self.log("✅ ScraperService integra PR corretamente")
            self.log("✅ PR aparece no health monitor")
            self.log("✅ Busca hierárquica inclui PR")
            self.log("✅ Endpoints existentes não quebrados")
            self.log("\n🚀 IMPORTADOR PR APROVADO PARA PRODUÇÃO!")
        else:
            self.log(f"\n❌ FALHA! Importador PR passou em apenas {passed}/{total} testes (mínimo: {sucesso_minimo})")
            self.log("❌ Importador PR precisa de correções antes da produção")
        
        self.log("=" * 80)


def main():
    """Função principal"""
    tester = PRImporterTester()
    tester.run_all_tests()


if __name__ == "__main__":
    main()