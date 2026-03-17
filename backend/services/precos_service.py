"""
Preços Service - GSM Buscador de Editais v44.0

Serviço para consulta de preços históricos do PNCP (24 meses).

Funcionalidades:
- Integração com API PNCP de itens homologados
- Agregação: Menor, Maior, Média
- Cache MongoDB com validade de 15 dias
- Dashboard de inteligência de preços
- Filtragem por relevância (sinônimos de medicamentos)
- Agrupamento por apresentação (dosagem/mg)

Endpoint PNCP: https://pncp.gov.br/api/consulta/v1/contratacoes/item
"""

import os
import logging
import httpx
import unicodedata
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Tuple, Set
from dataclasses import dataclass, field
import statistics
import re

logger = logging.getLogger(__name__)

# Configuração PNCP
PNCP_BASE_URL = "https://pncp.gov.br/api/consulta/v1"
PNCP_ITENS_URL = f"{PNCP_BASE_URL}/contratacoes/itens"
CACHE_VALIDADE_DIAS = 15

# Importar mapeamento de sinônimos da busca
from services.busca_service_v2 import EXPANSAO_TERMOS_SAUDE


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


@dataclass
class ApresentacaoPrecos:
    """Grupo de preços por apresentação (dosagem)"""
    apresentacao: str  # ex: "DENOSUMABE 60MG", "DENOSUMABE 120MG"
    total_registros: int
    preco_minimo: float
    preco_maximo: float
    preco_medio: float
    preco_mediana: float
    itens: List[PrecoItem]


