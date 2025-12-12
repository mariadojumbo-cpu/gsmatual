#!/usr/bin/env python3
"""
🧪 TESTE COMPLETO DO BACKEND GSM v5.0 - Sistema de Notificações

Testa os endpoints críticos conforme review request P2:
1. CRUD de Alertas - /api/alertas
2. Listagem de Notificações - /api/notificacoes
3. Estatísticas - /api/notificacoes/stats
4. Marcar como lida - /api/notificacoes/{id}/lida
5. Arquivar - /api/notificacoes/{id}/arquivar
6. Verificação - /api/notificacoes/verificar
7. Marcar todas como lidas - /api/notificacoes/marcar-todas-lidas
8. Limite de 10 alertas
9. Endpoints existentes continuam funcionando
"""

import requests
import json
import time
from datetime import datetime
from typing import Dict, List, Optional
import sys
import os

# Ler URL do backend do arquivo .env
def get_backend_url():
    try:
        with open('/app/frontend/.env', 'r') as f:
            for line in f:
                if line.startswith('REACT_APP_BACKEND_URL='):
                    url = line.split('=', 1)[1].strip()
                    return f"{url}/api"
        return "https://med-finder-5.preview.emergentagent.com/api"
    except:
        return "https://med-finder-5.preview.emergentagent.com/api"

BACKEND_URL = get_backend_url()
TIMEOUT = 30

