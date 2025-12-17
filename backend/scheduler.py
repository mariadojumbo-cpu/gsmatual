"""
Scheduler de Jobs Periódicos - GSM Buscador de Editais

Responsabilidades:
- Executar verificação de alertas periodicamente (a cada 30 min)
- Limpar notificações antigas (diariamente às 3h)
- Buscar novas licitações do PNCP-OFICIAL

Usa APScheduler com BackgroundScheduler para execução assíncrona.
"""

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime, timedelta, timezone
from typing import Optional
import logging
import asyncio

logger = logging.getLogger(__name__)

# Instância global do scheduler
_scheduler: Optional[AsyncIOScheduler] = None
_db = None
_notificacao_service = None
_scraper_service = None
_sync_service = None


def get_scheduler() -> Optional[AsyncIOScheduler]:
    """Retorna a instância do scheduler"""
    return _scheduler


async def job_verificar_alertas():
    """
    Job principal: Verifica alertas ativos e gera notificações
    Executa a cada 30 minutos
    """
    logger.info("🔔 [SCHEDULER] Iniciando verificação periódica de alertas...")
    
    try:
        if _notificacao_service is None:
            logger.warning("⚠️ NotificacaoService não inicializado")
            return
        
        # Executar verificação
        resultado = await _notificacao_service.verificar_novas_licitacoes(forcar=False)
        
        logger.info(f"✅ [SCHEDULER] Verificação concluída: {resultado}")
        
        # Se houver notificações novas, enviar emails
        if resultado.get('notificacoes_criadas', 0) > 0:
            await _enviar_emails_pendentes()
        
    except Exception as e:
        logger.error(f"❌ [SCHEDULER] Erro na verificação: {str(e)}")


async def job_sincronizar_pncp():
    """
    Job PRINCIPAL: Sincroniza editais do PNCP-OFICIAL com banco local
    Executa a cada 15 minutos
    
    Arquitetura Local-First:
    - Baixa todos os editais novos do PNCP
    - Salva no MongoDB com índices de texto
    - Permite buscas instantâneas (<1s) vs 45s na API externa
    """
    logger.info("🔄 [SCHEDULER] Iniciando sincronização PNCP-OFICIAL...")
    
    try:
        if _sync_service is None:
            logger.warning("⚠️ SyncService não inicializado")
            return
        
        # Executar sincronização
        stats = await _sync_service.sync_pncp()
        
        logger.info(f"✅ [SCHEDULER] Sincronização concluída:")
        logger.info(f"   📊 Novos: {stats.get('novos', 0)}")
        logger.info(f"   📊 Atualizados: {stats.get('atualizados', 0)}")
        logger.info(f"   ⏱️ Duração: {stats.get('duracao_segundos', 0):.1f}s")
        
    except Exception as e:
        logger.error(f"❌ [SCHEDULER] Erro na sincronização: {str(e)}")


async def job_limpar_notificacoes_antigas():
    """
    Job de manutenção: Remove notificações arquivadas com mais de 30 dias
    Executa diariamente às 3h
    """
    logger.info("🧹 [SCHEDULER] Iniciando limpeza de notificações antigas...")
    
    try:
        if _db is None:
            logger.warning("⚠️ Database não inicializado")
            return
        
        # Calcular data limite (30 dias atrás)
        limite = datetime.now(timezone.utc) - timedelta(days=30)
        
        # Remover notificações arquivadas antigas
        result = await _db.notificacoes.delete_many({
            'status': 'arquivada',
            'criado_em': {'$lt': limite}
        })
        
        if result.deleted_count > 0:
            logger.info(f"✅ [SCHEDULER] Limpeza: {result.deleted_count} notificações removidas")
        else:
            logger.info("ℹ️ [SCHEDULER] Limpeza: Nenhuma notificação antiga para remover")
        
    except Exception as e:
        logger.error(f"❌ [SCHEDULER] Erro na limpeza: {str(e)}")


async def _salvar_licitacoes_pncp(licitacoes: list):
    """Salva licitações do PNCP no banco local para processamento de alertas"""
    try:
        if _db is None:
            return
        
        salvos = 0
        for lic in licitacoes:
            # Verificar se já existe
            existe = await _db.licitacoes.find_one({'id': lic.get('id')})
            if not existe:
                lic['fonte_scheduler'] = 'PNCP-OFICIAL'
                lic['importado_em'] = datetime.now(timezone.utc)
                await _db.licitacoes.insert_one(lic)
                salvos += 1
        
        if salvos > 0:
            logger.info(f"💾 [SCHEDULER] {salvos} novas licitações salvas do PNCP")
            
    except Exception as e:
        logger.error(f"❌ [SCHEDULER] Erro ao salvar licitações: {str(e)}")


