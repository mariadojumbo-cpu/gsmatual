"""
Alerta Service - P5

Serviço para gerenciamento de alertas e envio de notificações.
"""

import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional
from uuid import uuid4
from motor.motor_asyncio import AsyncIOMotorDatabase

from models.alerta import AlertaCreate, AlertaUpdate, FrequenciaAlerta
from services.email_service import get_email_service
from services.busca_service_v2 import get_busca_service_v2

logger = logging.getLogger(__name__)


class AlertaService:
    """
    Serviço para gerenciamento de alertas de licitações.
    
    Responsabilidades:
    - CRUD de alertas
    - Processamento de alertas (busca + envio)
    - Controle de duplicados
    """
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.alertas = db.alertas
        self.email_service = get_email_service()
    
    async def criar_alerta(self, alerta: AlertaCreate) -> Dict:
        """
        Cria um novo alerta.
        """
        alerta_doc = {
            "id": str(uuid4()),
            "email": alerta.email,
            "termo": alerta.termo.lower().strip(),
            "frequencia": alerta.frequencia.value,
            "ativo": True,
            "filtros": alerta.filtros.dict() if alerta.filtros else {},
            "ultimo_envio": None,
            "editais_enviados": [],
            "total_enviados": 0,
            "created_at": datetime.now(timezone.utc),
            "updated_at": None
        }
        
        await self.alertas.insert_one(alerta_doc)
        
        logger.info(f"✅ [ALERTA] Criado: '{alerta.termo}' para {alerta.email}")
        
        return {
            "id": alerta_doc["id"],
            "email": alerta_doc["email"],
            "termo": alerta_doc["termo"],
            "frequencia": alerta_doc["frequencia"],
            "ativo": alerta_doc["ativo"],
            "created_at": alerta_doc["created_at"].isoformat()
        }
    
    async def listar_alertas(self, email: Optional[str] = None) -> List[Dict]:
        """
        Lista alertas, opcionalmente filtrados por email.
        """
        query = {}
        if email:
            query["email"] = email
        
        cursor = self.alertas.find(query, {"_id": 0})
        alertas = await cursor.to_list(1000)
        
        return [
            {
                "id": a["id"],
                "email": a["email"],
                "termo": a["termo"],
                "frequencia": a["frequencia"],
                "ativo": a["ativo"],
                "filtros": a.get("filtros", {}),
                "ultimo_envio": a["ultimo_envio"].isoformat() if a.get("ultimo_envio") else None,
                "total_enviados": a.get("total_enviados", 0),
                "created_at": a["created_at"].isoformat() if a.get("created_at") else None
            }
            for a in alertas
        ]
    
    async def obter_alerta(self, alerta_id: str) -> Optional[Dict]:
        """
        Obtém um alerta pelo ID.
        """
        alerta = await self.alertas.find_one({"id": alerta_id}, {"_id": 0})
        return alerta
    
    async def atualizar_alerta(self, alerta_id: str, update: AlertaUpdate) -> Optional[Dict]:
        """
        Atualiza um alerta existente.
        """
        update_data = {k: v for k, v in update.dict().items() if v is not None}
        
        if "frequencia" in update_data:
            update_data["frequencia"] = update_data["frequencia"].value
        
        if "filtros" in update_data and update_data["filtros"]:
            update_data["filtros"] = update_data["filtros"].dict()
        
        update_data["updated_at"] = datetime.now(timezone.utc)
        
        result = await self.alertas.update_one(
            {"id": alerta_id},
            {"$set": update_data}
        )
        
        if result.modified_count > 0:
            return await self.obter_alerta(alerta_id)
        return None
    
    async def deletar_alerta(self, alerta_id: str) -> bool:
        """
        Remove um alerta.
        """
        result = await self.alertas.delete_one({"id": alerta_id})
        return result.deleted_count > 0
    
    async def processar_alerta(self, alerta_id: str) -> Dict:
        """
        Processa um alerta específico:
        1. Busca novas oportunidades (P0→P1→P2→P3)
        2. Filtra duplicados já enviados
        3. Envia email se houver novidades
        4. Atualiza registro
        
        Returns:
            Dict com resultado do processamento
        """
        alerta = await self.obter_alerta(alerta_id)
        if not alerta:
            return {"status": "error", "message": "Alerta não encontrado"}
        
        if not alerta.get("ativo", False):
            return {"status": "skip", "message": "Alerta inativo"}
        
        termo = alerta["termo"]
        email = alerta["email"]
        filtros = alerta.get("filtros", {})
        editais_ja_enviados = set(alerta.get("editais_enviados", []))
        
        # Buscar oportunidades usando o pipeline completo (P0→P1→P2→P3)
        busca_service = get_busca_service_v2(self.db)
        
        resultado = await busca_service.buscar(
            termo_busca=termo,
            estados=filtros.get("estados"),
            esfera=filtros.get("esfera"),
            apenas_saude=filtros.get("apenas_saude", True),
            incluir_ativas=True,
            incluir_futuras=False,  # Apenas ATIVAS
            incluir_encerradas=False,
            excluir_credenciamentos=filtros.get("excluir_credenciamentos", False),
            limite_quality_score=70,  # Regra obrigatória: >= 70
            limit=50
        )
        
        editais = resultado.get("resultados", [])
        
        # =====================================================================
        # 🔗 PADRÃO EFFECTI: Marcar status do link (NÃO EXCLUIR)
        # =====================================================================
        # Todo edital compatível com o termo DEVE aparecer
        # O link pode ser: funcional, PNCP SPA, ou fallback com instrução
        # O usuário decide o que vale - não o filtro
        editais_marcados = self._marcar_status_links(editais)
        
        links_ok = sum(1 for e in editais_marcados if e.get('_link_status') == 'FUNCIONAL')
        links_aviso = sum(1 for e in editais_marcados if e.get('_link_status') == 'AVISO')
        
        logger.info(f"🔗 [ALERTA] Links: {links_ok} funcionais, {links_aviso} com aviso (total: {len(editais_marcados)})")
        
        # Filtrar duplicados (nunca reenviar)
        editais_novos = []
        for edital in editais_marcados:
            edital_id = edital.get("id_externo") or edital.get("id") or edital.get("numero_processo")
            if edital_id and edital_id not in editais_ja_enviados:
                editais_novos.append(edital)
        
        if not editais_novos:
            logger.info(f"📭 [ALERTA] '{termo}': Nenhuma oportunidade nova")
            return {
                "status": "no_new",
                "message": "Nenhuma oportunidade nova",
                "termo": termo,
                "total_encontrados": len(editais),
                "total_novos": 0
            }
        
        # Enviar email
        envio = await self.email_service.enviar_alerta(email, termo, editais_novos)
        
        if envio["status"] == "success":
            # Atualizar registro
            novos_ids = [
                e.get("id_externo") or e.get("id") or e.get("numero_processo")
                for e in editais_novos
            ]
            
            await self.alertas.update_one(
                {"id": alerta_id},
                {
                    "$set": {
                        "ultimo_envio": datetime.now(timezone.utc),
                        "updated_at": datetime.now(timezone.utc)
                    },
                    "$push": {
                        "editais_enviados": {"$each": novos_ids}
                    },
                    "$inc": {
                        "total_enviados": len(editais_novos)
                    }
                }
            )
            
            logger.info(f"✅ [ALERTA] '{termo}': {len(editais_novos)} editais enviados para {email}")
        
        return {
            "status": envio["status"],
            "message": envio.get("message"),
            "termo": termo,
            "email": email,
            "total_encontrados": len(editais),
            "total_novos": len(editais_novos),
            "email_id": envio.get("email_id")
        }
    
    def _marcar_status_links(self, editais: List[Dict]) -> List[Dict]:
        """
        🔗 PADRÃO EFFECTI: Marcar status do link (NÃO EXCLUIR)
        
        Todo edital compatível com o termo DEVE aparecer.
        O status do link é informativo, não excludente.
        
        Status possíveis:
        - FUNCIONAL: link_sistema_origem válido ou link específico de plataforma
        - AVISO: link genérico ou PNCP SPA (funciona mas pode exigir navegação)
        - FALLBACK: sem link, mostrar número do processo para busca manual
        
        REGRA: O usuário decide o que vale - não o filtro.
        """
        # Links que indicam funcionalidade direta
        links_funcionais = [
            'comprasnet',
            'licitacoes-e.com.br',
            'licitacoes-e2.bb.com.br',
            'licitardigital.com.br',
            'pregaobanrisul.com.br',
            'bll.org.br',
            'bbmnetlicitacoes.com.br',
            'licitanet.com.br',
            'portaldecompraspublicas.com.br',
            'e-compras',
            '.pdf',
            'acompanhamento-compra',
            'landing?destino=',
        ]
        
        for edital in editais:
            link_sistema = edital.get('link_sistema_origem', '') or ''
            link_edital = edital.get('link_edital', '') or ''
            
            # Priorizar link_sistema_origem
            link_principal = link_sistema if link_sistema.strip() else link_edital
            
            # Verificar se é funcional
            is_funcional = False
            for pattern in links_funcionais:
                if pattern.lower() in link_principal.lower():
                    is_funcional = True
                    break
            
            if is_funcional:
                edital['_link_status'] = 'FUNCIONAL'
                edital['_link_aviso'] = None
                # Garantir que link_edital tem o melhor link
                if link_sistema.strip():
                    edital['link_edital'] = link_sistema if link_sistema.startswith('http') else f'https://{link_sistema}'
            elif link_principal.strip():
                # Tem link mas não é dos funcionais conhecidos (ex: PNCP SPA)
                edital['_link_status'] = 'AVISO'
                edital['_link_aviso'] = 'Link pode exigir navegação adicional'
            else:
                # Sem link - fallback com número do processo
                edital['_link_status'] = 'FALLBACK'
                edital['_link_aviso'] = 'Buscar no PNCP pelo número do processo'
        
        return editais
    
    async def processar_todos_alertas(self, frequencia: Optional[str] = None) -> Dict:
        """
        Processa todos os alertas ativos.
        
        Args:
            frequencia: Filtrar por frequência ('diario' ou 'semanal')
            
        Returns:
            Dict com estatísticas do processamento
        """
        query = {"ativo": True}
        if frequencia:
            query["frequencia"] = frequencia
        
        cursor = self.alertas.find(query, {"_id": 0, "id": 1})
        alertas = await cursor.to_list(1000)
        
        stats = {
            "total_alertas": len(alertas),
            "enviados": 0,
            "sem_novidades": 0,
            "erros": 0,
            "detalhes": []
        }
        
        for alerta in alertas:
            try:
                resultado = await self.processar_alerta(alerta["id"])
                
                if resultado["status"] == "success":
                    stats["enviados"] += 1
                elif resultado["status"] == "no_new":
                    stats["sem_novidades"] += 1
                else:
                    stats["erros"] += 1
                
                stats["detalhes"].append(resultado)
                
            except Exception as e:
                logger.error(f"❌ [ALERTA] Erro ao processar {alerta['id']}: {e}")
                stats["erros"] += 1
        
        logger.info(f"📊 [ALERTAS] Processados: {stats['total_alertas']} | Enviados: {stats['enviados']} | Sem novidades: {stats['sem_novidades']} | Erros: {stats['erros']}")
        
        return stats


# Singleton
_alerta_service = None

def get_alerta_service(db: AsyncIOMotorDatabase) -> AlertaService:
    global _alerta_service
    if _alerta_service is None:
        _alerta_service = AlertaService(db)
    return _alerta_service
