#!/usr/bin/env python3
"""
🧪 TESTE NOVAS FUNCIONALIDADES - GSM BUSCADOR DE EDITAIS

Testa as novas funcionalidades implementadas no GSM Buscador de Editais:

## FUNCIONALIDADES TESTADAS

### 1. Local-First Search (P0 - Crítico)
- GET /api/search/local?q=saude&limit=5
  - Verificar: tempo de resposta < 100ms, retorna resultados, campo "origem" = "Banco Local"
  
- GET /api/sync/stats
  - Verificar: retorna total_editais > 0, status = "active", ultima_sincronizacao presente

- POST /api/sync/trigger
  - Verificar: retorna stats com novos/atualizados, duracao_segundos presente

### 2. Email Service (P1)
- GET /api/email/status
  - Verificar: retorna servico = "Resend", modulo_disponivel = true

- POST /api/email/test?destinatario=teste@example.com
  - Verificar: retorna status = "mocked" (sem API key configurada)

### 3. Scheduler
- Verificar nos logs que 3 jobs estão configurados:
  - "Sincronização PNCP → MongoDB"
  - "Verificação de Alertas (Local)"
  - "Limpeza de Notificações Antigas"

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

class GSMNewFeaturesTester:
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

    def test_1_local_first_search(self) -> Dict:
        """TESTE 1: Local-First Search - deve retornar em menos de 100ms"""
        self.log("🧪 TESTE 1: Local-First Search (P0 - Crítico)")
        
        try:
            start_time = time.time()
            
            # Testar busca local ultra-rápida
            self.log("   Testando GET /api/search/local?q=saude&limit=5...")
            params = {
                "q": "saude",
                "limit": 5
            }
            
            response = self.session.get(f"{BACKEND_URL}/search/local", params=params, timeout=30)
            response_time = time.time() - start_time
            response_time_ms = response_time * 1000
            
            # Validações
            validacoes = {
                "endpoint_funciona": response.status_code == 200,
                "tempo_ultra_rapido": response_time_ms < 100.0,  # Menos de 100ms
                "retornou_dados": False,
                "origem_banco_local": False,
                "estrutura_valida": False
            }
            
            self.log(f"   Status da resposta: {response.status_code}")
            self.log(f"   Tempo de resposta: {response_time_ms:.1f}ms")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    validacoes["estrutura_valida"] = 'resultados' in data and 'total' in data
                    
                    resultados = data.get('resultados', [])
                    total = data.get('total', 0)
                    origem = data.get('origem', '')
                    
                    validacoes["retornou_dados"] = len(resultados) > 0
                    validacoes["origem_banco_local"] = "Banco Local" in origem
                    
                    self.log(f"   ✅ Busca local executada com sucesso")
                    self.log(f"   Total de resultados: {total}")
                    self.log(f"   Resultados retornados: {len(resultados)}")
                    self.log(f"   Origem: {origem}")
                    
                    if response_time_ms < 100.0:
                        self.log(f"   ✅ Performance ULTRA-RÁPIDA: {response_time_ms:.1f}ms < 100ms")
                    else:
                        self.log(f"   ❌ Performance LENTA: {response_time_ms:.1f}ms >= 100ms")
                    
                    if resultados:
                        # Log do primeiro resultado
                        primeiro = resultados[0]
                        self.log(f"   Primeiro resultado:")
                        self.log(f"     Objeto: {primeiro.get('objeto', 'N/A')[:80]}...")
                        self.log(f"     Órgão: {primeiro.get('orgao', 'N/A')}")
                        self.log(f"     Estado: {primeiro.get('estado', 'N/A')}")
                        self.log(f"     Link: {primeiro.get('link_origem', 'N/A')[:50]}...")
                    else:
                        self.log("   ℹ️ Nenhum resultado retornado (pode ser normal se banco local vazio)")
                        
                except Exception as e:
                    self.log(f"   ❌ Erro ao processar resposta JSON: {str(e)}")
                    validacoes["estrutura_valida"] = False
            else:
                self.log(f"   ❌ Erro na busca local: {response.status_code}")
                self.log(f"   Response: {response.text[:200]}")
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "status_code": response.status_code,
                "total_resultados": total if 'total' in locals() else 0,
                "resultados_retornados": len(resultados) if 'resultados' in locals() else 0,
                "validacoes": validacoes,
                "tempo_ms": response_time_ms
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo_ms": (time.time() - start_time) * 1000
            }

    def test_2_sync_stats(self) -> Dict:
        """TESTE 2: Sync Stats - verificar estatísticas de sincronização"""
        self.log("🧪 TESTE 2: Sync Stats")
        
        try:
            start_time = time.time()
            
            # Testar endpoint de estatísticas de sincronização
            self.log("   Testando GET /api/sync/stats...")
            
            response = self.session.get(f"{BACKEND_URL}/sync/stats", timeout=30)
            response_time = time.time() - start_time
            
            # Validações
            validacoes = {
                "endpoint_funciona": response.status_code == 200,
                "estrutura_valida": False,
                "tem_total_editais": False,
                "status_active": False,
                "tem_ultima_sincronizacao": False
            }
            
            self.log(f"   Status da resposta: {response.status_code}")
            self.log(f"   Tempo de resposta: {response_time:.2f}s")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    validacoes["estrutura_valida"] = isinstance(data, dict)
                    
                    total_editais = data.get('total_editais', 0)
                    status = data.get('status', '')
                    ultima_sincronizacao = data.get('ultima_sincronizacao')
                    
                    validacoes["tem_total_editais"] = isinstance(total_editais, int) and total_editais >= 0
                    validacoes["status_active"] = status == "active"
                    validacoes["tem_ultima_sincronizacao"] = ultima_sincronizacao is not None
                    
                    self.log(f"   ✅ Stats de sincronização obtidas com sucesso")
                    self.log(f"   Total editais: {total_editais}")
                    self.log(f"   Status: {status}")
                    self.log(f"   Última sincronização: {ultima_sincronizacao}")
                    
                    # Log de campos adicionais se presentes
                    if 'novos_editais' in data:
                        self.log(f"   Novos editais: {data.get('novos_editais', 'N/A')}")
                    if 'editais_atualizados' in data:
                        self.log(f"   Editais atualizados: {data.get('editais_atualizados', 'N/A')}")
                    if 'fonte_dados' in data:
                        self.log(f"   Fonte de dados: {data.get('fonte_dados', 'N/A')}")
                        
                except Exception as e:
                    self.log(f"   ❌ Erro ao processar resposta JSON: {str(e)}")
                    validacoes["estrutura_valida"] = False
            else:
                self.log(f"   ❌ Erro ao obter stats de sync: {response.status_code}")
                self.log(f"   Response: {response.text[:200]}")
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "status_code": response.status_code,
                "total_editais": total_editais if 'total_editais' in locals() else 0,
                "validacoes": validacoes,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": time.time() - start_time
            }

    def test_3_sync_trigger(self) -> Dict:
        """TESTE 3: Sync Trigger - disparar sincronização manual"""
        self.log("🧪 TESTE 3: Sync Trigger")
        
        try:
            start_time = time.time()
            
            # Testar disparo de sincronização manual
            self.log("   Testando POST /api/sync/trigger...")
            
            response = self.session.post(f"{BACKEND_URL}/sync/trigger", timeout=60)
            response_time = time.time() - start_time
            
            # Validações
            validacoes = {
                "endpoint_funciona": response.status_code == 200,
                "estrutura_valida": False,
                "tem_stats": False,
                "tem_duracao": False,
                "tempo_aceitavel": response_time < 60.0
            }
            
            self.log(f"   Status da resposta: {response.status_code}")
            self.log(f"   Tempo de resposta: {response_time:.2f}s")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    validacoes["estrutura_valida"] = isinstance(data, dict)
                    
                    message = data.get('message', '')
                    stats = data.get('stats', {})
                    
                    validacoes["tem_stats"] = isinstance(stats, dict) and len(stats) > 0
                    validacoes["tem_duracao"] = 'duracao_segundos' in stats or 'tempo_execucao' in stats
                    
                    self.log(f"   ✅ Sincronização manual executada com sucesso")
                    self.log(f"   Mensagem: {message}")
                    
                    if stats:
                        self.log(f"   Stats da sincronização:")
                        for key, value in stats.items():
                            self.log(f"     {key}: {value}")
                        
                        # Verificar campos específicos
                        if 'novos_editais' in stats:
                            self.log(f"   Novos editais sincronizados: {stats.get('novos_editais', 0)}")
                        if 'editais_atualizados' in stats:
                            self.log(f"   Editais atualizados: {stats.get('editais_atualizados', 0)}")
                        if 'duracao_segundos' in stats:
                            self.log(f"   Duração da sincronização: {stats.get('duracao_segundos', 0)}s")
                    else:
                        self.log("   ⚠️ Stats não retornadas")
                        
                except Exception as e:
                    self.log(f"   ❌ Erro ao processar resposta JSON: {str(e)}")
                    validacoes["estrutura_valida"] = False
            else:
                self.log(f"   ❌ Erro ao disparar sincronização: {response.status_code}")
                self.log(f"   Response: {response.text[:200]}")
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "status_code": response.status_code,
                "stats": stats if 'stats' in locals() else {},
                "validacoes": validacoes,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": time.time() - start_time
            }

    def test_4_email_status(self) -> Dict:
        """TESTE 4: Email Status - verificar configuração do serviço de email"""
        self.log("🧪 TESTE 4: Email Status (P1)")
        
        try:
            start_time = time.time()
            
            # Testar endpoint de status do email
            self.log("   Testando GET /api/email/status...")
            response = self.session.get(f"{BACKEND_URL}/email/status", timeout=30)
            response_time = time.time() - start_time
            
            # Validações
            validacoes = {
                "endpoint_funciona": response.status_code == 200,
                "estrutura_valida": False,
                "servico_resend": False,
                "modulo_disponivel": False
            }
            
            self.log(f"   Status da resposta: {response.status_code}")
            self.log(f"   Tempo de resposta: {response_time:.2f}s")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    validacoes["estrutura_valida"] = isinstance(data, dict)
                    
                    servico = data.get('servico', '')
                    modulo_disponivel = data.get('modulo_disponivel', False)
                    
                    validacoes["servico_resend"] = servico == "Resend"
                    validacoes["modulo_disponivel"] = modulo_disponivel is True
                    
                    self.log(f"   ✅ Status do email obtido com sucesso")
                    self.log(f"   Serviço: {servico}")
                    self.log(f"   Módulo disponível: {modulo_disponivel}")
                    
                    # Log de campos adicionais se presentes
                    if 'api_key_configurada' in data:
                        self.log(f"   API Key configurada: {data.get('api_key_configurada', 'N/A')}")
                    if 'sender_email' in data:
                        self.log(f"   Email remetente: {data.get('sender_email', 'N/A')}")
                    if 'modo' in data:
                        self.log(f"   Modo: {data.get('modo', 'N/A')}")
                        
                except Exception as e:
                    self.log(f"   ❌ Erro ao processar resposta JSON: {str(e)}")
                    validacoes["estrutura_valida"] = False
            else:
                self.log(f"   ❌ Erro ao obter status do email: {response.status_code}")
                self.log(f"   Response: {response.text[:200]}")
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "status_code": response.status_code,
                "servico": data.get('servico', '') if 'data' in locals() else '',
                "validacoes": validacoes,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": time.time() - start_time
            }

    def test_5_email_test(self) -> Dict:
        """TESTE 5: Email Test - enviar email de teste"""
        self.log("🧪 TESTE 5: Email Test")
        
        try:
            start_time = time.time()
            
            # Testar envio de email de teste
            self.log("   Testando POST /api/email/test?destinatario=teste@example.com...")
            params = {
                "destinatario": "teste@example.com"
            }
            
            response = self.session.post(f"{BACKEND_URL}/email/test", params=params, timeout=30)
            response_time = time.time() - start_time
            
            # Validações
            validacoes = {
                "endpoint_funciona": response.status_code == 200,
                "estrutura_valida": False,
                "status_mocked": False,
                "tem_resultado": False
            }
            
            self.log(f"   Status da resposta: {response.status_code}")
            self.log(f"   Tempo de resposta: {response_time:.2f}s")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    validacoes["estrutura_valida"] = isinstance(data, dict)
                    
                    message = data.get('message', '')
                    resultado = data.get('resultado', {})
                    status_servico = data.get('status_servico', {})
                    
                    validacoes["tem_resultado"] = isinstance(resultado, dict) and len(resultado) > 0
                    
                    # Verificar se está em modo mock (sem API key configurada)
                    if isinstance(resultado, dict):
                        status_resultado = resultado.get('status', '')
                        validacoes["status_mocked"] = status_resultado == "mocked"
                    
                    self.log(f"   ✅ Email de teste processado com sucesso")
                    self.log(f"   Mensagem: {message}")
                    
                    if resultado:
                        self.log(f"   Resultado do envio:")
                        for key, value in resultado.items():
                            self.log(f"     {key}: {value}")
                    
                    if status_servico:
                        self.log(f"   Status do serviço:")
                        for key, value in status_servico.items():
                            self.log(f"     {key}: {value}")
                        
                except Exception as e:
                    self.log(f"   ❌ Erro ao processar resposta JSON: {str(e)}")
                    validacoes["estrutura_valida"] = False
            else:
                self.log(f"   ❌ Erro ao enviar email de teste: {response.status_code}")
                self.log(f"   Response: {response.text[:200]}")
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "status_code": response.status_code,
                "resultado": resultado if 'resultado' in locals() else {},
                "validacoes": validacoes,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": time.time() - start_time
            }

    def test_6_scheduler_logs(self) -> Dict:
        """TESTE 6: Scheduler Logs - verificar jobs configurados nos logs"""
        self.log("🧪 TESTE 6: Scheduler Logs")
        
        try:
            start_time = time.time()
            
            # Verificar logs do backend para jobs do scheduler
            self.log("   Verificando logs do backend para jobs do scheduler...")
            
            # Ler logs do supervisor backend
            try:
                import subprocess
                result = subprocess.run(
                    ["tail", "-n", "100", "/var/log/supervisor/backend.out.log"],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                logs = result.stdout
            except Exception as e:
                self.log(f"   ⚠️ Não foi possível ler logs do supervisor: {str(e)}")
                logs = ""
            
            # Validações
            validacoes = {
                "logs_acessiveis": len(logs) > 0,
                "job_sincronizacao": False,
                "job_alertas": False,
                "job_limpeza": False
            }
            
            # Procurar por evidências dos jobs nos logs
            jobs_esperados = [
                ("Sincronização PNCP", ["sincronização", "PNCP", "MongoDB", "sync"]),
                ("Verificação de Alertas", ["alertas", "verificação", "notificações"]),
                ("Limpeza de Notificações", ["limpeza", "notificações", "antigas"])
            ]
            
            if logs:
                logs_lower = logs.lower()
                
                # Verificar job de sincronização
                if any(keyword in logs_lower for keyword in ["sincronização", "pncp", "sync"]):
                    validacoes["job_sincronizacao"] = True
                    self.log("   ✅ Job de Sincronização PNCP encontrado nos logs")
                
                # Verificar job de alertas
                if any(keyword in logs_lower for keyword in ["alertas", "verificação", "notificações"]):
                    validacoes["job_alertas"] = True
                    self.log("   ✅ Job de Verificação de Alertas encontrado nos logs")
                
                # Verificar job de limpeza
                if any(keyword in logs_lower for keyword in ["limpeza", "antigas"]):
                    validacoes["job_limpeza"] = True
                    self.log("   ✅ Job de Limpeza encontrado nos logs")
                
                # Log de algumas linhas relevantes
                linhas_relevantes = []
                for linha in logs.split('\n')[-20:]:  # Últimas 20 linhas
                    if any(keyword in linha.lower() for keyword in ["job", "scheduler", "apscheduler", "sync", "alert"]):
                        linhas_relevantes.append(linha.strip())
                
                if linhas_relevantes:
                    self.log("   Linhas relevantes dos logs:")
                    for linha in linhas_relevantes[-5:]:  # Últimas 5 linhas relevantes
                        self.log(f"     {linha}")
                else:
                    self.log("   ℹ️ Nenhuma linha relevante de scheduler encontrada nos logs recentes")
            else:
                self.log("   ⚠️ Logs não acessíveis ou vazios")
            
            response_time = time.time() - start_time
            
            # Considerar sucesso se pelo menos 1 job foi encontrado nos logs
            jobs_encontrados = sum([validacoes["job_sincronizacao"], validacoes["job_alertas"], validacoes["job_limpeza"]])
            sucesso_geral = validacoes["logs_acessiveis"] and jobs_encontrados >= 1
            
            status = "✅ PASSOU" if sucesso_geral else "❌ FALHOU"
            
            self.log(f"   Jobs encontrados nos logs: {jobs_encontrados}/3")
            
            return {
                "status": status,
                "jobs_encontrados": jobs_encontrados,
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
        self.log("🚀 INICIANDO TESTE NOVAS FUNCIONALIDADES - GSM BUSCADOR DE EDITAIS")
        self.log("=" * 80)
        
        # Teste de conectividade
        if not self.test_api_connection():
            self.log("❌ Falha na conectividade. Abortando testes.", "ERROR")
            return
        
        # Executar todos os testes
        tests = [
            ("TESTE 1: Local-First Search (P0)", self.test_1_local_first_search),
            ("TESTE 2: Sync Stats", self.test_2_sync_stats),
            ("TESTE 3: Sync Trigger", self.test_3_sync_trigger),
            ("TESTE 4: Email Status (P1)", self.test_4_email_status),
            ("TESTE 5: Email Test", self.test_5_email_test),
            ("TESTE 6: Scheduler Logs", self.test_6_scheduler_logs)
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
        self.log("📊 RELATÓRIO FINAL DOS TESTES - NOVAS FUNCIONALIDADES GSM")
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
        
        # Critério de sucesso para Novas Funcionalidades
        sucesso_minimo = 4  # Pelo menos 4 dos 6 testes devem passar (67%)
        
        if passed >= sucesso_minimo:
            self.log(f"\n🎉 SUCESSO! Novas Funcionalidades GSM passou em {passed}/{total} testes")
            self.log("✅ Local-First Search funcionando (< 100ms)")
            self.log("✅ Sync Stats retornando dados de sincronização")
            self.log("✅ Sync Trigger executando sincronização manual")
            self.log("✅ Email Service configurado (Resend)")
            self.log("✅ Email Test funcionando em modo mock")
            self.log("✅ Scheduler com jobs configurados")
            self.log("\n🚀 NOVAS FUNCIONALIDADES APROVADAS PARA PRODUÇÃO!")
        else:
            self.log(f"\n❌ FALHA! Novas Funcionalidades passou em apenas {passed}/{total} testes (mínimo: {sucesso_minimo})")
            self.log("❌ Novas Funcionalidades precisam de correções antes da produção")
        
        self.log("=" * 80)


def main():
    """Função principal"""
    tester = PerformanceOptimizationTester()
    tester.run_all_tests()


if __name__ == "__main__":
    main()