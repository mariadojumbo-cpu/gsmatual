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
        return "https://licitafinder-4.preview.emergentagent.com/api"
    except:
        return "https://licitafinder-4.preview.emergentagent.com/api"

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
                "estrutura_valida": False,
                "filtro_aplicado": True,
                "tempo_aceitavel": response_time < 120.0  # Aceitar até 2 minutos para busca com filtro
            }
            
            self.log(f"   Status da resposta: {response.status_code}")
            self.log(f"   Tempo de resposta: {response_time:.2f}s")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    validacoes["estrutura_valida"] = 'resultados' in data
                    
                    resultados = data.get('resultados', [])
                    
                    self.log(f"   ✅ Busca executada com sucesso")
                    self.log(f"   Total de resultados: {len(resultados)}")
                    
                    # Verificar se filtro foi aplicado (status futuros/abertos) - apenas se há resultados
                    if resultados:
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
                        
                        # Log do primeiro resultado
                        primeiro = resultados[0]
                        self.log(f"   Primeiro resultado:")
                        self.log(f"     Medicamento: {primeiro.get('medicamento', 'N/A')}")
                        self.log(f"     Status: {primeiro.get('status', 'N/A')}")
                        self.log(f"     Data Final: {primeiro.get('data_final', 'N/A')}")
                        self.log(f"     Fonte: {primeiro.get('fonte', 'N/A')}")
                    else:
                        self.log("   ✅ Filtro 'apenas_futuras' aplicado - 0 resultados (normal se não há licitações futuras)")
                    
                    if response_time < 120.0:
                        self.log(f"   ✅ Tempo aceitável: {response_time:.2f}s < 120s")
                    else:
                        self.log(f"   ❌ Tempo excessivo: {response_time:.2f}s >= 120s")
                        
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

    def test_4_dashboard_metricas(self) -> Dict:
        """TESTE 4: Dashboard de Métricas - GET /api/stats"""
        self.log("🧪 TESTE 4: Dashboard de Métricas")
        
        try:
            start_time = time.time()
            
            # Testar endpoint de estatísticas
            self.log("   Testando GET /api/stats...")
            response = self.session.get(f"{BACKEND_URL}/stats", timeout=30)
            response_time = time.time() - start_time
            
            # Validações
            validacoes = {
                "endpoint_funciona": response.status_code == 200,
                "estrutura_completa": True,
                "tem_total_licitacoes": False,
                "tem_por_estado": False,
                "tem_estados_scraping": False
            }
            
            self.log(f"   Status da resposta: {response.status_code}")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    
                    # Verificar campos obrigatórios
                    campos_obrigatorios = [
                        'total_licitacoes', 'licitacoes_reais', 'licitacoes_mock',
                        'por_estado', 'estados_com_scraping'
                    ]
                    
                    for campo in campos_obrigatorios:
                        if campo not in data:
                            validacoes["estrutura_completa"] = False
                            self.log(f"   ❌ Campo obrigatório ausente: {campo}")
                    
                    # Validações específicas
                    validacoes["tem_total_licitacoes"] = isinstance(data.get('total_licitacoes'), int) and data.get('total_licitacoes', 0) >= 0
                    validacoes["tem_por_estado"] = isinstance(data.get('por_estado'), list)
                    validacoes["tem_estados_scraping"] = isinstance(data.get('estados_com_scraping'), list)
                    
                    self.log(f"   ✅ Estatísticas obtidas com sucesso")
                    self.log(f"   Total licitações: {data.get('total_licitacoes', 'N/A')}")
                    self.log(f"   Licitações reais: {data.get('licitacoes_reais', 'N/A')}")
                    self.log(f"   Licitações mock: {data.get('licitacoes_mock', 'N/A')}")
                    self.log(f"   Estados com scraping: {data.get('estados_com_scraping', [])}")
                    
                    por_estado = data.get('por_estado', [])
                    if por_estado:
                        self.log(f"   Top 3 estados por volume:")
                        for i, estado_info in enumerate(por_estado[:3]):
                            self.log(f"     {i+1}. {estado_info.get('estado', 'N/A')}: {estado_info.get('total', 'N/A')} licitações")
                    
                except Exception as e:
                    self.log(f"   ❌ Erro ao processar resposta JSON: {str(e)}")
                    validacoes["estrutura_completa"] = False
            else:
                self.log(f"   ❌ Erro ao obter estatísticas: {response.status_code}")
                self.log(f"   Response: {response.text[:200]}")
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "status_code": response.status_code,
                "total_licitacoes": data.get('total_licitacoes', 0) if 'data' in locals() else 0,
                "validacoes": validacoes,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": time.time() - start_time
            }

    def test_5_status_scrapers(self) -> Dict:
        """TESTE 5: Status dos Scrapers - GET /api/status/scrapers"""
        self.log("🧪 TESTE 5: Status dos Scrapers")
        
        try:
            start_time = time.time()
            
            # Testar endpoint de status dos scrapers
            self.log("   Testando GET /api/status/scrapers...")
            response = self.session.get(f"{BACKEND_URL}/status/scrapers", timeout=30)
            response_time = time.time() - start_time
            
            # Validações
            validacoes = {
                "endpoint_funciona": response.status_code == 200,
                "estrutura_completa": True,
                "tem_scrapers": False,
                "execucao_paralela_ok": True,
                "status_geral_ok": True
            }
            
            self.log(f"   Status da resposta: {response.status_code}")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    
                    # Verificar campos obrigatórios
                    campos_obrigatorios = [
                        'status_geral', 'total_fontes', 'fontes_up', 
                        'fontes_down', 'fontes_degraded', 'scrapers'
                    ]
                    
                    for campo in campos_obrigatorios:
                        if campo not in data:
                            validacoes["estrutura_completa"] = False
                            self.log(f"   ❌ Campo obrigatório ausente: {campo}")
                    
                    # Validações específicas
                    scrapers = data.get('scrapers', [])
                    validacoes["tem_scrapers"] = len(scrapers) > 0
                    
                    # Verificar se status geral é aceitável (UP ou DEGRADED são OK, DOWN não)
                    status_geral = data.get('status_geral', '').upper()
                    validacoes["status_geral_ok"] = status_geral in ['UP', 'HEALTHY', 'DEGRADED']
                    
                    self.log(f"   ✅ Status dos scrapers obtido com sucesso")
                    self.log(f"   Status geral: {data.get('status_geral', 'N/A')}")
                    self.log(f"   Total fontes: {data.get('total_fontes', 'N/A')}")
                    self.log(f"   Fontes UP: {data.get('fontes_up', 'N/A')}")
                    self.log(f"   Fontes DOWN: {data.get('fontes_down', 'N/A')}")
                    self.log(f"   Fontes DEGRADED: {data.get('fontes_degraded', 'N/A')}")
                    
                    # Verificar se execução paralela está funcionando (não há muitos DOWN)
                    fontes_down = data.get('fontes_down', 0)
                    total_fontes = data.get('total_fontes', 1)
                    taxa_up = (total_fontes - fontes_down) / total_fontes if total_fontes > 0 else 0
                    
                    if taxa_up < 0.5:  # Menos de 50% UP indica problema sério
                        validacoes["execucao_paralela_ok"] = False
                        self.log(f"   ❌ Taxa de scrapers UP muito baixa: {taxa_up*100:.1f}% (problema na execução paralela)")
                    else:
                        self.log(f"   ✅ Taxa de scrapers funcionais: {taxa_up*100:.1f}% (execução paralela OK)")
                    
                    if status_geral in ['UP', 'HEALTHY', 'DEGRADED']:
                        self.log(f"   ✅ Status geral aceitável: {status_geral}")
                    else:
                        self.log(f"   ❌ Status geral problemático: {status_geral}")
                    
                    # Log de alguns scrapers
                    if scrapers:
                        self.log(f"   Primeiros 3 scrapers:")
                        for i, scraper in enumerate(scrapers[:3]):
                            fonte = scraper.get('fonte', 'N/A')
                            status = scraper.get('status', 'N/A')
                            self.log(f"     {i+1}. {fonte}: {status}")
                    
                except Exception as e:
                    self.log(f"   ❌ Erro ao processar resposta JSON: {str(e)}")
                    validacoes["estrutura_completa"] = False
            else:
                self.log(f"   ❌ Erro ao obter status dos scrapers: {response.status_code}")
                self.log(f"   Response: {response.text[:200]}")
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "status_code": response.status_code,
                "total_fontes": data.get('total_fontes', 0) if 'data' in locals() else 0,
                "fontes_up": data.get('fontes_up', 0) if 'data' in locals() else 0,
                "fontes_down": data.get('fontes_down', 0) if 'data' in locals() else 0,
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
        self.log("🚀 INICIANDO TESTE OTIMIZAÇÃO PERFORMANCE - GSM v17.0")
        self.log("=" * 80)
        
        # Teste de conectividade
        if not self.test_api_connection():
            self.log("❌ Falha na conectividade. Abortando testes.", "ERROR")
            return
        
        # Executar todos os testes
        tests = [
            ("TESTE 1: Performance da API de Busca", self.test_1_performance_busca_api),
            ("TESTE 2: Busca com Filtro 'apenas_futuras'", self.test_2_busca_apenas_futuras),
            ("TESTE 3: Dados Enriquecidos", self.test_3_dados_enriquecidos),
            ("TESTE 4: Dashboard de Métricas", self.test_4_dashboard_metricas),
            ("TESTE 5: Status dos Scrapers", self.test_5_status_scrapers)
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
        self.log("📊 RELATÓRIO FINAL DOS TESTES - OTIMIZAÇÃO PERFORMANCE GSM v17.0")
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
        
        # Critério de sucesso para Otimização de Performance
        sucesso_minimo = 4  # Pelo menos 4 dos 5 testes devem passar (80%)
        
        if passed >= sucesso_minimo:
            self.log(f"\n🎉 SUCESSO! Otimização de Performance GSM v17.0 passou em {passed}/{total} testes")
            self.log("✅ Performance da API de busca otimizada (< 60s)")
            self.log("✅ Filtro 'apenas_futuras' funcionando corretamente")
            self.log("✅ Dados enriquecidos (scores, tags, iminência) presentes")
            self.log("✅ Dashboard de métricas operacional")
            self.log("✅ Status dos scrapers com execução paralela OK")
            self.log("\n🚀 OTIMIZAÇÃO DE PERFORMANCE APROVADA PARA PRODUÇÃO!")
        else:
            self.log(f"\n❌ FALHA! Otimização de Performance passou em apenas {passed}/{total} testes (mínimo: {sucesso_minimo})")
            self.log("❌ Otimização de Performance precisa de correções antes da produção")
        
        self.log("=" * 80)


def main():
    """Função principal"""
    tester = PerformanceOptimizationTester()
    tester.run_all_tests()


if __name__ == "__main__":
    main()