class PrecosService:
    """
    Serviço de consulta de preços históricos.
    
    Integra com PNCP e mantém cache local no MongoDB.
    v44: Filtragem por relevância + agrupamento por apresentação.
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
    
    def _normalizar_texto(self, texto: str) -> str:
        """Remove acentos, tags HTML e converte para minúsculo"""
        if not texto:
            return ""
        # Remover tags HTML
        texto = re.sub(r'<[^>]+>', ' ', texto)
        texto = re.sub(r'&[a-z]+;', ' ', texto)
        texto = unicodedata.normalize('NFKD', texto)
        texto = ''.join(c for c in texto if not unicodedata.combining(c))
        return texto.lower().strip()
    
    def _expandir_termos(self, termo: str) -> Set[str]:
        """Expande termo usando sinônimos do domínio saúde"""
        termos = set()
        termo_norm = self._normalizar_texto(termo)
        termos.add(termo_norm)
        
        # Buscar cada palavra do termo
        palavras = termo_norm.split()
        for palavra in palavras:
            termos.add(palavra)
        
        # Buscar sinônimos
        for chave, expansoes in EXPANSAO_TERMOS_SAUDE.items():
            chave_norm = self._normalizar_texto(chave)
            if chave_norm in termo_norm or termo_norm in chave_norm:
                termos.add(chave_norm)
                for exp in expansoes:
                    termos.add(self._normalizar_texto(exp))
        
        # Buscar também se o termo está nas expansões
        for chave, expansoes in EXPANSAO_TERMOS_SAUDE.items():
            for exp in expansoes:
                if self._normalizar_texto(exp) in termo_norm or termo_norm in self._normalizar_texto(exp):
                    termos.add(self._normalizar_texto(chave))
                    for e in expansoes:
                        termos.add(self._normalizar_texto(e))
        
        # Remover termos muito genéricos
        termos.discard('')
        logger.info(f"[PREÇOS] Termos expandidos para '{termo}': {termos}")
        return termos
    
    def _item_relevante(self, descricao: str, termos_expandidos: Set[str]) -> bool:
        """Verifica se a descrição do item é relevante para os termos buscados"""
        desc_norm = self._normalizar_texto(descricao)
        if not desc_norm:
            return False
        
        for termo in termos_expandidos:
            if len(termo) >= 3 and termo in desc_norm:
                return True
        return False
    
    def _extrair_apresentacao(self, descricao: str) -> str:
        """
        Extrai a apresentação (dosagem/concentração) da descrição.
        Ex: "DENOSUMABE 60MG 1ML" → "60MG"
            "DENOSUMABE 120MG" → "120MG"
            "HEPARINA SÓDICA 5000UI/ML" → "5000UI/ML"
        """
        desc_norm = self._normalizar_texto(descricao)
        
        # Padrões de dosagem comuns
        padroes = [
            r'(\d+[\.,]?\d*\s*mg/ml)',     # 20mg/ml
            r'(\d+[\.,]?\d*\s*ui/ml)',      # 5000ui/ml
            r'(\d+[\.,]?\d*\s*mcg/ml)',     # 100mcg/ml
            r'(\d+[\.,]?\d*\s*mg)',          # 60mg
            r'(\d+[\.,]?\d*\s*ml)',          # 1ml
            r'(\d+[\.,]?\d*\s*ui)',          # 5000ui
            r'(\d+[\.,]?\d*\s*mcg)',         # 120mcg
            r'(\d+[\.,]?\d*\s*g\b)',         # 5g
        ]
        
        encontrados = []
        for padrao in padroes:
            matches = re.findall(padrao, desc_norm)
            for m in matches:
                val = re.sub(r'\s+', '', m).upper()
                if val not in encontrados:
                    encontrados.append(val)
        
        if encontrados:
            return ' '.join(encontrados[:2])  # Max 2 componentes (ex: "60MG 1ML")
        return "SEM DOSAGEM"
    
    def _identificar_principio_ativo(self, descricao: str, termos_expandidos: Set[str]) -> str:
        """Identifica o princípio ativo do item a partir da descrição"""
        desc_norm = self._normalizar_texto(descricao)
        
        # Verificar qual sinônimo aparece na descrição
        for termo in termos_expandidos:
            if len(termo) >= 4 and termo in desc_norm:
                return termo.upper()
        
        # Fallback: primeira palavra significativa
        palavras = desc_norm.split()
        for p in palavras:
            if len(p) >= 4:
                return p.upper()
        return "OUTROS"
    
    def agrupar_por_apresentacao(self, itens: List[PrecoItem], termos_expandidos: Set[str]) -> List[ApresentacaoPrecos]:
        """Agrupa itens por apresentação (dosagem) e calcula estatísticas"""
        grupos = {}
        
        for item in itens:
            principio = self._identificar_principio_ativo(item.descricao, termos_expandidos)
            dosagem = self._extrair_apresentacao(item.descricao)
            chave = f"{principio} {dosagem}"
            
            if chave not in grupos:
                grupos[chave] = []
            grupos[chave].append(item)
        
        apresentacoes = []
        for nome, itens_grupo in sorted(grupos.items()):
            valores = [it.valor_unitario for it in itens_grupo if it.valor_unitario > 0]
            if not valores:
                continue
            
            apresentacoes.append(ApresentacaoPrecos(
                apresentacao=nome,
                total_registros=len(itens_grupo),
                preco_minimo=round(min(valores), 2),
                preco_maximo=round(max(valores), 2),
                preco_medio=round(statistics.mean(valores), 2),
                preco_mediana=round(statistics.median(valores), 2),
                itens=sorted(itens_grupo, key=lambda x: x.valor_unitario)
            ))
        
        return apresentacoes
    
    async def buscar_precos(
        self, 
        termo: str, 
        uf: str = None,
        limit: int = 100,
        use_cache: bool = True
    ) -> Tuple[ResumoPrecos, List[ApresentacaoPrecos]]:
        """
        Busca preços históricos para um termo.
        
        v44: Agora retorna também agrupamento por apresentação.
        """
        termo_normalizado = termo.strip().lower()
        cache_key = f"{termo_normalizado}_{uf or 'BR'}"
        
        # Expandir termos com sinônimos
        termos_expandidos = self._expandir_termos(termo)
        
        logger.info(f"[PRECOS] Buscando precos PNCP para: {termo} | Sinonimos: {termos_expandidos}")
        
        # 1. Buscar na API PNCP com TODOS os sinônimos
        itens_pncp = await self._buscar_pncp_multi(termos_expandidos, uf, limit)
        
        # 2. Buscar também no MongoDB local
        itens_local = await self._buscar_local(termo, uf, limit)
        
        # 3. Filtrar resultados locais por relevância
        itens_local_filtrados = [
            it for it in itens_local
            if self._item_relevante(it.descricao, termos_expandidos)
        ]
        
        logger.info(f"[PRECOS] Local: {len(itens_local)} total → {len(itens_local_filtrados)} relevantes")
        
        # 4. Combinar resultados
        todos_itens = itens_pncp + itens_local_filtrados
        
        # 5. Remover duplicatas
        itens_unicos = self._remover_duplicatas(todos_itens)
        
        # 6. Calcular agregações gerais
        resumo = self._calcular_agregacoes(termo, itens_unicos)
        
        # 7. Agrupar por apresentação
        apresentacoes = self.agrupar_por_apresentacao(itens_unicos, termos_expandidos)
        
        logger.info(f"[PRECOS] Total: {resumo.total_registros} itens em {len(apresentacoes)} apresentacoes")
        
        return resumo, apresentacoes
    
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
    
    async def _buscar_pncp_multi(
        self,
        termos_expandidos: Set[str],
        uf: str = None,
        limit: int = 100
    ) -> List[PrecoItem]:
        """
        Busca itens no PNCP usando múltiplos termos (sinônimos).
        Filtra resultados por relevância.
        """
        itens_totais = []
        termos_buscados = set()
        
        # Priorizar termos mais específicos (mais longos primeiro)
        termos_ordenados = sorted(termos_expandidos, key=len, reverse=True)
        
        for termo in termos_ordenados[:4]:  # Max 4 buscas distintas
            if len(termo) < 3:
                continue
            # Evitar buscar termos muito similares
            skip = False
            for tb in termos_buscados:
                if termo in tb or tb in termo:
                    skip = True
                    break
            if skip:
                continue
            
            termos_buscados.add(termo)
            itens = await self._buscar_pncp_single(termo, uf, limit)
            
            # Filtrar por relevância
            for item in itens:
                if self._item_relevante(item.descricao, termos_expandidos):
                    itens_totais.append(item)
        
        logger.info(f"[PRECOS] PNCP multi-busca: {len(termos_buscados)} termos → {len(itens_totais)} itens relevantes")
        return itens_totais
    
    async def _buscar_pncp_single(
        self, 
        termo: str, 
        uf: str = None, 
        limit: int = 100
    ) -> List[PrecoItem]:
        """
        Busca itens homologados na API PNCP para um termo único.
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
                            valor_unitario=round(float(reg.get('valorUnitario', reg.get('valorUnitarioEstimado', 0))), 2),
                            valor_total=round(float(reg.get('valorTotal', reg.get('valorTotalEstimado', 0))), 2),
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
            preco_minimo=round(preco_minimo, 2),
            preco_maximo=round(preco_maximo, 2),
            preco_medio=round(preco_medio, 2),
            preco_mediana=round(preco_mediana, 2),
            desvio_padrao=round(desvio_padrao, 2),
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
