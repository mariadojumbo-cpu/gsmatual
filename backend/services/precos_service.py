"""
Preços Service - GSM Buscador de Editais v43.0

Serviço para consulta de preços históricos do PNCP (24 meses).

Funcionalidades:
- Integração com API PNCP de itens homologados
- Agregação: Menor, Maior, Média
- Cache MongoDB com validade de 15 dias
- Dashboard de inteligência de preços

Endpoint PNCP: https://pncp.gov.br/api/consulta/v1/contratacoes/item
"""

import os
import logging
import httpx
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import statistics
import re

logger = logging.getLogger(__name__)

# Configuração PNCP
PNCP_BASE_URL = "https://pncp.gov.br/api/consulta/v1"
PNCP_ITENS_URL = f"{PNCP_BASE_URL}/contratacoes/itens"
CACHE_VALIDADE_DIAS = 15


@dataclass
class PrecoItem:
    """Item de preço individual"""
    orgao: str
    uf: str
    municipio: str
    descricao: str
    quantidade: float
    unidade: str
    valor_unitario: float
    valor_total: float
    data_homologacao: str
    modalidade: str
    numero_processo: str
    fonte: str = "PNCP"


@dataclass 
class ResumoPrecos:
    """Resumo agregado de preços"""
    termo_pesquisado: str
    total_registros: int
    preco_minimo: float
    preco_maximo: float
    preco_medio: float
    preco_mediana: float
    desvio_padrao: float
    data_mais_antiga: str
    data_mais_recente: str
    itens: List[PrecoItem]


