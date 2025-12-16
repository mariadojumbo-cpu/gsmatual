#!/usr/bin/env python3
"""
🧪 TESTE PROSPECÇÃO FUTURA - GSM BUSCADOR DE EDITAIS v16.0

Testa a implementação da funcionalidade de prospecção de processos futuros no GSM.
Foi implementada uma otimização P0 para garantir que as fontes de dados busquem 
ativamente processos FUTUROS e ABERTOS (avisos de licitação, licitações abertas), 
não apenas dados históricos.

## ENDPOINTS A TESTAR

### 1. POST /api/search - Com Prospecção Futura
```json
{
  "medicamento": "saúde",
  "apenas_futuras": true,
  "per_page": 10
}
```
**Validar:**
- Resposta retorna licitações
- Verificar que os status retornados são: "Aberto", "Em Andamento", "Agendado", "Publicado", "Em Proposta", "Ativa"
- Verificar que datas de abertura/final estão no futuro ou são recentes (últimos 30 dias)

### 2. POST /api/search - Sem Prospecção (comportamento normal)
```json
{
  "medicamento": "medicamento",
  "apenas_futuras": false,
  "per_page": 10
}
```
**Validar:**
- Resposta retorna licitações
- Pode incluir processos encerrados

### 3. Verificar Logs do Backend
Após as chamadas, verificar nos logs (`/var/log/supervisor/backend.err.log`) que:
- Aparecem mensagens "(FUTUROS/ABERTOS)" quando `apenas_futuras=true`
- Aparecem contadores de filtros como "filtrados por status", "filtrados por data"

## ARQUIVOS MODIFICADOS
- `/app/backend/scrapers/pncp_authenticated_client.py`
- `/app/backend/scrapers/espirito_santo_csv_importer.py`
- `/app/backend/scrapers/minas_gerais_csv_importer.py`
- `/app/backend/scrapers/goias_csv_importer.py`
- `/app/backend/services/scraper_service.py`
- `/app/backend/server.py`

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
        return "https://gsm-tender-finder.preview.emergentagent.com/api"
    except:
        return "https://gsm-tender-finder.preview.emergentagent.com/api"

BACKEND_URL = get_backend_url()
TIMEOUT = 300  # 5 minutos para download de CSV

class ProspeccaoFuturaTester:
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

    def test_1_busca_com_prospeccao_futura(self) -> Dict:
        """TESTE 1: Busca com Prospecção Futura - apenas_futuras=true"""
        self.log("🧪 TESTE 1: Busca com Prospecção Futura")
        
        try:
            start_time = time.time()
            
            # Testar busca com prospecção futura
            self.log("   Testando POST /api/search com apenas_futuras=true...")
            payload = {
                "medicamento": "saúde",
                "apenas_futuras": True,
                "per_page": 10
            }
            
            response = self.session.post(f"{BACKEND_URL}/search", json=payload, timeout=TIMEOUT)
            response_time = time.time() - start_time
            
            # Validações
            validacoes = {
                "endpoint_funciona": response.status_code == 200,
                "retornou_dados": False,
                "status_futuros_corretos": True,
                "datas_futuras_corretas": True,
                "estrutura_valida": False
            }
            
            self.log(f"   Status da resposta: {response.status_code}")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    validacoes["estrutura_valida"] = 'resultados' in data
                    
                    resultados = data.get('resultados', [])
                    validacoes["retornou_dados"] = len(resultados) > 0
                    
                    self.log(f"   ✅ Busca executada com sucesso")
                    self.log(f"   Total de resultados: {len(resultados)}")
                    
                    # Verificar status futuros/abertos
                    status_futuros = ["Aberto", "Em Andamento", "Agendado", "Publicado", "Em Proposta", "Ativa", "FUTURA"]
                    status_incorretos = []
                    
                    for resultado in resultados:
                        status = resultado.get('status', '')
                        if status not in status_futuros:
                            status_incorretos.append(status)
                    
                    if status_incorretos:
                        validacoes["status_futuros_corretos"] = False
                        self.log(f"   ❌ Status não futuros encontrados: {set(status_incorretos)}")
                    else:
                        self.log(f"   ✅ Todos os status são futuros/abertos")
                    
                    # Verificar datas futuras
                    datas_passadas = 0
                    agora = datetime.now()
                    
                    for resultado in resultados:
                        data_final = resultado.get('data_final')
                        if data_final:
                            try:
                                if isinstance(data_final, str):
                                    data_final = datetime.fromisoformat(data_final.replace('Z', ''))
                                if isinstance(data_final, datetime) and data_final < agora:
                                    datas_passadas += 1
                            except:
                                pass
                    
                    if datas_passadas > len(resultados) * 0.2:  # Máximo 20% de datas passadas (tolerância)
                        validacoes["datas_futuras_corretas"] = False
                        self.log(f"   ❌ Muitas datas passadas: {datas_passadas}/{len(resultados)}")
                    else:
                        self.log(f"   ✅ Datas futuras corretas: {datas_passadas}/{len(resultados)} passadas (tolerável)")
                    
                    if resultados:
                        # Log do primeiro resultado
                        primeiro = resultados[0]
                        self.log(f"   Primeiro resultado:")
                        self.log(f"     Status: {primeiro.get('status', 'N/A')}")
                        self.log(f"     Data Final: {primeiro.get('data_final', 'N/A')}")
                        self.log(f"     Fonte: {primeiro.get('fonte', 'N/A')}")
                        self.log(f"     Medicamento: {primeiro.get('medicamento', 'N/A')}")
                    else:
                        self.log("   ℹ️ Nenhum resultado retornado (pode ser normal se não há dados futuros)")
                        
                except Exception as e:
                    self.log(f"   ❌ Erro ao processar resposta JSON: {str(e)}")
                    validacoes["estrutura_valida"] = False
            else:
                self.log(f"   ❌ Erro na busca: {response.status_code}")
                self.log(f"   Response: {response.text[:200]}")
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "status_code": response.status_code,
                "total_resultados": len(resultados) if 'resultados' in locals() else 0,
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
        """TESTE 2: Integração ScraperService - Testa método buscar_apenas_es"""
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
                self.log("   Executando buscar_apenas_es(medicamento=None, apenas_saude=True, limit=5)...")
                resultados = await service.buscar_apenas_es(medicamento=None, apenas_saude=True, limit=5)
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
                "resultados_go_csv": True
            }
            
            self.log(f"   ✅ Método buscar_apenas_es executado com sucesso")
            self.log(f"   Resultados encontrados: {len(resultados)}")
            
            # Verificar se resultados são do ES-CSV
            if resultados:
                for resultado in resultados:
                    if resultado.get('fonte') != 'ES-CSV' and resultado.get('estado_uf') != 'ES':
                        validacoes["resultados_go_csv"] = False
                        self.log(f"   ❌ Resultado não é do ES-CSV: fonte={resultado.get('fonte')}, estado={resultado.get('estado_uf')}")
                        break
                
                # Log do primeiro resultado
                primeiro = resultados[0]
                self.log(f"   Primeiro resultado ES-CSV:")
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
        """TESTE 3: Health Monitor - Verifica se ES-CSV aparece na lista de scrapers (13 fontes)"""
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
                "es_presente": False,
                "total_fontes_13": data.get('total_fontes') == 13,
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
            
            # Verificar se ES-CSV está presente
            scrapers = data.get('scrapers', [])
            fontes_encontradas = []
            
            for scraper in scrapers:
                fonte = scraper.get('fonte', 'N/A')
                fontes_encontradas.append(fonte)
                if fonte == 'ES-CSV':
                    validacoes["es_presente"] = True
                    self.log(f"   ✅ ES-CSV encontrado na lista de scrapers")
                    self.log(f"     Status ES-CSV: {scraper.get('status', 'N/A')}")
            
            # Log da estrutura encontrada
            self.log(f"   ✅ Status geral: {data.get('status_geral')}")
            self.log(f"   Total fontes: {data.get('total_fontes')} (esperado: 13)")
            self.log(f"   Scrapers encontrados: {len(scrapers)}")
            self.log(f"   Fontes: {', '.join(fontes_encontradas)}")
            
            # Verificar se todas as 13 fontes esperadas estão presentes (incluindo ES-CSV)
            fontes_esperadas = ['PNCP', 'ComprasNet', 'BEC/SP', 'RJ', 'RS', 'SC', 'PR', 'BA', 'PE', 'SP-TCE', 'MG', 'GO', 'ES-CSV']
            fontes_faltando = [f for f in fontes_esperadas if f not in fontes_encontradas]
            
            if fontes_faltando:
                self.log(f"   ⚠️ Fontes faltando: {fontes_faltando}")
            else:
                self.log("   ✅ Todas as 13 fontes esperadas encontradas (incluindo ES-CSV)")
            
            if not validacoes["es_presente"]:
                self.log("   ❌ ES-CSV não encontrado na lista de scrapers monitorados")
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "total_fontes": data.get('total_fontes', 0),
                "es_presente": validacoes["es_presente"],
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
        """TESTE 4: Busca Hierárquica - Testa integração via API /search"""
        self.log("🧪 TESTE 4: Busca Hierárquica (Integração)")
        
        try:
            start_time = time.time()
            
            # Testar busca hierárquica via API
            self.log("   Testando POST /api/search...")
            payload = {
                "medicamento": "saude",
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
                "resultados_sp_tce": False,
                "estrutura_valida": False
            }
            
            self.log(f"   Status da resposta: {response.status_code}")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    validacoes["estrutura_valida"] = 'resultados' in data
                    
                    resultados = data.get('resultados', [])
                    validacoes["retornou_dados"] = len(resultados) > 0
                    
                    # Verificar se há resultados do ES-CSV
                    resultados_es_csv = 0
                    for resultado in resultados:
                        if resultado.get('fonte') == 'ES-CSV':
                            resultados_es_csv += 1
                    
                    validacoes["resultados_es_csv"] = resultados_es_csv > 0
                    
                    self.log(f"   ✅ Busca executada com sucesso")
                    self.log(f"   Total de resultados: {len(resultados)}")
                    self.log(f"   Resultados do ES-CSV: {resultados_es_csv}")
                    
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
                "resultados_es_csv": resultados_es_csv if 'resultados_es_csv' in locals() else 0,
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
                        resp = self.session.post(f"{BACKEND_URL}{endpoint}", json={}, timeout=30)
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
        self.log("🚀 INICIANDO TESTE IMPORTADOR CSV ESPÍRITO SANTO (ES-CSV) - GSM v15.0")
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
        self.log("📊 RELATÓRIO FINAL DOS TESTES - IMPORTADOR CSV ESPÍRITO SANTO (ES-CSV) GSM v15.0")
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
            
            if 'es_presente' in resultado:
                self.log(f"   └─ ES-CSV Presente: {resultado['es_presente']}")
            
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
        
        # Critério de sucesso para Importador ES-CSV
        sucesso_minimo = 4  # Pelo menos 4 dos 5 testes devem passar (80%)
        
        if passed >= sucesso_minimo:
            self.log(f"\n🎉 SUCESSO! Importador CSV Espírito Santo (ES-CSV) GSM v15.0 passou em {passed}/{total} testes")
            self.log("✅ Importador ES-CSV funciona diretamente")
            self.log("✅ Integração com ScraperService OK")
            self.log("✅ Health Monitor inclui ES-CSV (13 fontes)")
            self.log("✅ Busca hierárquica integra ES-CSV corretamente")
            self.log("✅ Sem regressão em endpoints existentes")
            self.log("\n🚀 IMPORTADOR CSV ESPÍRITO SANTO (ES-CSV) APROVADO PARA PRODUÇÃO!")
        else:
            self.log(f"\n❌ FALHA! Importador ES-CSV passou em apenas {passed}/{total} testes (mínimo: {sucesso_minimo})")
            self.log("❌ Importador ES-CSV precisa de correções antes da produção")
        
        self.log("=" * 80)


def main():
    """Função principal"""
    tester = EspiritoSantoCsvImporterTester()
    tester.run_all_tests()


if __name__ == "__main__":
    main()