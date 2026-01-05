"""
Email Service - P5

Serviço de envio de emails usando Resend.
Inclui template HTML profissional para alertas de licitações.
"""

import os
import asyncio
import logging
import resend
from typing import List, Dict, Optional
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# Configuração Resend
resend.api_key = os.environ.get('RESEND_API_KEY', '')

# Configuração de emails
# TODO: Alterar para licitacoes@gruposmartmedical.com.br após verificar domínio no Resend
SENDER_EMAIL = "onboarding@resend.dev"  # Temporário para testes
REPLY_TO_EMAIL = "claudio@gruposmartmedical.com.br"


class EmailService:
    """
    Serviço de envio de emails para alertas de licitações.
    
    Usa Resend API com template HTML profissional.
    """
    
    def __init__(self):
        self.sender = SENDER_EMAIL
        self.reply_to = REPLY_TO_EMAIL
    
    # 📧 CC OBRIGATÓRIO (REGRA FIXA E GLOBAL)
    CC_OBRIGATORIO = [
        "hudson@vipfarma.com.br",
        "claudio@gruposmartmedical.com.br"
    ]
    
    async def enviar_alerta(self, destinatario: str, termo: str, editais: List[Dict]) -> Dict:
        """
        Envia email de alerta com novas oportunidades.
        
        REGRA OBRIGATÓRIA:
        - CC sempre para hudson@vipfarma.com.br e claudio@gruposmartmedical.com.br
        
        Args:
            destinatario: Email do destinatário
            termo: Termo de busca do alerta
            editais: Lista de editais para enviar
            
        Returns:
            Dict com status do envio
        """
        if not editais:
            return {"status": "skip", "message": "Nenhum edital para enviar"}
        
        # Gerar HTML do email
        html_content = self._gerar_template_alerta(termo, editais)
        
        # Assunto do email
        qtd = len(editais)
        subject = f"🔔 {qtd} nova{'s' if qtd > 1 else ''} oportunidade{'s' if qtd > 1 else ''} para '{termo}'"
        
        # Lista de destinatários (evitar duplicados no CC)
        destinatarios = [destinatario]
        cc_list = [email for email in self.CC_OBRIGATORIO if email != destinatario]
        
        params = {
            "from": self.sender,
            "to": destinatarios,
            "cc": cc_list,  # 📧 CC OBRIGATÓRIO
            "reply_to": self.reply_to,
            "subject": subject,
            "html": html_content
        }
        
        try:
            # Run sync SDK in thread to keep FastAPI non-blocking
            email = await asyncio.to_thread(resend.Emails.send, params)
            
            logger.info(f"✅ [EMAIL] Enviado para {destinatario} (CC: {', '.join(cc_list)}): {qtd} editais de '{termo}'")
            
            return {
                "status": "success",
                "message": f"Email enviado para {destinatario} com CC para {', '.join(cc_list)}",
                "email_id": email.get("id"),
                "editais_enviados": len(editais),
                "cc": cc_list
            }
            
        except Exception as e:
            logger.error(f"❌ [EMAIL] Erro ao enviar para {destinatario}: {str(e)}")
            return {
                "status": "error",
                "message": str(e)
            }
    
    async def enviar_teste(self, destinatario: str) -> Dict:
        """
        Envia email de teste para verificar configuração.
        """
        html_content = self._gerar_template_teste()
        
        params = {
            "from": self.sender,
            "to": [destinatario],
            "reply_to": self.reply_to,
            "subject": "✅ Teste de Configuração - GSM Alertas",
            "html": html_content
        }
        
        try:
            email = await asyncio.to_thread(resend.Emails.send, params)
            
            logger.info(f"✅ [EMAIL] Teste enviado para {destinatario}")
            
            return {
                "status": "success",
                "message": f"Email de teste enviado para {destinatario}",
                "email_id": email.get("id")
            }
            
        except Exception as e:
            logger.error(f"❌ [EMAIL] Erro no teste para {destinatario}: {str(e)}")
            return {
                "status": "error",
                "message": str(e)
            }
    
    def _gerar_template_alerta(self, termo: str, editais: List[Dict]) -> str:
        """
        Gera template HTML profissional para o email de alerta.
        """
        # Gerar cards dos editais
        editais_html = ""
        for edital in editais:
            editais_html += self._gerar_card_edital(edital)
        
        return f'''
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f5f5f5;">
    <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f5f5f5; padding: 20px 0;">
        <tr>
            <td align="center">
                <table width="600" cellpadding="0" cellspacing="0" style="background-color: #ffffff; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
                    <!-- Header -->
                    <tr>
                        <td style="background: linear-gradient(135deg, #1e40af 0%, #3b82f6 100%); padding: 30px; border-radius: 8px 8px 0 0;">
                            <h1 style="color: #ffffff; margin: 0; font-size: 24px; font-weight: 600;">
                                🔔 Novas Oportunidades
                            </h1>
                            <p style="color: #bfdbfe; margin: 10px 0 0 0; font-size: 16px;">
                                Termo de busca: <strong style="color: #ffffff;">{termo}</strong>
                            </p>
                        </td>
                    </tr>
                    
                    <!-- Summary -->
                    <tr>
                        <td style="padding: 20px 30px; background-color: #eff6ff; border-bottom: 1px solid #dbeafe;">
                            <p style="margin: 0; color: #1e40af; font-size: 16px;">
                                📊 <strong>{len(editais)}</strong> nova{'s' if len(editais) > 1 else ''} oportunidade{'s' if len(editais) > 1 else ''} encontrada{'s' if len(editais) > 1 else ''}
                            </p>
                        </td>
                    </tr>
                    
                    <!-- Editais -->
                    <tr>
                        <td style="padding: 20px 30px;">
                            {editais_html}
                        </td>
                    </tr>
                    
                    <!-- Footer -->
                    <tr>
                        <td style="padding: 20px 30px; background-color: #f8fafc; border-top: 1px solid #e2e8f0; border-radius: 0 0 8px 8px;">
                            <p style="margin: 0; color: #64748b; font-size: 12px; text-align: center;">
                                Este email foi enviado automaticamente pelo sistema GSM - Buscador de Editais.<br>
                                Para cancelar este alerta, acesse o painel de configurações.
                            </p>
                        </td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>
</body>
</html>
        '''
    
    def _gerar_card_edital(self, edital: Dict) -> str:
        """
        Gera HTML de um card de edital.
        
        🔗 PADRÃO EFFECTI - Informações em Destaque:
        1. Número do item correspondente ao termo pesquisado
        2. Data de abertura/sessão do processo
        3. Link direto para o edital (PDF)
        """
        orgao = edital.get('orgao', 'N/A')[:60]
        numero = edital.get('numero_processo', edital.get('numero', 'N/A'))
        modalidade = edital.get('modalidade', 'N/A')
        objeto = edital.get('objeto', 'N/A')[:150]
        status = edital.get('status_oportunidade', 'ATIVA')
        relevance = edital.get('relevance_score', 0)
        quality = edital.get('quality_score', 0)
        uf = edital.get('uf', '')
        municipio = edital.get('municipio', '')
        
        # 📅 DATA DE ABERTURA/SESSÃO - DESTAQUE (Padrão Effecti)
        data_abertura = edital.get('data_abertura') or edital.get('data_fim_vigencia') or edital.get('data_sessao')
        data_html = ""
        if data_abertura:
            try:
                if isinstance(data_abertura, str):
                    # Formatar data para exibição
                    if 'T' in data_abertura:
                        data_obj = datetime.fromisoformat(data_abertura.replace('Z', '+00:00'))
                        data_formatada = data_obj.strftime("%d/%m/%Y às %H:%M")
                    else:
                        data_formatada = data_abertura
                else:
                    data_formatada = str(data_abertura)
                
                data_html = f'''
                <div style="margin: 12px 0; padding: 10px 14px; background-color: #fef3c7; border-left: 4px solid #f59e0b; border-radius: 4px;">
                    <span style="color: #92400e; font-size: 14px; font-weight: 600;">
                        📅 Data de Abertura: {data_formatada}
                    </span>
                </div>
                '''
            except:
                pass
        
        # 🔗 PADRÃO EFFECTI: Usar status de link marcado pelo alerta_service
        link_status = edital.get('_link_status', 'AVISO')
        
        # Obter melhor link disponível
        link_sistema = edital.get('link_sistema_origem', '')
        link_edital = edital.get('link_edital', '')
        
        if link_sistema and link_sistema.strip():
            link = link_sistema if link_sistema.startswith('http') else f'https://{link_sistema}'
        elif link_edital and link_edital.strip():
            link = link_edital if link_edital.startswith('http') else f'https://{link_edital}'
        else:
            link = f'https://pncp.gov.br/app/editais?q={numero}'  # Fallback para busca
        
        # Determinar se link é funcional ou precisa de aviso
        link_valido = (link_status == 'FUNCIONAL')
        
        # 🎯 ITENS CORRESPONDENTES - DESTAQUE COM NÚMERO (Padrão Effecti)
        itens = edital.get('itens_correspondentes', [])
        itens_html = ""
        if itens:
            itens_cards = ""
            for idx, item in enumerate(itens[:3], 1):
                desc = item.get('descricao', '')[:60]
                num_item = item.get('numero_item', idx)
                itens_cards += f'''
                <div style="margin: 4px 0; padding: 8px 12px; background-color: #eff6ff; border-left: 3px solid #3b82f6; border-radius: 3px;">
                    <span style="color: #1e40af; font-size: 13px;">
                        <strong>Item {num_item}</strong> – {desc}...
                    </span>
                </div>
                '''
            
            itens_html = f'''
            <div style="margin: 12px 0;">
                <p style="margin: 0 0 8px 0; color: #374151; font-size: 13px; font-weight: 600;">
                    🎯 Itens correspondentes ao termo:
                </p>
                {itens_cards}
            </div>
            '''
        
        # Localização
        local_html = ""
        if uf or municipio:
            local = f"{municipio}/{uf}" if municipio and uf else (municipio or uf)
            local_html = f'<span style="color: #6b7280; font-size: 12px; margin-left: 8px;">📍 {local}</span>'
        
        # Cores baseadas no status
        status_color = "#22c55e" if status == "ATIVA" else "#f59e0b"
        status_bg = "#dcfce7" if status == "ATIVA" else "#fef3c7"
        
        # Cores baseadas no score
        relevance_color = "#ea580c" if relevance >= 70 else "#6b7280"
        quality_color = "#059669" if quality >= 80 else "#6b7280"
        
        return f'''
        <table width="100%" cellpadding="0" cellspacing="0" style="margin-bottom: 20px; border: 1px solid #e2e8f0; border-radius: 8px; overflow: hidden;">
            <tr>
                <td style="padding: 16px;">
                    <!-- Header do Card -->
                    <table width="100%" cellpadding="0" cellspacing="0">
                        <tr>
                            <td>
                                <span style="display: inline-block; padding: 4px 10px; background-color: {status_bg}; color: {status_color}; font-size: 11px; font-weight: 600; border-radius: 4px; text-transform: uppercase;">
                                    {status}
                                </span>
                                <span style="display: inline-block; padding: 4px 10px; background-color: #f3f4f6; color: #374151; font-size: 11px; border-radius: 4px; margin-left: 8px;">
                                    {modalidade}
                                </span>
                                {local_html}
                            </td>
                        </tr>
                    </table>
                    
                    <!-- Órgão -->
                    <h3 style="margin: 12px 0 4px 0; color: #1f2937; font-size: 16px; font-weight: 600;">
                        🏛️ {orgao}
                    </h3>
                    
                    <!-- Número -->
                    <p style="margin: 0; color: #6b7280; font-size: 13px;">
                        📋 Processo: <strong>{numero}</strong>
                    </p>
                    
                    <!-- 📅 DATA DE ABERTURA - DESTAQUE -->
                    {data_html}
                    
                    <!-- Objeto -->
                    <p style="margin: 12px 0 0 0; color: #374151; font-size: 14px; line-height: 1.5;">
                        {objeto}...
                    </p>
                    
                    <!-- 🎯 ITENS CORRESPONDENTES - DESTAQUE -->
                    {itens_html}
                    
                    <!-- Scores -->
                    <table width="100%" cellpadding="0" cellspacing="0" style="margin-top: 12px;">
                        <tr>
                            <td>
                                <span style="display: inline-block; padding: 4px 8px; background-color: #fff7ed; color: {relevance_color}; font-size: 12px; font-weight: 600; border-radius: 4px;">
                                    🔥 Relevância: {relevance}/100
                                </span>
                                <span style="display: inline-block; padding: 4px 8px; background-color: #ecfdf5; color: {quality_color}; font-size: 12px; font-weight: 600; border-radius: 4px; margin-left: 8px;">
                                    🔒 Qualidade: {quality}/100
                                </span>
                            </td>
                        </tr>
                    </table>
                    
                    <!-- Botão -->
                    <table width="100%" cellpadding="0" cellspacing="0" style="margin-top: 16px;">
                        <tr>
                            <td>
                                {self._gerar_botao_link(link, link_valido, numero)}
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
        '''
    
    def _gerar_botao_link(self, link: str, link_valido: bool, numero: str) -> str:
        """
        🔒 FILTRO RIGOROSO: Apenas botão azul "Ver Edital"
        
        Como o filtro rigoroso garante que só chegam editais com link funcional,
        sempre mostramos o botão azul de acesso direto.
        """
        return f'''
            <a href="{link}" target="_blank" style="display: inline-block; padding: 10px 20px; background-color: #2563eb; color: #ffffff; text-decoration: none; font-size: 14px; font-weight: 600; border-radius: 6px;">
                Ver Edital →
            </a>
        '''
    
    def _gerar_template_teste(self) -> str:
        """
        Gera template HTML para email de teste.
        """
        return f'''
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
</head>
<body style="margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f5f5f5;">
    <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f5f5f5; padding: 20px 0;">
        <tr>
            <td align="center">
                <table width="500" cellpadding="0" cellspacing="0" style="background-color: #ffffff; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
                    <tr>
                        <td style="background: linear-gradient(135deg, #059669 0%, #10b981 100%); padding: 30px; border-radius: 8px 8px 0 0; text-align: center;">
                            <h1 style="color: #ffffff; margin: 0; font-size: 24px;">
                                ✅ Configuração OK!
                            </h1>
                        </td>
                    </tr>
                    <tr>
                        <td style="padding: 30px; text-align: center;">
                            <p style="margin: 0; color: #374151; font-size: 16px; line-height: 1.6;">
                                O sistema de alertas está configurado corretamente.<br><br>
                                Você receberá notificações de novas oportunidades<br>
                                baseadas nos seus termos de busca salvos.
                            </p>
                            <p style="margin: 20px 0 0 0; color: #6b7280; font-size: 14px;">
                                <strong>Data do teste:</strong> {datetime.now().strftime("%d/%m/%Y %H:%M")}
                            </p>
                        </td>
                    </tr>
                    <tr>
                        <td style="padding: 20px; background-color: #f8fafc; border-top: 1px solid #e2e8f0; border-radius: 0 0 8px 8px; text-align: center;">
                            <p style="margin: 0; color: #64748b; font-size: 12px;">
                                GSM - Buscador de Editais<br>
                                Grupo Smart Medical
                            </p>
                        </td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>
</body>
</html>
        '''


    def get_status(self) -> Dict:
        """
        Retorna status da configuração do serviço de email.
        Compatibilidade com sistema de notificações existente.
        """
        api_key = os.environ.get('RESEND_API_KEY', '')
        configurado = bool(api_key and len(api_key) > 10)
        
        return {
            "configurado": configurado,
            "provider": "Resend",
            "sender": self.sender,
            "reply_to": self.reply_to,
            "api_key_status": "configurada" if configurado else "não configurada",
            "api_key_preview": f"{api_key[:8]}..." if configurado else "vazia"
        }
    
    async def enviar_alerta_licitacoes(
        self, 
        destinatario: str, 
        palavra_chave: str, 
        licitacoes: List[Dict],
        nome_alerta: str = None
    ) -> Dict:
        """
        Método de compatibilidade com sistema de notificações existente.
        Converte formato antigo para novo e envia email.
        
        Args:
            destinatario: Email do destinatário
            palavra_chave: Termo de busca (usado como termo)
            licitacoes: Lista de licitações no formato antigo
            nome_alerta: Nome do alerta (opcional)
            
        Returns:
            Dict com status do envio
        """
        # Converter licitações do formato antigo para o novo
        editais_convertidos = []
        for lic in licitacoes:
            editais_convertidos.append({
                "orgao": lic.get("orgao", "N/A"),
                "numero_processo": lic.get("numero_processo", "N/A"),
                "modalidade": lic.get("modalidade", "Pregão"),
                "objeto": lic.get("objeto", lic.get("titulo", "N/A")),
                "status_oportunidade": "ATIVA",
                "relevance_score": lic.get("relevance_score", 50),
                "quality_score": lic.get("quality_score", 70),
                "link_edital": lic.get("link_origem", lic.get("link_edital", "#")),
                "itens_correspondentes": lic.get("itens_correspondentes", [])
            })
        
        # Verificar se API está configurada
        api_key = os.environ.get('RESEND_API_KEY', '')
        if not api_key or len(api_key) < 10:
            # Modo mock - apenas log
            logger.info(f"📧 [MOCK] Email para {destinatario}: {len(editais_convertidos)} editais de '{palavra_chave}'")
            return {
                "status": "mocked",
                "message": f"Email mockado (sem API key) para {destinatario}",
                "editais_enviados": len(editais_convertidos)
            }
        
        # Enviar usando método principal
        return await self.enviar_alerta(destinatario, palavra_chave, editais_convertidos)


# Singleton
_email_service = None

def get_email_service() -> EmailService:
    global _email_service
    if _email_service is None:
        _email_service = EmailService()
    return _email_service
