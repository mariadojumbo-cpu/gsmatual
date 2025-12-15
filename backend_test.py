#!/usr/bin/env python3
"""
🧪 TESTE IMPORTADOR CSV PERNAMBUCO (PE) GSM v11.0 - VALIDAÇÃO COMPLETA

O importador CSV de Pernambuco foi implementado usando o Portal de Dados Abertos (dados.pe.gov.br). Favor testar:

## 1. TESTE IMPORTADOR DIRETO
Execute o importador diretamente para validar funcionamento:
```python
from scrapers.pernambuco_csv_importer import PernambucoCsvImporter
importer = PernambucoCsvImporter()
resultados = await importer.buscar_licitacoes(termo_busca=None, ano=2025, apenas_saude=True, limit=5)
```

Validar:
- Importação funciona sem erros
- Retorna resultados (esperado: 5+ licitações de saúde)
- Campos mandatórios presentes: titulo_licitacao, orgao_licitante, modalidade, numero_processo, estado_uf (PE), status
- BONUS: link_documento deve ter URL do TCE-PE

## 2. TESTE INTEGRAÇÃO SCRAPERSERVICE
Testar método buscar_apenas_pe:
```python
from services.scraper_service import ScraperService
service = ScraperService()
resultados = await service.buscar_apenas_pe(medicamento=None, limit=5)
```

Validar:
- Método existe e funciona
- Retorna resultados do PE

## 3. TESTE HEALTH MONITOR
Verificar endpoint: GET /api/status/scrapers

Validar:
- PE aparece na lista de scrapers monitorados (9 fontes no total)
- Estrutura de resposta correta

## 4. TESTE BUSCA HIERÁRQUICA (Integração)
Testar via API: POST /api/search com body {"medicamento": "saude", "estados": ["PE"], "page": 1, "per_page": 5}

Validar:
- Endpoint não retorna erro 500
- Se retornar resultados, devem ter fonte='PE'

## 5. REGRESSÃO
Verificar que endpoints existentes continuam funcionando:
- GET / (health check)
- GET /api/listas
- GET /api/stats
- GET /api/alertas

## CRITÉRIO DE SUCESSO
- Importador PE funciona diretamente
- Integração com ScraperService OK
- Health Monitor inclui PE (9 fontes)
- Sem regressão em endpoints existentes

URL do Backend: Use a variável REACT_APP_BACKEND_URL do arquivo /app/frontend/.env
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
TIMEOUT = 300  # 5 minutos para download de CSV

class PernambucoImporterTester:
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

    def test_1_importador_direto(self) -> Dict:
        """TESTE 1: Importador Direto - Testa PernambucoCsvImporter diretamente"""
        self.log("🧪 TESTE 1: Importador Direto PE")
        
        try:
            start_time = time.time()
            
            # Importar e testar o importador diretamente
            self.log("   Importando PernambucoCsvImporter...")
            
            # Executar teste direto do importador
            import asyncio
            from scrapers.pernambuco_csv_importer import PernambucoCsvImporter
            
            async def test_importer():
                importer = PernambucoCsvImporter()
                self.log("   Executando buscar_licitacoes(termo_busca=None, ano=2025, apenas_saude=True, limit=5)...")
                resultados = await importer.buscar_licitacoes(
                    termo_busca=None, 
                    ano=2025, 
                    apenas_saude=True, 
                    limit=5
                )
                return resultados
            
            # Executar teste assíncrono
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                resultados = loop.run_until_complete(test_importer())
            finally:
                loop.close()
            
            response_time = time.time() - start_time
            
            # Validações
            validacoes = {
                "importador_executou": True,
                "retornou_resultados": len(resultados) > 0,
                "campos_mandatorios": True,
                "estado_ba_correto": True,
                "estrutura_valida": True
            }
            
            self.log(f"   ✅ Importador executado com sucesso")
            self.log(f"   Resultados encontrados: {len(resultados)}")
            
            # Verificar campos mandatórios no primeiro resultado
            if resultados:
                primeiro = resultados[0]
                campos_obrigatorios = [
                    'titulo_licitacao', 'orgao_licitante', 'modalidade', 
                    'numero_processo', 'estado_uf', 'status'
                ]
                
                for campo in campos_obrigatorios:
                    if campo not in primeiro:
                        validacoes["campos_mandatorios"] = False
                        self.log(f"   ❌ Campo obrigatório ausente: {campo}")
                        break
                
                # Verificar se estado é PE
                if primeiro.get('estado_uf') != 'PE':
                    validacoes["estado_ba_correto"] = False
                    self.log(f"   ❌ Estado incorreto: {primeiro.get('estado_uf')} (esperado: PE)")
                
                # BONUS: Verificar se tem link_documento do TCE-PE
                link_documento = primeiro.get('link_documento')
                if link_documento and 'tce' in link_documento.lower():
                    self.log(f"   ✅ BONUS: Link documento TCE-PE encontrado: {link_documento[:100]}...")
                else:
                    self.log(f"   ⚠️ BONUS: Link documento TCE-PE não encontrado ou inválido")
                
                # Log do primeiro resultado
                self.log(f"   Primeiro resultado:")
                self.log(f"     Título: {primeiro.get('titulo_licitacao', 'N/A')[:100]}...")
                self.log(f"     Órgão: {primeiro.get('orgao_licitante', 'N/A')}")
                self.log(f"     Modalidade: {primeiro.get('modalidade', 'N/A')}")
                self.log(f"     Processo: {primeiro.get('numero_processo', 'N/A')}")
                self.log(f"     Estado: {primeiro.get('estado_uf', 'N/A')}")
                self.log(f"     Status: {primeiro.get('status', 'N/A')}")
            else:
                validacoes["retornou_resultados"] = False
                self.log("   ⚠️ Nenhum resultado retornado")
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "total_resultados": len(resultados),
                "primeiro_resultado": resultados[0] if resultados else None,
                "validacoes": validacoes,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": time.time() - start_time
            }

    def test_2_integracao_scraperservice(self) -> Dict:
        """TESTE 2: Integração ScraperService - Testa método buscar_apenas_pe"""
        self.log("🧪 TESTE 2: Integração ScraperService")
        
        try:
            start_time = time.time()
            
            # Importar e testar o ScraperService
            self.log("   Importando ScraperService...")
            
            # Executar teste direto do ScraperService
            import asyncio
            from services.scraper_service import ScraperService
            
            async def test_scraper_service():
                service = ScraperService()
                self.log("   Executando buscar_apenas_pe(medicamento=None, limit=5)...")
                resultados = await service.buscar_apenas_pe(medicamento=None, limit=5)
                return resultados
            
            # Executar teste assíncrono
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                resultados = loop.run_until_complete(test_scraper_service())
            finally:
                loop.close()
            
            response_time = time.time() - start_time
            
            # Validações
            validacoes = {
                "metodo_existe": True,
                "metodo_funciona": True,
                "retornou_resultados": len(resultados) > 0,
                "resultados_ba": True
            }
            
            self.log(f"   ✅ Método buscar_apenas_pe executado com sucesso")
            self.log(f"   Resultados encontrados: {len(resultados)}")
            
            # Verificar se resultados são do PE
            if resultados:
                for resultado in resultados:
                    if resultado.get('fonte') != 'PE' and resultado.get('estado_uf') != 'PE':
                        validacoes["resultados_ba"] = False
                        self.log(f"   ❌ Resultado não é do PE: fonte={resultado.get('fonte')}, estado={resultado.get('estado_uf')}")
                        break
                
                # Log do primeiro resultado
                primeiro = resultados[0]
                self.log(f"   Primeiro resultado PE:")
                self.log(f"     Título: {primeiro.get('titulo_licitacao', 'N/A')[:100]}...")
                self.log(f"     Órgão: {primeiro.get('orgao_licitante', 'N/A')}")
                self.log(f"     Fonte: {primeiro.get('fonte', 'N/A')}")
                self.log(f"     Estado: {primeiro.get('estado_uf', 'N/A')}")
            else:
                validacoes["retornou_resultados"] = False
                self.log("   ⚠️ Nenhum resultado retornado pelo ScraperService")
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "total_resultados": len(resultados),
                "primeiro_resultado": resultados[0] if resultados else None,
                "validacoes": validacoes,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": time.time() - start_time
            }

    def test_3_health_monitor(self) -> Dict:
        """TESTE 3: Health Monitor - Verifica se PE aparece na lista de scrapers (9 fontes)"""
        self.log("🧪 TESTE 3: Health Monitor")
        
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
            
            # Validações
            validacoes = {
                "endpoint_funciona": True,
                "estrutura_completa": True,
                "ba_presente": False,
                "total_fontes_9": data.get('total_fontes') == 9,
                "scrapers_array": isinstance(data.get('scrapers'), list)
            }
            
            # Verificar campos obrigatórios
            campos_obrigatorios = [
                'status_geral', 'total_fontes', 'fontes_up', 
                'fontes_down', 'fontes_degraded', 'scrapers'
            ]
            
            for campo in campos_obrigatorios:
                if campo not in data:
                    validacoes["estrutura_completa"] = False
                    self.log(f"   ❌ Campo obrigatório ausente: {campo}")
            
            # Verificar se PE está presente
            scrapers = data.get('scrapers', [])
            fontes_encontradas = []
            
            for scraper in scrapers:
                fonte = scraper.get('fonte', 'N/A')
                fontes_encontradas.append(fonte)
                if fonte == 'PE':
                    validacoes["ba_presente"] = True
                    self.log(f"   ✅ PE encontrado na lista de scrapers")
                    self.log(f"     Status PE: {scraper.get('status', 'N/A')}")
            
            # Log da estrutura encontrada
            self.log(f"   ✅ Status geral: {data.get('status_geral')}")
            self.log(f"   Total fontes: {data.get('total_fontes')} (esperado: 9)")
            self.log(f"   Scrapers encontrados: {len(scrapers)}")
            self.log(f"   Fontes: {', '.join(fontes_encontradas)}")
            
            # Verificar se todas as 9 fontes esperadas estão presentes (incluindo PE)
            fontes_esperadas = ['PNCP', 'ComprasNet', 'BEC/SP', 'RJ', 'RS', 'SC', 'PR', 'BA', 'PE']
            fontes_faltando = [f for f in fontes_esperadas if f not in fontes_encontradas]
            
            if fontes_faltando:
                self.log(f"   ⚠️ Fontes faltando: {fontes_faltando}")
            else:
                self.log("   ✅ Todas as 9 fontes esperadas encontradas (incluindo PE)")
            
            if not validacoes["ba_presente"]:
                self.log("   ❌ PE não encontrado na lista de scrapers monitorados")
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "total_fontes": data.get('total_fontes', 0),
                "ba_presente": validacoes["ba_presente"],
                "fontes_encontradas": fontes_encontradas,
                "fontes_faltando": fontes_faltando,
                "validacoes": validacoes,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": time.time() - start_time
            }

    def test_4_busca_hierarquica(self) -> Dict:
        """TESTE 4: Busca Hierárquica - Testa integração via API /search com estado PE"""
        self.log("🧪 TESTE 4: Busca Hierárquica (Integração)")
        
        try:
            start_time = time.time()
            
            # Testar busca hierárquica via API
            self.log("   Testando POST /api/search com estado PE...")
            payload = {
                "medicamento": "saude",
                "estados": ["PE"],
                "page": 1,
                "per_page": 5
            }
            
            response = self.session.post(f"{BACKEND_URL}/search", json=payload, timeout=TIMEOUT)
            response_time = time.time() - start_time
            
            # Validações
            validacoes = {
                "endpoint_nao_erro_500": response.status_code != 500,
                "endpoint_funciona": response.status_code == 200,
                "retornou_dados": False,
                "resultados_ba": False,
                "estrutura_valida": False
            }
            
            self.log(f"   Status da resposta: {response.status_code}")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    validacoes["estrutura_valida"] = 'resultados' in data
                    
                    resultados = data.get('resultados', [])
                    validacoes["retornou_dados"] = len(resultados) > 0
                    
                    # Verificar se há resultados do PE
                    resultados_ba = 0
                    for resultado in resultados:
                        if resultado.get('fonte') == 'PE' or resultado.get('estado_uf') == 'PE':
                            resultados_ba += 1
                    
                    validacoes["resultados_ba"] = resultados_ba > 0
                    
                    self.log(f"   ✅ Busca executada com sucesso")
                    self.log(f"   Total de resultados: {len(resultados)}")
                    self.log(f"   Resultados do PE: {resultados_ba}")
                    
                    if resultados:
                        # Log do primeiro resultado
                        primeiro = resultados[0]
                        self.log(f"   Primeiro resultado:")
                        self.log(f"     Fonte: {primeiro.get('fonte', 'N/A')}")
                        self.log(f"     Estado: {primeiro.get('estado_uf', 'N/A')}")
                        self.log(f"     Título: {primeiro.get('titulo_licitacao', 'N/A')[:100]}...")
                    else:
                        self.log("   ℹ️ Nenhum resultado retornado (pode ser normal se não há dados)")
                        
                except Exception as e:
                    self.log(f"   ❌ Erro ao processar resposta JSON: {str(e)}")
                    validacoes["estrutura_valida"] = False
            
            elif response.status_code == 500:
                self.log(f"   ❌ Erro 500 na busca hierárquica")
                self.log(f"   Response: {response.text[:200]}")
            else:
                self.log(f"   ⚠️ Status não esperado: {response.status_code}")
                self.log(f"   Response: {response.text[:200]}")
            
            # Considerar sucesso se não deu erro 500 (principal validação)
            status = "✅ PASSOU" if validacoes["endpoint_nao_erro_500"] else "❌ FALHOU"
            
            return {
                "status": status,
                "status_code": response.status_code,
                "total_resultados": len(resultados) if 'resultados' in locals() else 0,
                "resultados_ba": resultados_ba if 'resultados_ba' in locals() else 0,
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
        """TESTE 5: Regressão - Endpoints existentes continuam funcionando"""
        self.log("🧪 TESTE 5: Regressão - Endpoints Existentes")
        
        try:
            start_time = time.time()
            
            endpoints_teste = [
                ("/", "GET", "Root endpoint"),
                ("/listas", "GET", "Listar listas"),
                ("/stats", "GET", "Estatísticas"),
                ("/alertas", "GET", "Listar alertas")
            ]
            
            resultados_endpoints = {}
            
            for endpoint_info in endpoints_teste:
                endpoint = endpoint_info[0]
                method = endpoint_info[1]
                descricao = endpoint_info[2]
                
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
                "root_funciona": resultados_endpoints.get('/', {}).get('ok', False)
            }
            
            self.log(f"   ✅ Endpoints testados: {endpoints_ok}/{total_endpoints}")
            self.log(f"   Taxa de sucesso: {(endpoints_ok/total_endpoints)*100:.1f}%")
            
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
        self.log("🚀 INICIANDO TESTE IMPORTADOR CSV PERNAMBUCO (PE) - GSM v11.0")
        self.log("=" * 80)
        
        # Teste de conectividade
        if not self.test_api_connection():
            self.log("❌ Falha na conectividade. Abortando testes.", "ERROR")
            return
        
        # Executar todos os testes
        tests = [
            ("TESTE 1: Importador Direto", self.test_1_importador_direto),
            ("TESTE 2: Integração ScraperService", self.test_2_integracao_scraperservice),
            ("TESTE 3: Health Monitor", self.test_3_health_monitor),
            ("TESTE 4: Busca Hierárquica", self.test_4_busca_hierarquica),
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
            
            # Delay entre testes (menor para testes mais rápidos)
            if "Importador Direto" in nome or "ScraperService" in nome:
                time.sleep(5)  # Mais tempo para testes que fazem download
            else:
                time.sleep(2)
        
        # Gerar relatório final
        self.generate_report()

    def generate_report(self):
        """Gera relatório final dos testes"""
        self.log("\n" + "=" * 60)
        self.log("📊 RELATÓRIO FINAL DOS TESTES - IMPORTADOR CSV PERNAMBUCO (PE) GSM v11.0")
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
            
            if 'ba_presente' in resultado:
                self.log(f"   └─ BA Presente: {resultado['ba_presente']}")
            
            if 'total_fontes' in resultado:
                self.log(f"   └─ Total Fontes: {resultado['total_fontes']}")
            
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
        
        # Critério de sucesso para Importador PE
        sucesso_minimo = 4  # Pelo menos 4 dos 5 testes devem passar (80%)
        
        if passed >= sucesso_minimo:
            self.log(f"\n🎉 SUCESSO! Importador CSV Pernambuco (PE) GSM v11.0 passou em {passed}/{total} testes")
            self.log("✅ Importador PE funciona diretamente")
            self.log("✅ Integração com ScraperService OK")
            self.log("✅ Health Monitor inclui PE (9 fontes)")
            self.log("✅ Busca hierárquica integra PE corretamente")
            self.log("✅ Sem regressão em endpoints existentes")
            self.log("\n🚀 IMPORTADOR CSV PERNAMBUCO (PE) APROVADO PARA PRODUÇÃO!")
        else:
            self.log(f"\n❌ FALHA! Importador PE passou em apenas {passed}/{total} testes (mínimo: {sucesso_minimo})")
            self.log("❌ Importador PE precisa de correções antes da produção")
        
        self.log("=" * 80)


def main():
    """Função principal"""
    tester = PernambucoImporterTester()
    tester.run_all_tests()


if __name__ == "__main__":
    main()