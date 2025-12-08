from fastapi import FastAPI, APIRouter, HTTPException, Query
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import sys

# Adicionar path para importar m\u00f3dulos locais
sys.path.insert(0, str(Path(__file__).parent))

from models.licitacao import Licitacao, LicitacaoCreate, SearchQuery
from models.lista_medicamentos import (
    ListaMedicamentos, 
    ListaMedicamentosCreate, 
    ListaMedicamentosUpdate
)
from services.scraper_service import ScraperService
from services.mock_data_service import MockDataService

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="BEM - Buscador Estadual de Medicamentos")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Inicializar servi\u00e7os
scraper_service = ScraperService()
mock_service = MockDataService()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ==================== ROTAS BEM ====================

@api_router.get("/")
async def root():
    return {
        "message": "BEM - Buscador Estadual de Medicamentos API",
        "version": "2.0.0",
        "endpoints": {
            "search": "/api/search",
            "states": "/api/states",
            "refresh": "/api/refresh",
            "stats": "/api/stats",
            "listas": "/api/listas"
        }
    }

# ==================== ROTAS DE LISTAS CUSTOMIZADAS ====================

@api_router.post("/listas", response_model=dict, status_code=201)
async def criar_lista(lista: ListaMedicamentosCreate):
    """
    Cria uma nova lista customizada de medicamentos
    
    Limite: Máximo 5 listas por usuário
    """
    try:
        # TODO: Quando implementar autenticação, usar user_id real
        user_id = "default_user"
        
        # Verificar limite de 5 listas
        count = await db.listas_medicamentos.count_documents({"user_id": user_id})
        if count >= 5:
            raise HTTPException(
                status_code=400, 
                detail="Limite de 5 listas atingido. Delete uma lista existente para criar nova."
            )
        
        # Verificar se já existe lista com mesmo nome
        existing = await db.listas_medicamentos.find_one({
            "user_id": user_id,
            "nome": lista.nome
        })
        if existing:
            raise HTTPException(
                status_code=400,
                detail=f"Já existe uma lista com o nome '{lista.nome}'"
            )
        
        # Criar nova lista
        nova_lista = ListaMedicamentos(
            **lista.dict(),
            user_id=user_id,
            id=str(uuid.uuid4()),
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        # Converter para dict e inserir no MongoDB
        lista_dict = nova_lista.dict()
        lista_dict['created_at'] = lista_dict['created_at'].isoformat()
        lista_dict['updated_at'] = lista_dict['updated_at'].isoformat()
        
        # Criar cópia para retorno (sem _id do MongoDB)
        lista_response = lista_dict.copy()
        
        await db.listas_medicamentos.insert_one(lista_dict)
        
        logger.info(f"Lista criada: {nova_lista.nome} (ID: {nova_lista.id})")
        
        return {
            "message": "Lista criada com sucesso",
            "lista": lista_response
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao criar lista: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Erro ao criar lista: {str(e)}")


@api_router.get("/listas", response_model=dict)
async def listar_listas():
    """
    Lista todas as listas customizadas do usuário
    """
    try:
        # TODO: Quando implementar autenticação, usar user_id real
        user_id = "default_user"
        
        listas = await db.listas_medicamentos.find(
            {"user_id": user_id},
            {"_id": 0}
        ).sort("created_at", -1).to_list(5)
        
        logger.info(f"Listando {len(listas)} listas")
        
        return {
            "total": len(listas),
            "listas": listas
        }
        
    except Exception as e:
        logger.error(f"Erro ao listar listas: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Erro ao listar listas: {str(e)}")


@api_router.get("/listas/{lista_id}", response_model=dict)
async def buscar_lista(lista_id: str):
    """
    Busca uma lista específica por ID
    """
    try:
        lista = await db.listas_medicamentos.find_one(
            {"id": lista_id},
            {"_id": 0}
        )
        
        if not lista:
            raise HTTPException(status_code=404, detail="Lista não encontrada")
        
        return {"lista": lista}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao buscar lista: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Erro ao buscar lista: {str(e)}")


@api_router.put("/listas/{lista_id}", response_model=dict)
async def atualizar_lista(lista_id: str, lista_update: ListaMedicamentosUpdate):
    """
    Atualiza uma lista existente
    """
    try:
        # Verificar se lista existe
        lista_existente = await db.listas_medicamentos.find_one({"id": lista_id})
        if not lista_existente:
            raise HTTPException(status_code=404, detail="Lista não encontrada")
        
        # Preparar dados para atualização
        update_data = {
            k: v for k, v in lista_update.dict(exclude_unset=True).items() 
            if v is not None
        }
        
        if not update_data:
            raise HTTPException(status_code=400, detail="Nenhum dado para atualizar")
        
        # Se está mudando o nome, verificar duplicação
        if 'nome' in update_data:
            user_id = lista_existente.get('user_id', 'default_user')
            duplicata = await db.listas_medicamentos.find_one({
                "user_id": user_id,
                "nome": update_data['nome'],
                "id": {"$ne": lista_id}
            })
            if duplicata:
                raise HTTPException(
                    status_code=400,
                    detail=f"Já existe outra lista com o nome '{update_data['nome']}'"
                )
        
        # Adicionar timestamp de atualização
        update_data['updated_at'] = datetime.utcnow().isoformat()
        
        # Atualizar no MongoDB
        result = await db.listas_medicamentos.update_one(
            {"id": lista_id},
            {"$set": update_data}
        )
        
        if result.modified_count == 0:
            logger.warning(f"Lista {lista_id} não foi modificada")
        
        # Buscar lista atualizada
        lista_atualizada = await db.listas_medicamentos.find_one(
            {"id": lista_id},
            {"_id": 0}
        )
        
        logger.info(f"Lista atualizada: {lista_id}")
        
        return {
            "message": "Lista atualizada com sucesso",
            "lista": lista_atualizada
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao atualizar lista: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Erro ao atualizar lista: {str(e)}")


@api_router.delete("/listas/{lista_id}", response_model=dict)
async def deletar_lista(lista_id: str):
    """
    Deleta uma lista customizada
    """
    try:
        result = await db.listas_medicamentos.delete_one({"id": lista_id})
        
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Lista não encontrada")
        
        logger.info(f"Lista deletada: {lista_id}")
        
        return {
            "message": "Lista deletada com sucesso",
            "lista_id": lista_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao deletar lista: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Erro ao deletar lista: {str(e)}")

@api_router.post("/search")
async def search_medicamentos(query: SearchQuery):
    """Busca medicamentos nas bases estaduais ou por lista customizada"""
    try:
        # NOVO: Se tem lista_id, buscar medicamentos da lista
        medicamentos_lista = []
        if query.lista_id:
            logger.info(f"Buscando por lista customizada: {query.lista_id}")
            lista = await db.listas_medicamentos.find_one(
                {"id": query.lista_id},
                {"_id": 0}
            )
            if not lista:
                raise HTTPException(status_code=404, detail="Lista não encontrada")
            
            medicamentos_lista = lista.get('medicamentos', [])
            logger.info(f"Lista '{lista.get('nome')}' contém {len(medicamentos_lista)} medicamentos")
            
            if not medicamentos_lista:
                return {
                    "total": 0,
                    "medicamento": f"Lista: {lista.get('nome')} (vazia)",
                    "resultados": []
                }
        
        # Busca por medicamento específico OU por tags OU por lista
        if query.medicamento:
            logger.info(f"Buscando medicamento: {query.medicamento}")
        if query.tags:
            logger.info(f"Buscando por tags: {query.tags}")
        
        resultados = []
        
        # NOVO: Se tem lista, buscar todos os medicamentos da lista
        if medicamentos_lista:
            for medicamento in medicamentos_lista:
                logger.info(f"Buscando medicamento da lista: {medicamento}")
                # Buscar nos scrapers reais
                dados_reais = await scraper_service.buscar_medicamento(medicamento)
                resultados.extend(dados_reais)
                
                # Se não for apenas_reais, adicionar dados mockados
                if not query.apenas_reais:
                    dados_mock = mock_service.gerar_dados_mock(medicamento, quantidade=5)
                    resultados.extend(dados_mock)
        
        # Se tem medicamento, buscar normalmente
        elif query.medicamento:
            # Buscar nos scrapers reais (CE, ES, SP)
            dados_reais = await scraper_service.buscar_medicamento(query.medicamento)
            resultados.extend(dados_reais)
            
            # Se não for apenas_reais, adicionar dados mockados
            if not query.apenas_reais:
                dados_mock = mock_service.gerar_dados_mock(query.medicamento, quantidade=10)
                resultados.extend(dados_mock)
        
        # Se busca APENAS por tags (sem medicamento), buscar no banco de dados
        elif query.tags:
            # Buscar no MongoDB licitações que tenham as tags
            query_db = {
                'tags': {'$in': query.tags}
            }
            
            if query.apenas_reais:
                query_db['is_mock'] = False
            
            licitacoes_db = await db.licitacoes.find(query_db, {"_id": 0}).to_list(100)
            
            # Converter timestamps de volta
            for lic in licitacoes_db:
                if isinstance(lic.get('data_referencia'), str):
                    lic['data_referencia'] = datetime.fromisoformat(lic['data_referencia'])
                if isinstance(lic.get('created_at'), str):
                    lic['created_at'] = datetime.fromisoformat(lic['created_at'])
                if isinstance(lic.get('updated_at'), str):
                    lic['updated_at'] = datetime.fromisoformat(lic['updated_at'])
            
            resultados = licitacoes_db
            
            logger.info(f"Encontrados {len(resultados)} resultados no banco para tags: {query.tags}")
        
        # Filtrar por estado se especificado
        if query.estado:
            resultados = [r for r in resultados if r['estado'] == query.estado]
        
        # Filtrar por tags se especificado E tem medicamento
        if query.tags and query.medicamento:
            resultados = [r for r in resultados if any(tag in r['tags'] for tag in query.tags)]
        
        # NOVO: Filtrar apenas licitações futuras se solicitado
        if query.apenas_futuras:
            def is_futura(r):
                if r.get('status') == 'FUTURA':
                    return True
                data_ab = r.get('data_abertura')
                if data_ab:
                    # Converter string para datetime se necessário
                    if isinstance(data_ab, str):
                        try:
                            data_ab = datetime.fromisoformat(data_ab.replace('Z', ''))
                        except (ValueError, AttributeError):
                            return False
                    return data_ab > datetime.now()
                return False
            
            resultados = [r for r in resultados if is_futura(r)]
        
        # Ordenar: PNCP primeiro, depois futuras, depois por data
        def sort_key(r):
            is_pncp = 1 if r.get('fonte') == 'PNCP' else 0
            is_futura = 1 if r.get('status') == 'FUTURA' else 0
            data = r.get('data_abertura') or r.get('data_referencia') or datetime.min
            return (-is_pncp, -is_futura, -data.timestamp() if isinstance(data, datetime) else 0)
        
        resultados = sorted(resultados, key=sort_key)
        
        # Salvar no MongoDB apenas se for busca por medicamento
        if query.medicamento:
            for resultado in resultados:
                # Verificar se já existe
                existing = await db.licitacoes.find_one({
                    'medicamento': resultado['medicamento'],
                    'estado': resultado['estado'],
                    'numero_processo': resultado['numero_processo']
                })
                
                if not existing:
                    # Converter datetime para ISO string para MongoDB
                    doc = resultado.copy()
                    doc['data_referencia'] = doc['data_referencia'].isoformat()
                    if doc.get('data_abertura'):
                        doc['data_abertura'] = doc['data_abertura'].isoformat()
                    doc['created_at'] = datetime.now().isoformat()
                    doc['updated_at'] = datetime.now().isoformat()
                    doc['id'] = str(uuid.uuid4())
                    await db.licitacoes.insert_one(doc)
        
        logger.info(f"Encontrados {len(resultados)} resultados totais")
        
        # Preparar mensagem de resposta
        if query.lista_id and medicamentos_lista:
            lista_info = await db.listas_medicamentos.find_one({"id": query.lista_id}, {"_id": 0})
            mensagem = f"Lista: {lista_info.get('nome')} ({len(medicamentos_lista)} medicamentos)"
        elif query.medicamento:
            mensagem = query.medicamento
        elif query.tags:
            mensagem = f"Busca por tags: {', '.join(query.tags)}"
        else:
            mensagem = "Busca geral"
        
        return {
            "total": len(resultados),
            "medicamento": mensagem,
            "resultados": resultados
        }
        
    except Exception as e:
        logger.error(f"Erro na busca: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Erro ao buscar medicamento: {str(e)}")

@api_router.get("/states")
async def get_states():
    """Retorna lista de estados com indica\u00e7\u00e3o de quais t\u00eam scraping real"""
    estados_reais = ['CE', 'ES', 'SP']
    estados_mock = [
        'AC', 'AL', 'AP', 'AM', 'BA', 'DF', 'GO', 'MA', 'MT', 'MS', 
        'MG', 'PA', 'PB', 'PR', 'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 
        'RR', 'SC', 'SE', 'TO'
    ]
    
    estados = []
    for uf in estados_reais:
        estados.append({
            'uf': uf,
            'nome': _get_estado_nome(uf),
            'has_scraping': True,
            'is_mock': False
        })
    
    for uf in estados_mock:
        estados.append({
            'uf': uf,
            'nome': _get_estado_nome(uf),
            'has_scraping': False,
            'is_mock': True
        })
    
    return {"estados": sorted(estados, key=lambda x: x['uf'])}

@api_router.post("/refresh/{estado}")
async def refresh_estado(estado: str, medicamento: str = Query(...)):
    """For\u00e7a refresh de dados de um estado espec\u00edfico"""
    try:
        if estado not in ['CE', 'ES', 'SP']:
            raise HTTPException(status_code=400, detail="Refresh dispon\u00edvel apenas para CE, ES e SP")
        
        logger.info(f"Refresh manual para {estado} - medicamento: {medicamento}")
        
        dados = await scraper_service.refresh_estado(estado, medicamento)
        
        return {
            "estado": estado,
            "medicamento": medicamento,
            "total": len(dados),
            "resultados": dados
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro no refresh: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Erro ao atualizar dados: {str(e)}")

@api_router.get("/stats")
async def get_stats():
    """Retorna estat\u00edsticas gerais do sistema"""
    try:
        total_licitacoes = await db.licitacoes.count_documents({})
        total_reais = await db.licitacoes.count_documents({'is_mock': False})
        total_mock = await db.licitacoes.count_documents({'is_mock': True})
        
        # Contagem por estado
        pipeline = [
            {'$group': {'_id': '$estado', 'count': {'$sum': 1}}},
            {'$sort': {'count': -1}}
        ]
        por_estado = await db.licitacoes.aggregate(pipeline).to_list(27)
        
        return {
            "total_licitacoes": total_licitacoes,
            "licitacoes_reais": total_reais,
            "licitacoes_mock": total_mock,
            "por_estado": [{'estado': item['_id'], 'total': item['count']} for item in por_estado],
            "estados_com_scraping": ['CE', 'ES', 'SP']
        }
        
    except Exception as e:
        logger.error(f"Erro ao buscar estat\u00edsticas: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Erro ao buscar estat\u00edsticas: {str(e)}")


def _get_estado_nome(uf: str) -> str:
    """Retorna nome completo do estado"""
    estados = {
        'AC': 'Acre', 'AL': 'Alagoas', 'AP': 'Amapá', 'AM': 'Amazonas',
        'BA': 'Bahia', 'CE': 'Ceará', 'DF': 'Distrito Federal', 'ES': 'Espírito Santo',
        'GO': 'Goiás', 'MA': 'Maranhão', 'MT': 'Mato Grosso', 'MS': 'Mato Grosso do Sul',
        'MG': 'Minas Gerais', 'PA': 'Pará', 'PB': 'Paraíba', 'PR': 'Paraná',
        'PE': 'Pernambuco', 'PI': 'Piauí', 'RJ': 'Rio de Janeiro', 'RN': 'Rio Grande do Norte',
        'RS': 'Rio Grande do Sul', 'RO': 'Rondônia', 'RR': 'Roraima', 'SC': 'Santa Catarina',
        'SP': 'São Paulo', 'SE': 'Sergipe', 'TO': 'Tocantins'
    }
    return estados.get(uf, uf)

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()