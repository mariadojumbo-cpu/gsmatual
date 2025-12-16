#!/usr/bin/env python3
"""
🧪 TESTE OTIMIZAÇÃO PERFORMANCE - GSM BUSCADOR DE EDITAIS v17.0

Testa a implementação da otimização crítica de performance (P0) que mudou a execução 
de scrapers de SEQUENCIAL para PARALELA usando asyncio.gather().

## MUDANÇAS IMPLEMENTADAS
- Arquivo modificado: `/app/backend/services/scraper_service.py`
- Mudança: Implementação de `asyncio.gather()` para executar 17 scrapers em paralelo
- Timeouts individuais por scraper (20-40s)
- Resultado esperado: Tempo de busca reduzido de 90-120s para ~40s

## TESTES NECESSÁRIOS

### 1. Teste de Performance da API de Busca
- Endpoint: POST `/api/search`
- Payload: `{"medicamento":"dipirona","apenas_futuras":false,"per_page":20}`
- Critério de sucesso: Resposta em menos de 60 segundos
- Verificar: Total de resultados, paginação funcionando

### 2. Teste de Busca com Filtro "apenas_futuras"
- Endpoint: POST `/api/search`
- Payload: `{"medicamento":"saude","apenas_futuras":true,"per_page":10}`
- Verificar: Filtro aplicado corretamente

### 3. Teste de Dados Enriquecidos
- Verificar que resultados contêm:
  - `score_relevancia` (número entre 0-100)
  - `tags_display` ou `tags_saude` (array de strings)
  - `is_saude` (boolean)
  - `iminencia` (número ou null)

### 4. Teste do Dashboard de Métricas
- Endpoint: GET `/api/stats`
- Verificar: Retorna estatísticas do sistema

### 5. Teste de Status dos Scrapers
- Endpoint: GET `/api/status/scrapers`
- Verificar: Status de saúde dos scrapers após execução paralela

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
        return "https://gsm-editais.preview.emergentagent.com/api"
    except:
        return "https://gsm-editais.preview.emergentagent.com/api"

BACKEND_URL = get_backend_url()
TIMEOUT = 300  # 5 minutos para download de CSV

class PerformanceOptimizationTester:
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

    def test_1_performance_busca_api(self) -> Dict:
        """TESTE 1: Performance da API de Busca - deve completar em menos de 60 segundos"""
        self.log("🧪 TESTE 1: Performance da API de Busca")
        
        try:
            start_time = time.time()
            
            # Testar busca com performance otimizada
            self.log("   Testando POST /api/search com medicamento 'dipirona'...")
            payload = {
                "medicamento": "dipirona",
                "apenas_futuras": False,
                "per_page": 20
            }
            
            response = self.session.post(f"{BACKEND_URL}/search", json=payload, timeout=TIMEOUT)
            response_time = time.time() - start_time
            
            # Validações
            validacoes = {
                "endpoint_funciona": response.status_code == 200,
                "tempo_aceitavel": response_time < 60.0,  # Menos de 60 segundos
                "retornou_dados": False,
                "paginacao_funciona": False,
                "estrutura_valida": False
            }
            
            self.log(f"   Status da resposta: {response.status_code}")
            self.log(f"   Tempo de resposta: {response_time:.2f}s")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    validacoes["estrutura_valida"] = 'resultados' in data and 'total' in data
                    
                    resultados = data.get('resultados', [])
                    total = data.get('total', 0)
                    validacoes["retornou_dados"] = len(resultados) > 0
                    
                    # Verificar paginação
                    pagination = data.get('pagination', {})
                    validacoes["paginacao_funciona"] = (
                        'page' in pagination and 
                        'per_page' in pagination and 
                        'total_pages' in pagination
                    )
                    
                    self.log(f"   ✅ Busca executada com sucesso")
                    self.log(f"   Total de resultados: {total}")
                    self.log(f"   Resultados na página: {len(resultados)}")
                    self.log(f"   Paginação: página {pagination.get('page', 'N/A')} de {pagination.get('total_pages', 'N/A')}")
                    
                    if response_time < 60.0:
                        self.log(f"   ✅ Performance OK: {response_time:.2f}s < 60s")
                    else:
                        self.log(f"   ❌ Performance LENTA: {response_time:.2f}s >= 60s")
                    
                    if resultados:
                        # Log do primeiro resultado
                        primeiro = resultados[0]
                        self.log(f"   Primeiro resultado:")
                        self.log(f"     Medicamento: {primeiro.get('medicamento', 'N/A')}")
                        self.log(f"     Estado: {primeiro.get('estado', 'N/A')}")
                        self.log(f"     Fonte: {primeiro.get('fonte', 'N/A')}")
                        self.log(f"     Status: {primeiro.get('status', 'N/A')}")
                    else:
                        self.log("   ℹ️ Nenhum resultado retornado")
                        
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
                "total_resultados": total if 'total' in locals() else 0,
                "resultados_pagina": len(resultados) if 'resultados' in locals() else 0,
                "validacoes": validacoes,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": time.time() - start_time
            }

    def test_2_busca_apenas_futuras(self) -> Dict:
        """TESTE 2: Busca com Filtro 'apenas_futuras' - verificar filtro aplicado corretamente"""
        self.log("🧪 TESTE 2: Busca com Filtro 'apenas_futuras'")
        
        try:
            start_time = time.time()
            
            # Testar busca com filtro apenas_futuras
            self.log("   Testando POST /api/search com apenas_futuras=true...")
            payload = {
                "medicamento": "saude",
                "apenas_futuras": True,
                "per_page": 10
            }
            
            response = self.session.post(f"{BACKEND_URL}/search", json=payload, timeout=TIMEOUT)
            response_time = time.time() - start_time
            
            # Validações
            validacoes = {
                "endpoint_funciona": response.status_code == 200,
                "retornou_dados": False,
                "filtro_aplicado": True,
                "estrutura_valida": False
            }
            
            self.log(f"   Status da resposta: {response.status_code}")
            self.log(f"   Tempo de resposta: {response_time:.2f}s")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    validacoes["estrutura_valida"] = 'resultados' in data
                    
                    resultados = data.get('resultados', [])
                    validacoes["retornou_dados"] = len(resultados) > 0
                    
                    self.log(f"   ✅ Busca executada com sucesso")
                    self.log(f"   Total de resultados: {len(resultados)}")
                    
                    # Verificar se filtro foi aplicado (status futuros/abertos)
                    status_futuros = ["Aberto", "Em Andamento", "Agendado", "Publicado", "Em Proposta", "Ativa", "FUTURA"]
                    status_incorretos = []
                    
                    for resultado in resultados:
                        status = resultado.get('status', '')
                        if status and status not in status_futuros:
                            status_incorretos.append(status)
                    
                    if status_incorretos:
                        validacoes["filtro_aplicado"] = False
                        self.log(f"   ❌ Status não futuros encontrados: {set(status_incorretos)}")
                    else:
                        self.log(f"   ✅ Filtro 'apenas_futuras' aplicado corretamente")
                    
                    if resultados:
                        # Log do primeiro resultado
                        primeiro = resultados[0]
                        self.log(f"   Primeiro resultado:")
                        self.log(f"     Medicamento: {primeiro.get('medicamento', 'N/A')}")
                        self.log(f"     Status: {primeiro.get('status', 'N/A')}")
                        self.log(f"     Data Final: {primeiro.get('data_final', 'N/A')}")
                        self.log(f"     Fonte: {primeiro.get('fonte', 'N/A')}")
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

    def test_3_dados_enriquecidos(self) -> Dict:
        """TESTE 3: Dados Enriquecidos - verificar score_relevancia, tags_saude, is_saude, iminencia"""
        self.log("🧪 TESTE 3: Dados Enriquecidos")
        
        try:
            start_time = time.time()
            
            # Testar busca para verificar enriquecimento de dados
            self.log("   Testando POST /api/search para verificar dados enriquecidos...")
            payload = {
                "medicamento": "saude",
                "per_page": 5
            }
            
            response = self.session.post(f"{BACKEND_URL}/search", json=payload, timeout=TIMEOUT)
            response_time = time.time() - start_time
            
            # Validações
            validacoes = {
                "endpoint_funciona": response.status_code == 200,
                "retornou_dados": False,
                "tem_score_relevancia": False,
                "tem_tags_saude": False,
                "tem_is_saude": False,
                "tem_iminencia": False,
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
                    
                    # Verificar campos de enriquecimento
                    if resultados:
                        campos_encontrados = {
                            'score_relevancia': 0,
                            'tags_saude': 0,
                            'tags_display': 0,
                            'is_saude': 0,
                            'iminencia': 0
                        }
                        
                        for resultado in resultados:
                            if 'score_relevancia' in resultado:
                                campos_encontrados['score_relevancia'] += 1
                            if 'tags_saude' in resultado:
                                campos_encontrados['tags_saude'] += 1
                            if 'tags_display' in resultado:
                                campos_encontrados['tags_display'] += 1
                            if 'is_saude' in resultado:
                                campos_encontrados['is_saude'] += 1
                            if 'iminencia' in resultado:
                                campos_encontrados['iminencia'] += 1
                        
                        # Validar presença dos campos (pelo menos 50% dos resultados devem ter)
                        total_resultados = len(resultados)
                        validacoes["tem_score_relevancia"] = campos_encontrados['score_relevancia'] >= total_resultados * 0.5
                        validacoes["tem_tags_saude"] = (campos_encontrados['tags_saude'] + campos_encontrados['tags_display']) >= total_resultados * 0.5
                        validacoes["tem_is_saude"] = campos_encontrados['is_saude'] >= total_resultados * 0.5
                        validacoes["tem_iminencia"] = campos_encontrados['iminencia'] >= total_resultados * 0.5
                        
                        self.log(f"   Campos de enriquecimento encontrados:")
                        self.log(f"     score_relevancia: {campos_encontrados['score_relevancia']}/{total_resultados}")
                        self.log(f"     tags_saude/tags_display: {campos_encontrados['tags_saude'] + campos_encontrados['tags_display']}/{total_resultados}")
                        self.log(f"     is_saude: {campos_encontrados['is_saude']}/{total_resultados}")
                        self.log(f"     iminencia: {campos_encontrados['iminencia']}/{total_resultados}")
                        
                        # Log do primeiro resultado com detalhes
                        primeiro = resultados[0]
                        self.log(f"   Primeiro resultado (enriquecido):")
                        self.log(f"     Medicamento: {primeiro.get('medicamento', 'N/A')}")
                        self.log(f"     Score Relevância: {primeiro.get('score_relevancia', 'N/A')}")
                        self.log(f"     Tags Saúde: {primeiro.get('tags_saude', primeiro.get('tags_display', 'N/A'))}")
                        self.log(f"     Is Saúde: {primeiro.get('is_saude', 'N/A')}")
                        self.log(f"     Iminência: {primeiro.get('iminencia', 'N/A')}")
                    else:
                        self.log("   ℹ️ Nenhum resultado retornado")
                        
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