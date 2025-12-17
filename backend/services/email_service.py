"""
Serviço de Email - GSM Buscador de Editais
Integração com Resend para envio de notificações

Configuração:
- RESEND_API_KEY: Chave da API Resend (obrigatório para produção)
- SENDER_EMAIL: Email de origem (padrão: onboarding@resend.dev)
"""

import os
import asyncio
import logging
from typing import List, Dict, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

# Variável global para status da integração
_resend_available = False
_resend_module = None

# Tentar importar resend
try:
    import resend
    _resend_module = resend
    _resend_available = True
except ImportError:
    logger.warning("⚠️ Módulo 'resend' não instalado. Emails serão mockados.")


class EmailService:
    """
    Serviço de envio de emails via Resend
    
    Features:
    - Envio assíncrono não-bloqueante
    - Templates HTML para notificações
    - Fallback para mock quando não configurado
    """
    
    def __init__(self):
        self.api_key = os.environ.get('RESEND_API_KEY', '')
        self.sender_email = os.environ.get('SENDER_EMAIL', 'onboarding@resend.dev')
        
        # Configurar Resend se disponível
        if _resend_available and self.api_key:
            _resend_module.api_key = self.api_key
            self.is_configured = True
            logger.info("✅ [EMAIL] Serviço Resend configurado com sucesso!")
        else:
            self.is_configured = False
            if not self.api_key:
                logger.warning("⚠️ [EMAIL] RESEND_API_KEY não configurada. Modo MOCK ativo.")
    
    async def enviar_alerta_licitacoes(
        self,
        destinatario: str,
        palavra_chave: str,
        licitacoes: List[Dict],
        nome_alerta: str = None
    ) -> Dict:
        """
        Envia email de alerta com novas licitações encontradas
        
        Args:
            destinatario: Email do destinatário
            palavra_chave: Palavra-chave que gerou o alerta
            licitacoes: Lista de licitações encontradas
            nome_alerta: Nome do alerta (opcional)
            
        Returns:
            Dict com status do envio
        """
        if not licitacoes:
            return {"status": "skipped", "reason": "Nenhuma licitação para enviar"}
        
        # Gerar HTML do email
        html_content = self._gerar_html_alerta(
            palavra_chave=palavra_chave,
            licitacoes=licitacoes[:10],  # Máximo 10 por email
            nome_alerta=nome_alerta
        )
        
        assunto = f"🔔 Novas Licitações: {palavra_chave} ({len(licitacoes)} encontradas)"
        
        # Se não configurado, usar mock
        if not self.is_configured:
            return await self._enviar_mock(destinatario, assunto, licitacoes)
        
        # Enviar via Resend
        return await self._enviar_resend(destinatario, assunto, html_content)
    
    async def _enviar_resend(
        self,
        destinatario: str,
        assunto: str,
        html_content: str
    ) -> Dict:
        """Envia email via Resend API (non-blocking)"""
        try:
            params = {
                "from": self.sender_email,
                "to": [destinatario],
                "subject": assunto,
                "html": html_content
            }
            
            # Executar em thread para não bloquear o event loop
            email = await asyncio.to_thread(_resend_module.Emails.send, params)
            
            logger.info(f"📧 [EMAIL] Enviado para {destinatario} | ID: {email.get('id')}")
            
            return {
                "status": "sent",
                "email_id": email.get("id"),
                "destinatario": destinatario,
                "enviado_em": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ [EMAIL] Erro ao enviar: {str(e)}")
            return {
                "status": "error",
                "error": str(e),
                "destinatario": destinatario
            }
    
    async def _enviar_mock(
        self,
        destinatario: str,
        assunto: str,
        licitacoes: List[Dict]
    ) -> Dict:
        """
        Mock de envio para desenvolvimento/testes
        Loga os detalhes mas não envia realmente
        """
        logger.info("=" * 60)
        logger.info("📧 [EMAIL MOCK] Simulando envio de email")
        logger.info(f"   Para: {destinatario}")
        logger.info(f"   Assunto: {assunto}")
        logger.info(f"   Licitações: {len(licitacoes)}")
        
        for i, lic in enumerate(licitacoes[:3], 1):
            logger.info(f"   {i}. {lic.get('objeto', 'N/A')[:50]}...")
        
        if len(licitacoes) > 3:
            logger.info(f"   ... e mais {len(licitacoes) - 3} licitações")
        
        logger.info("=" * 60)
        
        # Simular delay de envio
        await asyncio.sleep(0.1)
        
        return {
            "status": "mocked",
            "destinatario": destinatario,
            "message": "Email simulado (RESEND_API_KEY não configurada)",
            "enviado_em": datetime.now().isoformat()
        }
    
    def _gerar_html_alerta(
        self,
        palavra_chave: str,
        licitacoes: List[Dict],
        nome_alerta: str = None
    ) -> str:
        """Gera HTML do email de alerta"""
        
        # Gerar itens da lista
        itens_html = ""
        for lic in licitacoes:
            orgao = lic.get('orgao', lic.get('orgao_licitante', 'Órgão não informado'))
            objeto = lic.get('objeto', 'Sem descrição')[:200]
            link = lic.get('link_origem', lic.get('link', '#'))
            estado = lic.get('estado', 'BR')
            data_abertura = lic.get('data_abertura', '')
            
            # Formatar data se disponível
            data_formatada = ""
            if data_abertura:
                try:
                    if isinstance(data_abertura, str):
                        dt = datetime.fromisoformat(data_abertura.replace('Z', ''))
                        data_formatada = dt.strftime('%d/%m/%Y %H:%M')
                    else:
                        data_formatada = data_abertura.strftime('%d/%m/%Y %H:%M')
                except:
                    data_formatada = str(data_abertura)[:16]
            
            itens_html += f"""
            <tr>
                <td style="padding: 16px; border-bottom: 1px solid #e5e7eb;">
                    <div style="margin-bottom: 8px;">
                        <span style="background: #dbeafe; color: #1e40af; padding: 2px 8px; border-radius: 4px; font-size: 12px; font-weight: 600;">
                            {estado}
                        </span>
                        {f'<span style="color: #6b7280; font-size: 12px; margin-left: 8px;">{data_formatada}</span>' if data_formatada else ''}
                    </div>
                    <div style="font-weight: 600; color: #111827; margin-bottom: 4px;">
                        {orgao[:60]}
                    </div>
                    <div style="color: #4b5563; font-size: 14px; margin-bottom: 8px;">
                        {objeto}...
                    </div>
                    <a href="{link}" style="color: #2563eb; text-decoration: none; font-weight: 500; font-size: 14px;">
                        Ver Edital Completo →
                    </a>
                </td>
            </tr>
            """
        
        titulo = nome_alerta or f"Alerta: {palavra_chave}"
        
        return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin: 0; padding: 0; background-color: #f3f4f6; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;">
    <table width="100%" cellpadding="0" cellspacing="0" style="max-width: 600px; margin: 0 auto; background-color: #ffffff;">
        <!-- Header -->
        <tr>
            <td style="background: linear-gradient(135deg, #1e40af 0%, #3b82f6 100%); padding: 24px; text-align: center;">
                <h1 style="color: #ffffff; margin: 0; font-size: 24px;">
                    🔔 GSM - Buscador de Editais
                </h1>
                <p style="color: #dbeafe; margin: 8px 0 0 0; font-size: 14px;">
                    Novas oportunidades encontradas
                </p>
            </td>
        </tr>
        
        <!-- Content -->
        <tr>
            <td style="padding: 24px;">
                <h2 style="color: #111827; margin: 0 0 8px 0; font-size: 18px;">
                    {titulo}
                </h2>
                <p style="color: #6b7280; margin: 0 0 20px 0; font-size: 14px;">
                    Encontramos <strong>{len(licitacoes)}</strong> novas licitações para sua busca: <strong>"{palavra_chave}"</strong>
                </p>
                
                <!-- Lista de Licitações -->
                <table width="100%" cellpadding="0" cellspacing="0" style="border: 1px solid #e5e7eb; border-radius: 8px; overflow: hidden;">
                    {itens_html}
                </table>
            </td>
        </tr>
        
        <!-- Footer -->
        <tr>
            <td style="background-color: #f9fafb; padding: 16px 24px; border-top: 1px solid #e5e7eb;">
                <p style="color: #9ca3af; font-size: 12px; margin: 0; text-align: center;">
                    Você recebeu este email porque configurou um alerta no GSM Buscador de Editais.
                    <br>
                    Para gerenciar seus alertas, acesse o sistema.
                </p>
            </td>
        </tr>
    </table>
</body>
</html>
        """
    
    def get_status(self) -> Dict:
        """Retorna status da configuração do serviço de email"""
        return {
            "servico": "Resend",
            "configurado": self.is_configured,
            "sender": self.sender_email,
            "api_key_presente": bool(self.api_key),
            "modulo_disponivel": _resend_available
        }


# Instância global (singleton)
email_service = EmailService()


def get_email_service() -> EmailService:
    """Retorna instância do serviço de email"""
    return email_service