class PrecosService:
    """
    Serviço de consulta de preços históricos.
    
    Integra com PNCP e mantém cache local no MongoDB.
    """
    
    def __init__(self, db):
        self.db = db
        self.cache_collection = db.precos_cache
        self.http_client = None
    
    async def _get_http_client(self):
        """Retorna cliente HTTP reutilizável"""
        if self.http_client is None:
            self.http_client = httpx.AsyncClient(timeout=60.0)
        return self.http_client
    
    async def buscar_precos(
        self, 
        termo: str, 
        uf: str = None,
        limit: int = 100,
        use_cache: bool = True
    ) -> ResumoPrecos:
        """
        Busca preços históricos para um termo.
        
        Args:
            termo: Termo de busca (medicamento, produto)
            uf: Filtrar por estado (opcional)
            limit: Limite de resultados
            use_cache: Usar cache MongoDB
            
        Returns:
            ResumoPrecos com agregações e itens
        """
        termo_normalizado = termo.strip().lower()
        cache_key = f"{termo_normalizado}_{uf or 'BR'}"
        
        # 1. Verificar cache
        if use_cache:
            cached = await self._buscar_cache(cache_key)
            if cached:
                logger.info(f"📦 [PREÇOS] Cache hit para: {termo}")
                return cached
        
        logger.info(f"🔍 [PREÇOS] Buscando preços PNCP para: {termo}")
        
        # 2. Buscar na API PNCP
        itens_pncp = await self._buscar_pncp(termo, uf, limit)
        
        # 3. Buscar também no MongoDB local (editais já salvos)
        itens_local = await self._buscar_local(termo, uf, limit)
        
        # 4. Combinar resultados
        todos_itens = itens_pncp + itens_local
        
        # 5. Remover duplicatas por hash
        itens_unicos = self._remover_duplicatas(todos_itens)
        
        # 6. Calcular agregações
        resumo = self._calcular_agregacoes(termo, itens_unicos)
        
        # 7. Salvar no cache
        if use_cache and resumo.total_registros > 0:
            await self._salvar_cache(cache_key, resumo)
        
        return resumo
    
    async def _buscar_cache(self, cache_key: str) -> Optional[ResumoPrecos]:
        """Busca resultado em cache se ainda válido"""
        try:
            cached = await self.cache_collection.find_one(
                {'cache_key': cache_key},
                {'_id': 0}
            )
            
            if not cached:
                return None
            
            # Verificar validade (15 dias)
            criado_em = cached.get('criado_em')
            if criado_em:
                if isinstance(criado_em, str):
                    criado_em = datetime.fromisoformat(criado_em.replace('Z', '+00:00'))
                
                validade = criado_em + timedelta(days=CACHE_VALIDADE_DIAS)
                if datetime.now(timezone.utc) > validade:
                    logger.info(f"⏰ [PREÇOS] Cache expirado para: {cache_key}")
                    return None
            
            # Reconstruir objeto
            dados = cached.get('dados', {})
            itens = [PrecoItem(**it) for it in dados.get('itens', [])]
            
            return ResumoPrecos(
                termo_pesquisado=dados.get('termo_pesquisado', ''),
                total_registros=dados.get('total_registros', 0),
                preco_minimo=dados.get('preco_minimo', 0),
                preco_maximo=dados.get('preco_maximo', 0),
                preco_medio=dados.get('preco_medio', 0),
                preco_mediana=dados.get('preco_mediana', 0),
                desvio_padrao=dados.get('desvio_padrao', 0),
                data_mais_antiga=dados.get('data_mais_antiga', ''),
                data_mais_recente=dados.get('data_mais_recente', ''),
                itens=itens
            )
            
        except Exception as e:
            logger.error(f"❌ [PREÇOS] Erro ao buscar cache: {str(e)}")
            return None
    
    async def _salvar_cache(self, cache_key: str, resumo: ResumoPrecos):
        """Salva resultado no cache"""
        try:
            dados = {
                'termo_pesquisado': resumo.termo_pesquisado,
                'total_registros': resumo.total_registros,
                'preco_minimo': resumo.preco_minimo,
                'preco_maximo': resumo.preco_maximo,
                'preco_medio': resumo.preco_medio,
                'preco_mediana': resumo.preco_mediana,
                'desvio_padrao': resumo.desvio_padrao,
                'data_mais_antiga': resumo.data_mais_antiga,
                'data_mais_recente': resumo.data_mais_recente,
                'itens': [
                    {
                        'orgao': it.orgao,
                        'uf': it.uf,
                        'municipio': it.municipio,
                        'descricao': it.descricao,
                        'quantidade': it.quantidade,
                        'unidade': it.unidade,
                        'valor_unitario': it.valor_unitario,
                        'valor_total': it.valor_total,
                        'data_homologacao': it.data_homologacao,
                        'modalidade': it.modalidade,
                        'numero_processo': it.numero_processo,
                        'fonte': it.fonte
                    }
                    for it in resumo.itens[:100]  # Limitar itens no cache
                ]
            }
            
            await self.cache_collection.update_one(
                {'cache_key': cache_key},
                {
                    '$set': {
                        'cache_key': cache_key,
                        'dados': dados,
                        'criado_em': datetime.now(timezone.utc).isoformat()
                    }
                },
                upsert=True
            )
            
            logger.info(f"💾 [PREÇOS] Cache salvo para: {cache_key}")
            
        except Exception as e:
            logger.error(f"❌ [PREÇOS] Erro ao salvar cache: {str(e)}")
    
    async def _buscar_pncp(
        self, 
        termo: str, 
        uf: str = None, 
        limit: int = 100
    ) -> List[PrecoItem]:
        """
        Busca itens homologados na API PNCP.
        
        Endpoint: /contratacoes/itens
        Filtros: descrição, data publicação (24 meses)
        """
        itens = []
        
        try:
            client = await self._get_http_client()
            
            # Data limite: 24 meses atrás
            data_inicio = (datetime.now() - timedelta(days=730)).strftime('%Y%m%d')
            data_fim = datetime.now().strftime('%Y%m%d')
            
            # Parâmetros da API PNCP
            params = {
                'dataInicial': data_inicio,
                'dataFinal': data_fim,
                'descricao': termo,
                'pagina': 1,
                'tamanhoPagina': min(limit, 500)
            }
            
            if uf:
                params['uf'] = uf.upper()
            
            # Tentar endpoint de itens
            # Nota: A API PNCP pode ter diferentes endpoints dependendo da versão
            endpoints_tentativa = [
                f"{PNCP_BASE_URL}/contratacoes/publicacao",
                f"{PNCP_BASE_URL}/contratos",
                "https://pncp.gov.br/api/search"
            ]
            
            response = None
            for endpoint in endpoints_tentativa:
                try:
                    logger.info(f"🌐 [PREÇOS] Tentando endpoint: {endpoint}")
                    response = await client.get(endpoint, params=params)
                    
                    if response.status_code == 200:
                        break
                except Exception as e:
                    logger.warning(f"⚠️ [PREÇOS] Falha em {endpoint}: {str(e)}")
                    continue
            
            if response and response.status_code == 200:
                data = response.json()
                
                # Processar resposta (estrutura pode variar)
                registros = data if isinstance(data, list) else data.get('data', data.get('registros', []))
                
                for reg in registros[:limit]:
                    try:
                        # Extrair dados do item
                        item = PrecoItem(
                            orgao=reg.get('nomeOrgao', reg.get('orgao', {}).get('razaoSocial', 'N/A')),
                            uf=reg.get('uf', reg.get('orgao', {}).get('uf', '')),
                            municipio=reg.get('municipio', ''),
                            descricao=reg.get('descricao', reg.get('objetoCompra', '')),
                            quantidade=float(reg.get('quantidade', 0)),
                            unidade=reg.get('unidadeMedida', 'UN'),
                            valor_unitario=float(reg.get('valorUnitario', reg.get('valorUnitarioEstimado', 0))),
                            valor_total=float(reg.get('valorTotal', reg.get('valorTotalEstimado', 0))),
                            data_homologacao=reg.get('dataHomologacao', reg.get('dataResultado', reg.get('dataPublicacaoPncp', ''))),
                            modalidade=reg.get('modalidadeNome', reg.get('modalidade', 'Pregão')),
                            numero_processo=reg.get('numeroCompra', reg.get('numeroProcesso', '')),
                            fonte='PNCP'
                        )
                        
                        # Validar valor
                        if item.valor_unitario > 0:
                            itens.append(item)
                            
                    except Exception as e:
                        logger.debug(f"⚠️ [PREÇOS] Erro ao processar registro: {str(e)}")
                        continue
                
                logger.info(f"✅ [PREÇOS] PNCP retornou {len(itens)} itens válidos")
                
            else:
                logger.warning(f"⚠️ [PREÇOS] PNCP retornou status {response.status_code if response else 'N/A'}")
                
        except Exception as e:
            logger.error(f"❌ [PREÇOS] Erro ao buscar PNCP: {str(e)}")
        
        return itens
    
    async def _buscar_local(
        self, 
        termo: str, 
        uf: str = None, 
        limit: int = 100
    ) -> List[PrecoItem]:
        """
        Busca itens usando a mesma lógica do busca_service_v2.
        
        Como os editais locais não têm valores de preço armazenados,
        vamos buscar na API PNCP via o serviço de busca existente.
        """
        itens = []
        
        try:
            from services.busca_service_v2 import get_busca_service_v2
            
            busca_service = get_busca_service_v2(self.db)
            
            # Usar o mesmo serviço de busca - CORREÇÃO: termo_busca ao invés de termos
            resultado = await busca_service.buscar(
                termo_busca=termo,
                estados=[uf] if uf else None,
                municipio=None,
                limit=limit,
                incluir_historico=True,  # Buscar histórico para preços
                periodo_dias=730,  # 24 meses
                incluir_ativas=True,
                incluir_futuras=True,
                incluir_encerradas=True  # Incluir todas para ter preços históricos
            )
            
            # Extrair resultados do dicionário retornado
            resultados = resultado.get('resultados', [])
            
            logger.info(f"📊 [PREÇOS] Busca multi-fonte retornou {len(resultados)} resultados")
            
            for edital in resultados:
                # Processar itens do edital
                itens_edital = edital.get('itens_correspondentes', []) or edital.get('itens', [])
                
                # Se tem itens, usar eles
                if itens_edital:
                    for it in itens_edital:
                        try:
                            descricao = it.get('descricao', '') or it.get('nome', '') or ''
                            
                            valor_unitario = float(it.get('valor_unitario', 0) or 0)
                            valor_total = float(it.get('valor_total', 0) or 0)
                            
                            if valor_unitario <= 0 and valor_total > 0:
                                qtd = float(it.get('quantidade', 1) or 1)
                                valor_unitario = valor_total / qtd if qtd > 0 else valor_total
                            
                            if valor_unitario <= 0:
                                continue
                            
                            item = PrecoItem(
                                orgao=edital.get('orgao', 'N/A'),
                                uf=edital.get('uf', ''),
                                municipio=edital.get('municipio', ''),
                                descricao=descricao[:200] if descricao else edital.get('objeto', '')[:200],
                                quantidade=float(it.get('quantidade', 1) or 1),
                                unidade=it.get('unidade', 'UN'),
                                valor_unitario=valor_unitario,
                                valor_total=valor_total if valor_total > 0 else valor_unitario,
                                data_homologacao=edital.get('data_publicacao', '') or edital.get('data_abertura', ''),
                                modalidade=edital.get('modalidade', 'Pregão'),
                                numero_processo=edital.get('numero_processo', ''),
                                fonte=edital.get('fonte', 'LOCAL')
                            )
                            
                            itens.append(item)
                            
                        except Exception as e:
                            continue
                else:
                    # Usar valor total do edital se disponível
                    try:
                        valor = float(edital.get('valor_total', 0) or 0)
                        if valor <= 0:
                            continue
                        
                        item = PrecoItem(
                            orgao=edital.get('orgao', 'N/A'),
                            uf=edital.get('uf', ''),
                            municipio=edital.get('municipio', ''),
                            descricao=edital.get('objeto', '')[:200] or edital.get('medicamento', '')[:200],
                            quantidade=1,
                            unidade='UN',
                            valor_unitario=valor,
                            valor_total=valor,
                            data_homologacao=edital.get('data_publicacao', '') or edital.get('data_abertura', ''),
                            modalidade=edital.get('modalidade', 'Pregão'),
                            numero_processo=edital.get('numero_processo', ''),
                            fonte=edital.get('fonte', 'LOCAL')
                        )
                        
                        itens.append(item)
                        
                    except Exception as e:
                        continue
                
                if len(itens) >= limit:
                    break
            
            logger.info(f"✅ [PREÇOS] Extraídos {len(itens)} itens com preços")
            
        except Exception as e:
            logger.error(f"❌ [PREÇOS] Erro ao buscar local: {str(e)}")
            import traceback
            traceback.print_exc()
        
        return itens[:limit]
    
    def _remover_duplicatas(self, itens: List[PrecoItem]) -> List[PrecoItem]:
        """Remove itens duplicados por hash"""
        vistos = set()
        unicos = []
        
        for item in itens:
            # Gerar hash baseado em campos únicos
            hash_key = f"{item.numero_processo}_{item.descricao[:50]}_{item.valor_unitario}"
            
            if hash_key not in vistos:
                vistos.add(hash_key)
                unicos.append(item)
        
        return unicos
    
    def _calcular_agregacoes(self, termo: str, itens: List[PrecoItem]) -> ResumoPrecos:
        """Calcula estatísticas agregadas dos preços"""
        if not itens:
            return ResumoPrecos(
                termo_pesquisado=termo,
                total_registros=0,
                preco_minimo=0,
                preco_maximo=0,
                preco_medio=0,
                preco_mediana=0,
                desvio_padrao=0,
                data_mais_antiga='',
                data_mais_recente='',
                itens=[]
            )
        
        # Extrair valores
        valores = [it.valor_unitario for it in itens if it.valor_unitario > 0]
        
        if not valores:
            valores = [0]
        
        # Calcular estatísticas
        preco_minimo = min(valores)
        preco_maximo = max(valores)
        preco_medio = statistics.mean(valores)
        preco_mediana = statistics.median(valores)
        desvio_padrao = statistics.stdev(valores) if len(valores) > 1 else 0
        
        # Datas
        datas = [it.data_homologacao for it in itens if it.data_homologacao]
        datas_validas = sorted([d for d in datas if d])
        
        return ResumoPrecos(
            termo_pesquisado=termo,
            total_registros=len(itens),
            preco_minimo=round(preco_minimo, 4),
            preco_maximo=round(preco_maximo, 4),
            preco_medio=round(preco_medio, 4),
            preco_mediana=round(preco_mediana, 4),
            desvio_padrao=round(desvio_padrao, 4),
            data_mais_antiga=datas_validas[0] if datas_validas else '',
            data_mais_recente=datas_validas[-1] if datas_validas else '',
            itens=sorted(itens, key=lambda x: x.valor_unitario)  # Ordenar por preço
        )


# Singleton
_precos_service = None

def get_precos_service(db) -> PrecosService:
    global _precos_service
    if _precos_service is None:
        _precos_service = PrecosService(db)
    return _precos_service