async def _enviar_emails_pendentes():
    """
    Envia emails para notificações pendentes.
    Cada alerta pode ter um email_notificacao diferente.
    NOTA: Esta é uma implementação mockada. 
    Em produção, integrar com SendGrid/Resend.
    """
    try:
        if _db is None:
            return
        
        # Buscar notificações não notificadas por email
        cursor = _db.notificacoes.find({
            'status': 'pendente',
            'email_enviado': {'$ne': True}
        }).limit(20)
        
        notificacoes = await cursor.to_list(length=20)
        
        for notif in notificacoes:
            # Buscar o email específico do alerta que gerou esta notificação
            email_destino = None
            alerta_id = notif.get('alerta_id')
            
            if alerta_id:
                alerta = await _db.alertas_notificacao.find_one(
                    {'id': alerta_id},
                    {'email_notificacao': 1}
                )
                if alerta:
                    email_destino = alerta.get('email_notificacao')
            
            # Enviar email para o destinatário específico do alerta
            email_enviado = await _mock_enviar_email(notif, email_destino)
            
            if email_enviado:
                # Marcar como enviado e registrar para qual email foi
                await _db.notificacoes.update_one(
                    {'id': notif['id']},
                    {'$set': {
                        'email_enviado': True, 
                        'email_enviado_em': datetime.now(timezone.utc),
                        'email_enviado_para': email_destino or 'claudio@gruposmartmedical.com.br'
                    }}
                )
        
        if notificacoes:
            logger.info(f"📧 [SCHEDULER] {len(notificacoes)} emails enviados (mock)")
            
    except Exception as e:
        logger.error(f"❌ [SCHEDULER] Erro ao enviar emails: {str(e)}")


async def _mock_enviar_email(notificacao: dict, email_destino: str = None) -> bool:
    """
    MOCK: Simula envio de email para o destinatário específico do alerta
    
    Em produção, substituir por integração real com:
    - SendGrid: https://sendgrid.com/
    - Resend: https://resend.com/
    - Amazon SES
    
    Args:
        notificacao: Dados da notificação
        email_destino: Email específico do alerta (pode ser diferente do email da conta)
    
    Returns:
        bool: True se enviado com sucesso
    """
    try:
        # Usar email específico do alerta ou fallback para padrão
        email_para = email_destino or "claudio@gruposmartmedical.com.br"
        
        # Log simulando envio
        logger.info(f"📧 [MOCK EMAIL] Nova licitação: {notificacao.get('titulo', 'N/A')[:50]}...")
        logger.info(f"   Para: {email_para}")
        logger.info(f"   Órgão: {notificacao.get('orgao', 'N/A')}")
        logger.info(f"   Estado: {notificacao.get('estado', 'N/A')}")
        
        # Simular delay de envio
        await asyncio.sleep(0.1)
        
        return True
        
    except Exception as e:
        logger.error(f"❌ [MOCK EMAIL] Erro: {str(e)}")
        return False


def init_scheduler(db, notificacao_service, scraper_service=None, sync_service=None):
    """
    Inicializa o scheduler com os serviços necessários
    
    Args:
        db: Conexão com MongoDB
        notificacao_service: Instância do NotificacaoService
        scraper_service: Instância do ScraperService (opcional)
        sync_service: Instância do SyncService para sincronização local
    """
    global _scheduler, _db, _notificacao_service, _scraper_service, _sync_service
    
    _db = db
    _notificacao_service = notificacao_service
    _scraper_service = scraper_service
    _sync_service = sync_service
    
    try:
        # Criar scheduler assíncrono
        _scheduler = AsyncIOScheduler(timezone="America/Sao_Paulo")
        
        # Job 0: SINCRONIZAÇÃO LOCAL (PRIORIDADE MÁXIMA - a cada 15 min)
        # Este job mantém o banco local atualizado com editais do PNCP
        if sync_service:
            _scheduler.add_job(
                job_sincronizar_pncp,
                trigger=IntervalTrigger(minutes=15),
                id="sincronizar_pncp",
                name="Sincronização PNCP → MongoDB",
                replace_existing=True,
                max_instances=1
            )
        
        # Job 1: Verificação de alertas (a cada 30 minutos)
        # Agora busca no banco LOCAL (instantâneo) ao invés da API externa
        _scheduler.add_job(
            job_verificar_alertas,
            trigger=IntervalTrigger(minutes=30),
            id="verificar_alertas",
            name="Verificação de Alertas (Local)",
            replace_existing=True,
            max_instances=1
        )
        
        # Job 2: Limpeza diária (às 3h da manhã)
        _scheduler.add_job(
            job_limpar_notificacoes_antigas,
            trigger=CronTrigger(hour=3, minute=0),
            id="limpar_notificacoes",
            name="Limpeza de Notificações Antigas",
            replace_existing=True,
            max_instances=1
        )
        
        # Iniciar scheduler
        _scheduler.start()
        
        logger.info("=" * 60)
        logger.info("✅ APScheduler inicializado com sucesso!")
        logger.info("📋 Jobs configurados:")
        if sync_service:
            logger.info("   0. 🔄 Sincronização PNCP → MongoDB - a cada 15 min")
        logger.info("   1. 🔔 Verificação de Alertas (Local) - a cada 30 min")
        logger.info("   2. 🧹 Limpeza de Notificações - diário às 03:00")
        logger.info("=" * 60)
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Erro ao inicializar scheduler: {str(e)}")
        return False


def shutdown_scheduler():
    """Encerra o scheduler de forma limpa"""
    global _scheduler
    
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("🛑 Scheduler encerrado")


async def executar_verificacao_manual():
    """Executa verificação manual (chamada via API)"""
    await job_verificar_alertas()
    if _scraper_service:
        await job_buscar_pncp_oficial()
