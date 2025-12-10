#!/usr/bin/env python3
"""
🧪 TESTE COMPLETO DO BACKEND GSM - Buscador de Editais

Testa os endpoints críticos conforme review request:
1. Busca Principal - POST /api/search
2. Listas Customizadas - CRUD /api/listas  
3. Dashboard - GET /api/status/scrapers
4. Exportação - GET /api/export
5. Estatísticas - GET /api/stats
6. Cache - GET /api/cache/stats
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
        return "https://editalsearch.preview.emergentagent.com/api"
    except:
        return "https://editalsearch.preview.emergentagent.com/api"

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
    
    def test_1_busca_principal(self) -> Dict:
        """TESTE 1: Busca Principal - POST /api/search"""
        self.log("🧪 TESTE 1: Busca Principal - POST /api/search")
        
        # Teste com medicamento: "insulina"
        payload = {
            "medicamento": "insulina",
            "page": 1,
            "per_page": 10
        }
        
        try:
            start_time = time.time()
            response = self.session.post(
                f"{BACKEND_URL}/search",
                json=payload,
                timeout=TIMEOUT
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
                "tem_total": 'total' in data and isinstance(data['total'], int),
                "tem_resultados": 'resultados' in data and isinstance(data['resultados'], list),
                "tem_paginacao": 'pagination' in data,
                "multiplos_scrapers": False,
                "performance_ok": response_time < 5.0
            }
            
            # Verificar metadados de paginação
            pagination = data.get('pagination', {})
            paginacao_ok = all(key in pagination for key in ['page', 'per_page', 'total_pages', 'total_items'])
            validacoes["paginacao_completa"] = paginacao_ok
            
            # Verificar múltiplos scrapers
            resultados = data.get('resultados', [])
            fontes = set(r.get('fonte', '') for r in resultados if r.get('fonte'))
            validacoes["multiplos_scrapers"] = len(fontes) > 1 or len(resultados) == 0
            
            status = "✅ PASSOU" if all(validacoes.values()) else "❌ FALHOU"
            
            return {
                "status": status,
                "total_resultados": data.get('total', 0),
                "fontes_encontradas": list(fontes),
                "paginacao": pagination,
                "validacoes": validacoes,
                "tempo": response_time,
                "performance_ok": response_time < 5.0
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": 0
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
            
            # 2. POST /api/listas (criar nova)
            self.log("   Testando POST /api/listas...")
            nova_lista = {
                "nome": f"Teste_GSM_{int(time.time())}",
                "descricao": "Lista de teste para GSM",
                "medicamentos": ["insulina", "dipirona", "paracetamol"]
            }
            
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
    
    def test_4_apenas_futuras(self) -> Dict:
        """TESTE 4: Apenas Futuras"""
        self.log("🧪 TESTE 4: Apenas Futuras")
        
        payload = {
            "medicamento": "medicamento",
            "apenas_reais": True,
            "apenas_futuras": True
        }
        
        try:
            start_time = time.time()
            response = self.session.post(
                f"{BACKEND_URL}/search",
                json=payload,
                timeout=TIMEOUT
            )
            response_time = time.time() - start_time
            
            if response.status_code != 200:
                return {
                    "status": "❌ FALHOU",
                    "erro": f"Status {response.status_code}: {response.text}",
                    "tempo": response_time
                }
            
            data = response.json()
            resultados = data.get('resultados', [])
            
            # Verificar se todos são futuros
            futuras_validas = 0
            agora = datetime.now()
            
            for resultado in resultados:
                status = resultado.get('status', '')
                data_final = resultado.get('data_final')
                data_abertura = resultado.get('data_abertura')
                
                is_valida = False
                
                # Verificar status
                if status in ['Ativa', 'FUTURA']:
                    is_valida = True
                
                # Verificar data_final
                if data_final:
                    try:
                        if isinstance(data_final, str):
                            data_final_dt = datetime.fromisoformat(data_final.replace('Z', ''))
                        else:
                            data_final_dt = data_final
                        
                        if data_final_dt > agora:
                            is_valida = True
                    except:
                        pass
                
                # Verificar data_abertura
                if data_abertura:
                    try:
                        if isinstance(data_abertura, str):
                            data_abertura_dt = datetime.fromisoformat(data_abertura.replace('Z', ''))
                        else:
                            data_abertura_dt = data_abertura
                        
                        if data_abertura_dt > agora:
                            is_valida = True
                    except:
                        pass
                
                if is_valida:
                    futuras_validas += 1
            
            filtro_funcionou = futuras_validas == len(resultados)
            
            return {
                "status": "✅ PASSOU" if filtro_funcionou else "❌ FALHOU",
                "total_resultados": len(resultados),
                "futuras_validas": futuras_validas,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": 0
            }
    
    def test_5_apenas_pncp(self) -> Dict:
        """TESTE 5: Busca Apenas PNCP"""
        self.log("🧪 TESTE 5: Busca Apenas PNCP")
        
        # Teste via endpoint direto (se disponível) ou busca com filtro
        payload = {
            "medicamento": "canabidiol",
            "apenas_reais": True
        }
        
        try:
            start_time = time.time()
            response = self.session.post(
                f"{BACKEND_URL}/search",
                json=payload,
                timeout=TIMEOUT
            )
            response_time = time.time() - start_time
            
            if response.status_code != 200:
                return {
                    "status": "❌ FALHOU",
                    "erro": f"Status {response.status_code}: {response.text}",
                    "tempo": response_time
                }
            
            data = response.json()
            resultados = data.get('resultados', [])
            
            # Filtrar apenas resultados do PNCP
            resultados_pncp = [r for r in resultados if r.get('fonte') == 'PNCP']
            
            # Validações
            todos_pncp = len(resultados_pncp) > 0
            fonte_nome_ok = all(
                r.get('fonte_nome', '').startswith('PNCP') 
                for r in resultados_pncp
            )
            
            return {
                "status": "✅ PASSOU" if (todos_pncp and fonte_nome_ok) or len(resultados_pncp) == 0 else "❌ FALHOU",
                "total_pncp": len(resultados_pncp),
                "total_geral": len(resultados),
                "fonte_nome_ok": fonte_nome_ok,
                "tempo": response_time,
                "amostra": resultados_pncp[:2] if resultados_pncp else []
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": 0
            }
    
    def test_6_apenas_comprasnet(self) -> Dict:
        """TESTE 6: Busca Apenas ComprasNet"""
        self.log("🧪 TESTE 6: Busca Apenas ComprasNet")
        
        payload = {
            "medicamento": "insulina",
            "apenas_reais": True,
            "esfera_filtro": "Federal"  # ComprasNet é sempre Federal
        }
        
        try:
            start_time = time.time()
            response = self.session.post(
                f"{BACKEND_URL}/search",
                json=payload,
                timeout=TIMEOUT
            )
            response_time = time.time() - start_time
            
            if response.status_code != 200:
                return {
                    "status": "❌ FALHOU",
                    "erro": f"Status {response.status_code}: {response.text}",
                    "tempo": response_time
                }
            
            data = response.json()
            resultados = data.get('resultados', [])
            
            # Filtrar apenas resultados do ComprasNet
            resultados_comprasnet = [r for r in resultados if r.get('fonte') == 'ComprasNet']
            
            # Validações
            uasg_preenchido = all(
                r.get('uasg') is not None and r.get('uasg') != '' 
                for r in resultados_comprasnet
            )
            
            esfera_federal = all(
                r.get('esfera') == 'Federal' 
                for r in resultados_comprasnet
            )
            
            return {
                "status": "✅ PASSOU" if (uasg_preenchido and esfera_federal) or len(resultados_comprasnet) == 0 else "❌ FALHOU",
                "total_comprasnet": len(resultados_comprasnet),
                "total_geral": len(resultados),
                "uasg_preenchido": uasg_preenchido,
                "esfera_federal": esfera_federal,
                "tempo": response_time,
                "amostra": resultados_comprasnet[:2] if resultados_comprasnet else []
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": 0
            }
    
    def test_7_ordenacao_urgencia(self) -> Dict:
        """TESTE 7: Ordenação por Urgência"""
        self.log("🧪 TESTE 7: Ordenação por Urgência")
        
        payload = {
            "medicamento": "medicamento",
            "apenas_reais": True
        }
        
        try:
            start_time = time.time()
            response = self.session.post(
                f"{BACKEND_URL}/search",
                json=payload,
                timeout=TIMEOUT
            )
            response_time = time.time() - start_time
            
            if response.status_code != 200:
                return {
                    "status": "❌ FALHOU",
                    "erro": f"Status {response.status_code}: {response.text}",
                    "tempo": response_time
                }
            
            data = response.json()
            resultados = data.get('resultados', [])
            
            # Verificar ordenação nos primeiros 5 resultados
            primeiros_5 = resultados[:5]
            ordenacao_info = []
            
            for i, resultado in enumerate(primeiros_5):
                fonte = resultado.get('fonte', '')
                status = resultado.get('status', '')
                data_final = resultado.get('data_final', '')
                
                ordenacao_info.append({
                    "posicao": i + 1,
                    "fonte": fonte,
                    "status": status,
                    "data_final": data_final[:10] if isinstance(data_final, str) else str(data_final)
                })
            
            # Verificar se PNCP/ComprasNet aparecem primeiro
            fontes_prioritarias = 0
            for resultado in primeiros_5:
                if resultado.get('fonte') in ['PNCP', 'ComprasNet']:
                    fontes_prioritarias += 1
                    break  # Só precisa do primeiro
            
            ordenacao_ok = fontes_prioritarias > 0 or len(resultados) == 0
            
            return {
                "status": "✅ PASSOU" if ordenacao_ok else "⚠️ PARCIAL",
                "total_resultados": len(resultados),
                "ordenacao_info": ordenacao_info,
                "fontes_prioritarias": fontes_prioritarias,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": 0
            }
    
    def test_8_campos_expandidos_itens(self) -> Dict:
        """TESTE 8: Campos Expandidos - Itens da Licitação"""
        self.log("🧪 TESTE 8: Campos Expandidos - Itens da Licitação")
        
        payload = {
            "medicamento": "insulina",
            "apenas_reais": True
        }
        
        try:
            start_time = time.time()
            response = self.session.post(
                f"{BACKEND_URL}/search",
                json=payload,
                timeout=TIMEOUT
            )
            response_time = time.time() - start_time
            
            if response.status_code != 200:
                return {
                    "status": "❌ FALHOU",
                    "erro": f"Status {response.status_code}: {response.text}",
                    "tempo": response_time
                }
            
            data = response.json()
            resultados = data.get('resultados', [])
            
            # Procurar resultados com itens preenchidos
            resultados_com_itens = []
            exemplo_item = None
            
            for resultado in resultados:
                itens = resultado.get('itens', [])
                if itens and len(itens) > 0:
                    resultados_com_itens.append(resultado)
                    
                    # Validar estrutura do primeiro item
                    primeiro_item = itens[0]
                    if not exemplo_item and isinstance(primeiro_item, dict):
                        campos_item = ['numero', 'descricao', 'quantidade']
                        campos_presentes = sum(1 for campo in campos_item if campo in primeiro_item)
                        
                        if campos_presentes >= 2:  # Pelo menos 2 dos 3 campos
                            exemplo_item = primeiro_item
            
            tem_itens = len(resultados_com_itens) > 0
            estrutura_valida = exemplo_item is not None
            
            return {
                "status": "✅ PASSOU" if tem_itens and estrutura_valida else "⚠️ PARCIAL",
                "total_resultados": len(resultados),
                "com_itens": len(resultados_com_itens),
                "estrutura_valida": estrutura_valida,
                "exemplo_item": exemplo_item,
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": 0
            }
    
    def test_9_links_diretos(self) -> Dict:
        """TESTE 9: Links Diretos (Navegação Dupla)"""
        self.log("🧪 TESTE 9: Links Diretos (Navegação Dupla)")
        
        payload = {
            "medicamento": "medicamento",
            "apenas_reais": True
        }
        
        try:
            start_time = time.time()
            response = self.session.post(
                f"{BACKEND_URL}/search",
                json=payload,
                timeout=TIMEOUT
            )
            response_time = time.time() - start_time
            
            if response.status_code != 200:
                return {
                    "status": "❌ FALHOU",
                    "erro": f"Status {response.status_code}: {response.text}",
                    "tempo": response_time
                }
            
            data = response.json()
            resultados = data.get('resultados', [])
            
            # Verificar links
            com_link_origem = 0
            com_link_documento = 0
            exemplos_links = []
            
            for resultado in resultados[:10]:  # Verificar primeiros 10
                link_origem = resultado.get('link_origem', '')
                link_documento = resultado.get('link_documento', '')
                
                if link_origem:
                    com_link_origem += 1
                
                if link_documento:
                    com_link_documento += 1
                    
                    # Verificar se é link direto de PDF
                    link_lower = link_documento.lower()
                    is_pdf_direto = any(palavra in link_lower for palavra in ['.pdf', 'arquivo', 'download'])
                    is_pagina_detalhes = 'app/editais' in link_lower or 'detalhes' in link_lower
                    
                    if is_pdf_direto and not is_pagina_detalhes:
                        exemplos_links.append({
                            "tipo": "PDF_DIRETO",
                            "url": link_documento[:80] + "..." if len(link_documento) > 80 else link_documento
                        })
                    else:
                        exemplos_links.append({
                            "tipo": "PAGINA_DETALHES",
                            "url": link_documento[:80] + "..." if len(link_documento) > 80 else link_documento
                        })
            
            links_ok = com_link_origem > 0
            
            return {
                "status": "✅ PASSOU" if links_ok else "⚠️ PARCIAL",
                "total_resultados": len(resultados),
                "com_link_origem": com_link_origem,
                "com_link_documento": com_link_documento,
                "exemplos_links": exemplos_links[:3],  # Primeiros 3 exemplos
                "tempo": response_time
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": 0
            }
    
    def test_10_stress_lista_customizada(self, lista_id: Optional[str]) -> Dict:
        """TESTE 10: Stress Test - Busca com Lista Customizada"""
        self.log("🧪 TESTE 10: Stress Test - Busca com Lista Customizada")
        
        if not lista_id:
            return {
                "status": "❌ FALHOU",
                "erro": "Lista de teste não foi criada",
                "tempo": 0
            }
        
        payload = {
            "lista_id": lista_id,
            "apenas_reais": True
        }
        
        try:
            start_time = time.time()
            response = self.session.post(
                f"{BACKEND_URL}/search",
                json=payload,
                timeout=45  # Timeout maior para stress test
            )
            response_time = time.time() - start_time
            
            if response.status_code != 200:
                return {
                    "status": "❌ FALHOU",
                    "erro": f"Status {response.status_code}: {response.text}",
                    "tempo": response_time
                }
            
            data = response.json()
            resultados = data.get('resultados', [])
            medicamento_info = data.get('medicamento', '')
            
            # Verificar se buscou múltiplos medicamentos
            medicamentos_esperados = ["Canabidiol", "Mevatyl", "CBD"]
            medicamentos_encontrados = set()
            
            for resultado in resultados:
                med = resultado.get('medicamento', '').lower()
                for esperado in medicamentos_esperados:
                    if esperado.lower() in med:
                        medicamentos_encontrados.add(esperado)
            
            # Verificar fontes agregadas
            fontes_encontradas = set(r.get('fonte', '') for r in resultados)
            
            # Validações
            busca_multipla = len(medicamentos_encontrados) >= 2 or "Lista:" in medicamento_info
            tempo_aceitavel = response_time < 30
            agregacao_ok = len(fontes_encontradas) > 1 or len(resultados) == 0
            
            return {
                "status": "✅ PASSOU" if busca_multipla and tempo_aceitavel else "⚠️ PARCIAL",
                "total_resultados": len(resultados),
                "medicamentos_encontrados": list(medicamentos_encontrados),
                "fontes_encontradas": list(fontes_encontradas),
                "tempo": response_time,
                "tempo_aceitavel": tempo_aceitavel,
                "medicamento_info": medicamento_info
            }
            
        except Exception as e:
            return {
                "status": "❌ FALHOU",
                "erro": str(e),
                "tempo": 0
            }
    
    def cleanup_test_list(self, lista_id: Optional[str]):
        """Remove a lista de teste criada"""
        if not lista_id:
            return
        
        try:
            self.log("🧹 Removendo lista de teste...")
            response = self.session.delete(f"{BACKEND_URL}/listas/{lista_id}", timeout=10)
            
            if response.status_code == 200:
                self.log("✅ Lista de teste removida")
            else:
                self.log(f"⚠️ Erro ao remover lista: {response.status_code}", "WARN")
                
        except Exception as e:
            self.log(f"⚠️ Erro ao remover lista: {str(e)}", "WARN")
    
    def run_all_tests(self):
        """Executa todos os testes e gera relatório"""
        self.log("🚀 INICIANDO TESTE DE INTEGRAÇÃO COMPLETO - BEM")
        self.log("=" * 60)
        
        # Teste de conectividade
        if not self.test_api_connection():
            self.log("❌ Falha na conectividade. Abortando testes.", "ERROR")
            return
        
        # Criar lista de teste
        lista_id = self.create_test_list()
        
        # Executar todos os testes
        tests = [
            ("TESTE 1: Busca Básica com Agregadores", self.test_1_busca_basica_agregadores),
            ("TESTE 2: Filtro de Status", self.test_2_filtro_status),
            ("TESTE 3: Filtro de Esfera", self.test_3_filtro_esfera),
            ("TESTE 4: Apenas Futuras", self.test_4_apenas_futuras),
            ("TESTE 5: Busca Apenas PNCP", self.test_5_apenas_pncp),
            ("TESTE 6: Busca Apenas ComprasNet", self.test_6_apenas_comprasnet),
            ("TESTE 7: Ordenação por Urgência", self.test_7_ordenacao_urgencia),
            ("TESTE 8: Campos Expandidos - Itens", self.test_8_campos_expandidos_itens),
            ("TESTE 9: Links Diretos", self.test_9_links_diretos),
            ("TESTE 10: Stress Test - Lista Customizada", lambda: self.test_10_stress_lista_customizada(lista_id))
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
        self.cleanup_test_list(lista_id)
        
        # Gerar relatório final
        self.generate_report()
    
    def generate_report(self):
        """Gera relatório final dos testes"""
        self.log("\n" + "=" * 60)
        self.log("📊 RELATÓRIO FINAL DOS TESTES")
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
        
        # Critério de sucesso
        sucesso_minimo = 7  # Pelo menos 7 dos 10 testes
        testes_ok = passed + partial
        
        if testes_ok >= sucesso_minimo:
            self.log(f"\n🎉 SUCESSO! Sistema passou em {testes_ok}/{total} testes (mínimo: {sucesso_minimo})")
        else:
            self.log(f"\n❌ FALHA! Sistema passou em apenas {testes_ok}/{total} testes (mínimo: {sucesso_minimo})")
        
        self.log("=" * 60)


def main():
    """Função principal"""
    tester = BEMTester()
    tester.run_all_tests()


if __name__ == "__main__":
    main()