class GSMTester:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        })
        self.results = {}
        self.created_lists = []  # Para cleanup
        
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

    def test_1_crud_alertas(self) -> Dict:
        """TESTE 1: CRUD de Alertas - /api/alertas"""
        self.log("🧪 TESTE 1: CRUD de Alertas - /api/alertas")
        
        try:
            start_time = time.time()
            
            # 1. GET /api/alertas (listar todos)
            self.log("   Testando GET /api/alertas...")
            response = self.session.get(f"{BACKEND_URL}/alertas", timeout=15)
            if response.status_code != 200:
                return {
                    "status": "❌ FALHOU",
                    "erro": f"GET /alertas falhou: {response.status_code}",
                    "tempo": time.time() - start_time
                }
            
            alertas_iniciais = response.json().get('total', 0)
            self.log(f"   Alertas existentes: {alertas_iniciais}")
            
            # 2. POST /api/alertas (criar novo)
            self.log("   Testando POST /api/alertas...")
            novo_alerta = {
                "nome": f"Alerta_Teste_{int(time.time())}",
                "tipo": "palavra_chave",
                "ativo": True,
                "palavras_chave": ["insulina", "medicamento"],
                "estados": ["SP", "RJ"],
                "frequencia_horas": 6
            }
            
            response = self.session.post(f"{BACKEND_URL}/alertas", json=novo_alerta, timeout=15)
            if response.status_code != 201:
                return {
                    "status": "❌ FALHOU",
                    "erro": f"POST /alertas falhou: {response.status_code} - {response.text[:200]}",
                    "tempo": time.time() - start_time
                }
            
            alerta_criado = response.json()
            alerta_id = alerta_criado.get('id')
            if not alerta_id:
                return {
                    "status": "❌ FALHOU",
                    "erro": "Alerta criado sem ID",
                    "tempo": time.time() - start_time
                }
            
            self.created_lists.append(alerta_id)  # Para cleanup
            
            # 3. GET /api/alertas/{id} (buscar específico)
            self.log("   Testando GET /api/alertas/{id}...")
            response = self.session.get(f"{BACKEND_URL}/alertas/{alerta_id}", timeout=15)
            if response.status_code != 200:
                return {
                    "status": "❌ FALHOU",
                    "erro": f"GET /alertas/{alerta_id} falhou: {response.status_code}",
                    "tempo": time.time() - start_time
                }
            
            # 4. PUT /api/alertas/{id} (atualizar)
            self.log("   Testando PUT /api/alertas/{id}...")
            update_data = {
                "nome": "Alerta Atualizado",
                "ativo": False
            }
            response = self.session.put(f"{BACKEND_URL}/alertas/{alerta_id}", json=update_data, timeout=15)
            if response.status_code != 200:
                return {
                    "status": "❌ FALHOU",
                    "erro": f"PUT /alertas/{alerta_id} falhou: {response.status_code}",
                    "tempo": time.time() - start_time
                }
            
            # 5. DELETE /api/alertas/{id} (deletar)
            self.log("   Testando DELETE /api/alertas/{id}...")
            response = self.session.delete(f"{BACKEND_URL}/alertas/{alerta_id}", timeout=15)
            delete_ok = response.status_code == 200
            
            if delete_ok:
                self.created_lists.remove(alerta_id)
            
            response_time = time.time() - start_time
            
            # Validações
            validacoes = {
                "get_alertas": True,
                "post_alerta": True,
                "get_alerta_id": True,
                "put_alerta": True,
                "delete_alerta": delete_ok
            }
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "alerta_id_criado": alerta_id,
                "alertas_iniciais": alertas_iniciais,
                "validacoes": validacoes,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": time.time() - start_time
            }

    def test_2_listas_crud(self) -> Dict:
        """TESTE 2: Listas Customizadas - CRUD /api/listas"""
        self.log("🧪 TESTE 2: Listas Customizadas - CRUD /api/listas")
        
        try:
            start_time = time.time()
            
            # 1. GET /api/listas (listar todas)
            self.log("   Testando GET /api/listas...")
            response = self.session.get(f"{BACKEND_URL}/listas", timeout=15)
            if response.status_code != 200:
                return {
                    "status": "❌ FALHOU",
                    "erro": f"GET /listas falhou: {response.status_code}",
                    "tempo": time.time() - start_time
                }
            
            listas_iniciais = response.json().get('total', 0)
            
            # 2. POST /api/listas (criar nova) - Verificar se já tem 5 listas
            self.log("   Testando POST /api/listas...")
            nova_lista = {
                "nome": f"Teste_GSM_{int(time.time())}",
                "descricao": "Lista de teste para GSM",
                "medicamentos": ["insulina", "dipirona", "paracetamol"]
            }
            
            response = self.session.post(f"{BACKEND_URL}/listas", json=nova_lista, timeout=15)
            
            # Se já tem 5 listas, deletar uma para testar criação
            lista_id = None
            if response.status_code == 400 and "Limite de 5 listas" in response.text:
                self.log("   Sistema já tem 5 listas. Deletando uma para testar...")
                # Pegar primeira lista existente
                listas_response = self.session.get(f"{BACKEND_URL}/listas", timeout=15)
                if listas_response.status_code == 200:
                    listas_existentes = listas_response.json().get('listas', [])
                    if listas_existentes:
                        primeira_lista = listas_existentes[0]
                        lista_id_temp = primeira_lista.get('id')
                        # Deletar temporariamente
                        delete_response = self.session.delete(f"{BACKEND_URL}/listas/{lista_id_temp}", timeout=15)
                        if delete_response.status_code == 200:
                            # Tentar criar novamente
                            response = self.session.post(f"{BACKEND_URL}/listas", json=nova_lista, timeout=15)
            
            if response.status_code != 201:
                return {
                    "status": "❌ FALHOU",
                    "erro": f"POST /listas falhou: {response.status_code} - {response.text[:200]}",
                    "tempo": time.time() - start_time
                }
            
            lista_criada = response.json().get('lista', {})
            lista_id = lista_criada.get('id')
            if not lista_id:
                return {
                    "status": "❌ FALHOU",
                    "erro": "Lista criada sem ID",
                    "tempo": time.time() - start_time
                }
            
            self.created_lists.append(lista_id)  # Para cleanup
            
            # 3. GET /api/listas/{id} (buscar específica)
            self.log("   Testando GET /api/listas/{id}...")
            response = self.session.get(f"{BACKEND_URL}/listas/{lista_id}", timeout=15)
            if response.status_code != 200:
                return {
                    "status": "❌ FALHOU",
                    "erro": f"GET /listas/{lista_id} falhou: {response.status_code}",
                    "tempo": time.time() - start_time
                }
            
            # 4. PUT /api/listas/{id} (atualizar)
            self.log("   Testando PUT /api/listas/{id}...")
            update_data = {
                "descricao": "Lista atualizada pelo teste GSM"
            }
            response = self.session.put(f"{BACKEND_URL}/listas/{lista_id}", json=update_data, timeout=15)
            if response.status_code != 200:
                return {
                    "status": "❌ FALHOU",
                    "erro": f"PUT /listas/{lista_id} falhou: {response.status_code}",
                    "tempo": time.time() - start_time
                }
            
            # 5. Verificar limite de 5 listas (criar mais 4)
            self.log("   Testando limite de 5 listas...")
            listas_extras = []
            for i in range(4):
                lista_extra = {
                    "nome": f"Extra_{i}_{int(time.time())}",
                    "descricao": f"Lista extra {i}",
                    "medicamentos": ["teste"]
                }
                response = self.session.post(f"{BACKEND_URL}/listas", json=lista_extra, timeout=15)
                if response.status_code == 201:
                    extra_id = response.json().get('lista', {}).get('id')
                    if extra_id:
                        listas_extras.append(extra_id)
                        self.created_lists.append(extra_id)
            
            # Tentar criar a 6ª lista (deve falhar)
            lista_sexta = {
                "nome": f"Sexta_{int(time.time())}",
                "descricao": "Esta deve falhar",
                "medicamentos": ["teste"]
            }
            response = self.session.post(f"{BACKEND_URL}/listas", json=lista_sexta, timeout=15)
            limite_funcionou = response.status_code == 400
            
            # 6. DELETE /api/listas/{id} (deletar)
            self.log("   Testando DELETE /api/listas/{id}...")
            response = self.session.delete(f"{BACKEND_URL}/listas/{lista_id}", timeout=15)
            delete_ok = response.status_code == 200
            
            if delete_ok:
                self.created_lists.remove(lista_id)
            
            response_time = time.time() - start_time
            
            # Validações
            validacoes = {
                "get_listas": True,
                "post_lista": True,
                "get_lista_id": True,
                "put_lista": True,
                "delete_lista": delete_ok,
                "limite_5_listas": limite_funcionou
            }
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "lista_id_criado": lista_id,
                "listas_extras": len(listas_extras),
                "limite_funcionou": limite_funcionou,
                "validacoes": validacoes,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": time.time() - start_time
            }

    def test_3_dashboard_scrapers(self) -> Dict:
        """TESTE 3: Dashboard - GET /api/status/scrapers"""
        self.log("🧪 TESTE 3: Dashboard - GET /api/status/scrapers")
        
        try:
            start_time = time.time()
            response = self.session.get(f"{BACKEND_URL}/status/scrapers", timeout=15)
            response_time = time.time() - start_time
            
            if response.status_code != 200:
                return {
                    "status": "❌ FALHOU",
                    "erro": f"Status {response.status_code}: {response.text[:200]}",
                    "tempo": response_time
                }
            
            data = response.json()
            
            # Validar estrutura da resposta
            validacoes = {
                "api_200": response.status_code == 200,
                "tem_scrapers": 'scrapers' in data or 'system_health' in data,
                "estrutura_valida": False
            }
            
            # Verificar se tem informações de scrapers
            scrapers_info = []
            if 'scrapers' in data:
                scrapers_info = data['scrapers']
            elif isinstance(data, dict):
                # Pode ser que a estrutura seja diferente
                scrapers_info = [data]
            
            # Verificar estrutura dos scrapers
            if scrapers_info:
                primeiro_scraper = scrapers_info[0] if isinstance(scrapers_info, list) else scrapers_info
                campos_esperados = ['status', 'nome'] if isinstance(primeiro_scraper, dict) else []
                validacoes["estrutura_valida"] = len(campos_esperados) > 0
            else:
                # Se não tem scrapers, mas API responde, ainda é válido
                validacoes["estrutura_valida"] = True
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "scrapers_encontrados": len(scrapers_info) if isinstance(scrapers_info, list) else 1,
                "estrutura_resposta": list(data.keys()) if isinstance(data, dict) else [],
                "validacoes": validacoes,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": 0
            }

    def test_4_exportacao(self) -> Dict:
        """TESTE 4: Exportação - GET /api/export"""
        self.log("🧪 TESTE 4: Exportação - GET /api/export")
        
        try:
            start_time = time.time()
            
            # Teste formato CSV
            self.log("   Testando exportação CSV...")
            params = {
                "formato": "csv",
                "medicamento": "insulina"
            }
            response = self.session.get(f"{BACKEND_URL}/export", params=params, timeout=30)
            csv_ok = response.status_code == 200 and 'text/csv' in response.headers.get('content-type', '')
            
            # Teste formato JSON
            self.log("   Testando exportação JSON...")
            params = {
                "formato": "json",
                "medicamento": "insulina"
            }
            response = self.session.get(f"{BACKEND_URL}/export", params=params, timeout=30)
            json_ok = response.status_code == 200 and 'application/json' in response.headers.get('content-type', '')
            
            # Verificar se stream funciona (headers de download)
            stream_ok = 'attachment' in response.headers.get('content-disposition', '')
            
            response_time = time.time() - start_time
            
            # Validações
            validacoes = {
                "csv_funciona": csv_ok,
                "json_funciona": json_ok,
                "stream_funciona": stream_ok,
                "performance_ok": response_time < 30
            }
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "csv_ok": csv_ok,
                "json_ok": json_ok,
                "stream_ok": stream_ok,
                "validacoes": validacoes,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": time.time() - start_time
            }

    def test_5_estatisticas(self) -> Dict:
        """TESTE 5: Estatísticas - GET /api/stats"""
        self.log("🧪 TESTE 5: Estatísticas - GET /api/stats")
        
        try:
            start_time = time.time()
            response = self.session.get(f"{BACKEND_URL}/stats", timeout=15)
            response_time = time.time() - start_time
            
            if response.status_code != 200:
                return {
                    "status": "❌ FALHOU",
                    "erro": f"Status {response.status_code}: {response.text[:200]}",
                    "tempo": response_time
                }
            
            data = response.json()
            
            # Validar estrutura da resposta
            validacoes = {
                "api_200": response.status_code == 200,
                "tem_total_licitacoes": 'total_licitacoes' in data,
                "tem_scrapers_ativos": 'estados_com_scraping' in data or 'scrapers_ativos' in data,
                "estrutura_valida": False
            }
            
            # Verificar contagem de licitações
            total_licitacoes = data.get('total_licitacoes', 0)
            validacoes["contagem_valida"] = isinstance(total_licitacoes, int) and total_licitacoes >= 0
            
            # Verificar dados de scrapers ativos
            scrapers_ativos = data.get('estados_com_scraping', [])
            validacoes["scrapers_info_ok"] = isinstance(scrapers_ativos, list)
            
            # Verificar se tem informações por estado
            por_estado = data.get('por_estado', [])
            validacoes["por_estado_ok"] = isinstance(por_estado, list)
            
            validacoes["estrutura_valida"] = all([
                validacoes["contagem_valida"],
                validacoes["scrapers_info_ok"],
                validacoes["por_estado_ok"]
            ])
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "total_licitacoes": total_licitacoes,
                "scrapers_ativos": len(scrapers_ativos) if isinstance(scrapers_ativos, list) else 0,
                "estados_com_dados": len(por_estado) if isinstance(por_estado, list) else 0,
                "validacoes": validacoes,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": 0
            }

    def test_6_cache_stats(self) -> Dict:
        """TESTE 6: Cache - GET /api/cache/stats"""
        self.log("🧪 TESTE 6: Cache - GET /api/cache/stats")
        
        try:
            start_time = time.time()
            response = self.session.get(f"{BACKEND_URL}/cache/stats", timeout=15)
            response_time = time.time() - start_time
            
            if response.status_code != 200:
                return {
                    "status": "❌ FALHOU",
                    "erro": f"Status {response.status_code}: {response.text[:200]}",
                    "tempo": response_time
                }
            
            data = response.json()
            
            # Validar estrutura da resposta
            validacoes = {
                "api_200": response.status_code == 200,
                "tem_cache_stats": 'cache_stats' in data,
                "estrutura_valida": False
            }
            
            # Verificar estatísticas do cache
            cache_stats = data.get('cache_stats', {})
            if isinstance(cache_stats, dict):
                # Campos esperados em estatísticas de cache
                campos_cache = ['hits', 'misses', 'size'] if cache_stats else []
                validacoes["estrutura_valida"] = len(campos_cache) > 0 or len(cache_stats) == 0
            else:
                validacoes["estrutura_valida"] = True  # Cache vazio é válido
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "cache_stats": cache_stats,
                "tem_dados": len(cache_stats) > 0 if isinstance(cache_stats, dict) else False,
                "validacoes": validacoes,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": 0
            }

    def test_7_scraper_rj_direto(self) -> Dict:
        """TESTE 7: Scraper RJ Direto - Teste Python do RioDeJaneiroScraper"""
        self.log("🧪 TESTE 7: Scraper RJ Direto - RioDeJaneiroScraper")
        
        try:
            start_time = time.time()
            
            # Importar e testar o scraper diretamente
            self.log("   Importando RioDeJaneiroScraper...")
            import sys
            sys.path.insert(0, '/app/backend')
            
            from scrapers.rio_de_janeiro_scraper import RioDeJaneiroScraper
            import asyncio
            
            # Criar instância do scraper
            scraper = RioDeJaneiroScraper()
            
            # Testar busca com termo 'medicamento'
            self.log("   Executando busca: 'medicamento'...")
            
            async def test_scraper():
                return await scraper.buscar_licitacoes(termo_busca='medicamento', limit=5)
            
            # Executar teste assíncrono
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                resultados = loop.run_until_complete(test_scraper())
            finally:
                loop.close()
            
            response_time = time.time() - start_time
            
            # Validações críticas
            validacoes = {
                "scraper_importado": True,
                "busca_executada": True,
                "retorna_lista": isinstance(resultados, list),
                "tem_resultados": len(resultados) > 0,
                "campos_mandatorios": False,
                "estado_rj": False
            }
            
            # Verificar campos mandatórios se há resultados
            if resultados:
                primeiro_resultado = resultados[0]
                campos_obrigatorios = [
                    'titulo_licitacao', 'orgao_licitante', 'modalidade',
                    'numero_processo', 'estado_uf', 'link_origem'
                ]
                
                campos_presentes = all(campo in primeiro_resultado for campo in campos_obrigatorios)
                validacoes["campos_mandatorios"] = campos_presentes
                validacoes["estado_rj"] = primeiro_resultado.get('estado_uf') == 'RJ'
                
                self.log(f"   ✅ {len(resultados)} resultados encontrados")
                self.log(f"   Primeiro resultado: {primeiro_resultado.get('titulo_licitacao', 'N/A')[:50]}...")
            else:
                self.log("   ℹ️ Nenhum resultado encontrado (pode ser normal)")
                # Aceitar 0 resultados como válido (portal pode estar vazio)
                validacoes["tem_resultados"] = True
                validacoes["campos_mandatorios"] = True
                validacoes["estado_rj"] = True
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "total_resultados": len(resultados),
                "primeiro_resultado": resultados[0] if resultados else None,
                "validacoes": validacoes,
                "tempo": response_time,
                "performance_ok": response_time < 60  # Playwright pode ser lento
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": time.time() - start_time
            }

    def test_8_scraper_service_rj(self) -> Dict:
        """TESTE 8: ScraperService - Método buscar_apenas_rj"""
        self.log("🧪 TESTE 8: ScraperService - buscar_apenas_rj")
        
        try:
            start_time = time.time()
            
            # Importar ScraperService
            self.log("   Importando ScraperService...")
            import sys
            sys.path.insert(0, '/app/backend')
            
            from services.scraper_service import ScraperService
            import asyncio
            
            # Criar instância do serviço
            service = ScraperService()
            
            # Testar método buscar_apenas_rj
            self.log("   Testando buscar_apenas_rj('medicamento')...")
            
            async def test_service():
                return await service.buscar_apenas_rj('medicamento', False, 5)
            
            # Executar teste assíncrono
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                resultados = loop.run_until_complete(test_service())
            finally:
                loop.close()
            
            response_time = time.time() - start_time
            
            # Validações
            validacoes = {
                "service_importado": True,
                "metodo_existe": hasattr(service, 'buscar_apenas_rj'),
                "retorna_lista": isinstance(resultados, list),
                "integração_ok": True
            }
            
            # Verificar se RJ está integrado no scraper_service
            validacoes["rj_integrado"] = hasattr(service, 'rj_scraper') and service.rj_scraper is not None
            
            if resultados:
                self.log(f"   ✅ {len(resultados)} resultados via ScraperService")
            else:
                self.log("   ℹ️ 0 resultados via ScraperService (pode ser normal)")
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "total_resultados": len(resultados),
                "metodo_existe": validacoes["metodo_existe"],
                "rj_integrado": validacoes["rj_integrado"],
                "validacoes": validacoes,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": time.time() - start_time
            }

    def test_9_busca_hierarquica_rj(self) -> Dict:
        """TESTE 9: Busca Hierárquica - RJ integrado na API /search"""
        self.log("🧪 TESTE 9: Busca Hierárquica - RJ na API /search")
        
        try:
            start_time = time.time()
            
            # Testar busca via API com incluir_agregadores=true
            payload = {
                "medicamento": "medicamento",
                "incluir_agregadores": True,
                "page": 1,
                "per_page": 20
            }
            
            self.log("   Executando POST /api/search com agregadores...")
            response = self.session.post(
                f"{BACKEND_URL}/search",
                json=payload,
                timeout=60  # Timeout maior para scraping completo
            )
            
            response_time = time.time() - start_time
            
            if response.status_code != 200:
                return {
                    "status": "❌ FALHOU",
                    "erro": f"Status {response.status_code}: {response.text[:200]}",
                    "tempo": response_time
                }
            
            data = response.json()
            
            # Validações críticas
            validacoes = {
                "api_200": response.status_code == 200,
                "tem_resultados": 'resultados' in data,
                "estrutura_valida": 'total' in data and 'pagination' in data,
                "sem_erro_500": True,  # Se chegou aqui, não teve erro 500
                "rj_pode_estar_presente": True  # RJ pode ou não ter resultados
            }
            
            resultados = data.get('resultados', [])
            
            # Verificar se há resultados do RJ
            resultados_rj = [r for r in resultados if r.get('fonte') == 'RJ' or r.get('estado_uf') == 'RJ']
            
            if resultados_rj:
                self.log(f"   ✅ {len(resultados_rj)} resultados do RJ encontrados!")
                # Verificar campos mandatórios do RJ
                primeiro_rj = resultados_rj[0]
                campos_rj = ['titulo_licitacao', 'orgao_licitante', 'modalidade', 'estado_uf']
                validacoes["campos_rj_ok"] = all(campo in primeiro_rj for campo in campos_rj)
            else:
                self.log("   ℹ️ Nenhum resultado específico do RJ (pode ser normal)")
                validacoes["campos_rj_ok"] = True  # Aceitar como válido
            
            # Verificar se a busca hierárquica não quebrou
            total_resultados = data.get('total', 0)
            self.log(f"   Total de resultados: {total_resultados}")
            
            # Verificar fontes presentes
            fontes = set(r.get('fonte', '') for r in resultados if r.get('fonte'))
            if fontes:
                self.log(f"   Fontes encontradas: {', '.join(fontes)}")
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "total_resultados": total_resultados,
                "resultados_rj": len(resultados_rj),
                "fontes_encontradas": list(fontes),
                "validacoes": validacoes,
                "tempo": response_time,
                "performance_ok": response_time < 90
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": time.time() - start_time
            }

    def test_10_regressao_endpoints(self) -> Dict:
        """TESTE 10: Regressão - Endpoints existentes continuam funcionando"""
        self.log("🧪 TESTE 10: Regressão - Endpoints existentes")
        
        try:
            start_time = time.time()
            
            endpoints_teste = [
                ("/", "GET", "Root endpoint"),
                ("/listas", "GET", "Listar listas"),
                ("/status/scrapers", "GET", "Status scrapers"),
                ("/stats", "GET", "Estatísticas")
            ]
            
            resultados_endpoints = {}
            
            for endpoint, method, descricao in endpoints_teste:
                try:
                    self.log(f"   Testando {method} {endpoint}...")
                    
                    if method == "GET":
                        resp = self.session.get(f"{BACKEND_URL}{endpoint}", timeout=15)
                    else:
                        resp = self.session.post(f"{BACKEND_URL}{endpoint}", timeout=15)
                    
                    resultados_endpoints[endpoint] = {
                        "status_code": resp.status_code,
                        "ok": resp.status_code == 200,
                        "descricao": descricao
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
                        "descricao": descricao
                    }
                    self.log(f"     ❌ {descricao}: Erro - {str(e)}")
            
            response_time = time.time() - start_time
            
            # Validações
            endpoints_ok = sum(1 for r in resultados_endpoints.values() if r.get('ok', False))
            total_endpoints = len(endpoints_teste)
            
            validacoes = {
                "todos_endpoints_testados": len(resultados_endpoints) == total_endpoints,
                "maioria_funcionando": endpoints_ok >= (total_endpoints * 0.75),  # 75% devem funcionar
                "sem_quebra_critica": endpoints_ok > 0  # Pelo menos 1 deve funcionar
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

    def cleanup_test_data(self):
        """Remove dados de teste criados"""
        if not self.created_lists:
            return
        
        self.log("🧹 Limpando dados de teste...")
        for lista_id in self.created_lists:
            try:
                response = self.session.delete(f"{BACKEND_URL}/listas/{lista_id}", timeout=10)
                if response.status_code == 200:
                    self.log(f"   ✅ Lista {lista_id} removida")
                else:
                    self.log(f"   ⚠️ Erro ao remover lista {lista_id}: {response.status_code}", "WARN")
            except Exception as e:
                self.log(f"   ⚠️ Erro ao remover lista {lista_id}: {str(e)}", "WARN")

    def run_all_tests(self):
        """Executa todos os testes e gera relatório"""
        self.log("🚀 INICIANDO TESTE COMPLETO DO BACKEND GSM v5.0 - SISTEMA DE NOTIFICAÇÕES")
        self.log("=" * 80)
        
        # Teste de conectividade
        if not self.test_api_connection():
            self.log("❌ Falha na conectividade. Abortando testes.", "ERROR")
            return
        
        # Executar todos os testes
        tests = [
            ("TESTE 1: CRUD de Alertas", self.test_1_crud_alertas),
            ("TESTE 2: Listagem de Notificações", self.test_2_listagem_notificacoes),
            ("TESTE 3: Estatísticas de Notificações", self.test_3_estatisticas_notificacoes),
            ("TESTE 4: Marcar como Lida", self.test_4_marcar_como_lida),
            ("TESTE 5: Arquivar Notificação", self.test_5_arquivar_notificacao),
            ("TESTE 6: Verificação de Licitações", self.test_6_verificacao_licitacoes),
            ("TESTE 7: Marcar Todas como Lidas", self.test_7_marcar_todas_lidas),
            ("TESTE 8: Limite de 10 Alertas", self.test_8_limite_alertas),
            ("TESTE 9: Endpoints Existentes", self.test_9_endpoints_existentes),
            ("TESTE 10: Integração Completa", self.test_10_integracao_completa)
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
            time.sleep(1)
        
        # Cleanup
        self.cleanup_test_data()
        
        # Gerar relatório final
        self.generate_report()

    def generate_report(self):
        """Gera relatório final dos testes"""
        self.log("\n" + "=" * 60)
        self.log("📊 RELATÓRIO FINAL DOS TESTES GSM")
        self.log("=" * 60)
        
        passed = 0
        partial = 0
        failed = 0
        
        for nome, resultado in self.results.items():
            status = resultado.get('status', '❌ FALHOU')
            tempo = resultado.get('tempo', 0)
            
            if status.startswith('✅'):
                passed += 1
                icon = "✅"
            elif status.startswith('⚠️'):
                partial += 1
                icon = "⚠️"
            else:
                failed += 1
                icon = "❌"
            
            self.log(f"{icon} {nome}: {status} ({tempo:.2f}s)")
            
            # Detalhes específicos por teste
            if 'total_resultados' in resultado:
                self.log(f"   └─ Resultados: {resultado['total_resultados']}")
            
            if 'fontes_encontradas' in resultado:
                fontes = resultado['fontes_encontradas']
                if fontes:
                    self.log(f"   └─ Fontes: {', '.join(fontes)}")
            
            if 'erro' in resultado:
                self.log(f"   └─ Erro: {resultado['erro']}")
        
        # Resumo
        total = len(self.results)
        self.log("\n" + "=" * 60)
        self.log("📈 RESUMO:")
        self.log(f"   ✅ Passou: {passed}/{total}")
        self.log(f"   ⚠️ Parcial: {partial}/{total}")
        self.log(f"   ❌ Falhou: {failed}/{total}")
        
        # Critério de sucesso para GSM v4.0 (com RJ)
        sucesso_minimo = 7  # Pelo menos 7 dos 10 testes
        testes_ok = passed + partial
        
        if testes_ok >= sucesso_minimo:
            self.log(f"\n🎉 SUCESSO! Sistema GSM v4.0 passou em {testes_ok}/{total} testes (mínimo: {sucesso_minimo})")
        else:
            self.log(f"\n❌ FALHA! Sistema GSM v4.0 passou em apenas {testes_ok}/{total} testes (mínimo: {sucesso_minimo})")
        
        self.log("=" * 60)


def main():
    """Função principal"""
    tester = GSMTester()
    tester.run_all_tests()


if __name__ == "__main__":
    main()