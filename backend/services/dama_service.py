"""
DAMA IA Service - Processamento Inteligente de Editais (v25.1)
==============================================================

Pipeline de processamento:
1. Extrai texto do PDF do edital
2. Analisa com Gemini 3 Flash (baixa latência)
3. Gera proposta no template DOCX
4. Retorna kit completo

Integração: Gemini 2.5 Flash via Emergent LLM Key
"""

import os
import io
import logging
import tempfile
from typing import Dict, Any, Optional
from dotenv import load_dotenv

# Carregar variáveis de ambiente
load_dotenv()

logger = logging.getLogger(__name__)

# Singleton
_dama_service_instance = None


class DamaService:
    """
    Serviço de processamento de editais com IA
    """
    
    def __init__(self):
        self.api_key = os.environ.get('EMERGENT_LLM_KEY')
        if not self.api_key:
            logger.warning("⚠️ EMERGENT_LLM_KEY não configurada - DAMA IA limitado")
    
    async def processar_edital(
        self,
        pdf_content: bytes,
        docx_template: bytes,
        nome_edital: str
    ) -> Dict[str, Any]:
        """
        Processa um edital PDF e gera kit de licitação
        
        Args:
            pdf_content: Conteúdo do PDF do edital
            docx_template: Template DOCX do timbrado
            nome_edital: Nome do arquivo do edital
            
        Returns:
            Dict com análise, itens, requisitos e proposta DOCX
        """
        try:
            # 1. Extrair texto do PDF
            texto_edital = await self._extrair_texto_pdf(pdf_content)
            
            if not texto_edital or len(texto_edital) < 100:
                return {
                    "analise": "Não foi possível extrair texto do PDF. Verifique se o arquivo não está protegido.",
                    "itens_texto": "",
                    "requisitos_texto": "",
                    "proposta_docx": None
                }
            
            # 2. Analisar com IA
            analise = await self._analisar_com_ia(texto_edital, nome_edital)
            
            # 3. Gerar proposta no template DOCX
            proposta_docx = await self._gerar_proposta_docx(
                docx_template,
                analise
            )
            
            return {
                "analise": analise.get("analise_completa", ""),
                "itens_texto": analise.get("itens", ""),
                "requisitos_texto": analise.get("requisitos", ""),
                "proposta_docx": proposta_docx
            }
            
        except Exception as e:
            logger.error(f"❌ Erro no processamento DAMA: {str(e)}")
            return {
                "analise": f"Erro no processamento: {str(e)}",
                "itens_texto": "",
                "requisitos_texto": "",
                "proposta_docx": None
            }
    
    async def _extrair_texto_pdf(self, pdf_content: bytes) -> str:
        """
        Extrai texto de um PDF usando PyPDF2 ou pdfplumber
        """
        try:
            # Tentar com PyPDF2 primeiro
            try:
                import PyPDF2
                
                pdf_file = io.BytesIO(pdf_content)
                reader = PyPDF2.PdfReader(pdf_file)
                
                texto = ""
                for page in reader.pages:
                    texto += page.extract_text() or ""
                
                if texto.strip():
                    logger.info(f"✅ Extraído {len(texto)} caracteres do PDF com PyPDF2")
                    return texto
                    
            except ImportError:
                logger.warning("PyPDF2 não disponível, tentando alternativa...")
            except Exception as e:
                logger.warning(f"PyPDF2 falhou: {e}")
            
            # Fallback: tentar com pdfplumber
            try:
                import pdfplumber
                
                pdf_file = io.BytesIO(pdf_content)
                texto = ""
                
                with pdfplumber.open(pdf_file) as pdf:
                    for page in pdf.pages:
                        texto += page.extract_text() or ""
                
                if texto.strip():
                    logger.info(f"✅ Extraído {len(texto)} caracteres do PDF com pdfplumber")
                    return texto
                    
            except ImportError:
                logger.warning("pdfplumber não disponível")
            except Exception as e:
                logger.warning(f"pdfplumber falhou: {e}")
            
            return ""
            
        except Exception as e:
            logger.error(f"❌ Erro na extração de texto: {str(e)}")
            return ""
    
    async def _analisar_com_ia(self, texto_edital: str, nome_edital: str) -> Dict[str, str]:
        """
        Analisa o edital usando Gemini 2.5 Flash
        """
        if not self.api_key:
            return {
                "analise_completa": "API Key não configurada. Configure EMERGENT_LLM_KEY para usar a IA.",
                "itens": "",
                "requisitos": ""
            }
        
        try:
            from emergentintegrations.llm.chat import LlmChat, UserMessage
            
            # Limitar texto para evitar tokens excessivos
            texto_limitado = texto_edital[:30000] if len(texto_edital) > 30000 else texto_edital
            
            # Inicializar chat com Gemini
            chat = LlmChat(
                api_key=self.api_key,
                session_id=f"dama_{nome_edital}",
                system_message="""Você é um especialista em análise de editais de licitação do setor de saúde brasileiro.
Sua função é extrair informações estruturadas de editais para auxiliar na elaboração de propostas comerciais.

Forneça análises objetivas e práticas, focando em:
1. ITENS licitados (nome, quantidade, especificações)
2. REQUISITOS de habilitação e qualificação
3. PRAZOS importantes
4. CRITÉRIOS de julgamento

Responda sempre em português brasileiro."""
            ).with_model("gemini", "gemini-2.5-flash")
            
            # Prompt para análise
            prompt = f"""Analise o seguinte edital de licitação e extraia as informações estruturadas:

EDITAL: {nome_edital}

CONTEÚDO:
{texto_limitado}

---

Por favor, forneça:

1. **ITENS LICITADOS** (liste todos os itens com descrição, quantidade e unidade)

2. **REQUISITOS DE HABILITAÇÃO** (documentos necessários, certidões, etc.)

3. **PRAZOS E DATAS IMPORTANTES** (abertura, entrega de propostas, vigência)

4. **CRITÉRIOS DE JULGAMENTO** (menor preço, técnica e preço, etc.)

5. **OBSERVAÇÕES IMPORTANTES** (particularidades do edital, riscos, oportunidades)

Formate a resposta de forma clara e objetiva."""

            # Enviar para análise
            user_message = UserMessage(text=prompt)
            response = await chat.send_message(user_message)
            
            logger.info(f"✅ Análise IA concluída para {nome_edital}")
            
            # Parsear resposta
            return self._parsear_resposta_ia(response)
            
        except Exception as e:
            logger.error(f"❌ Erro na análise IA: {str(e)}")
            return {
                "analise_completa": f"Erro na análise com IA: {str(e)}",
                "itens": "",
                "requisitos": ""
            }
    
    def _parsear_resposta_ia(self, resposta: str) -> Dict[str, str]:
        """
        Parseia a resposta da IA em seções estruturadas
        """
        # Extrair seções da resposta
        itens = ""
        requisitos = ""
        
        # Tentar extrair seção de itens
        if "ITENS LICITADOS" in resposta.upper():
            try:
                inicio = resposta.upper().find("ITENS LICITADOS")
                fim = resposta.upper().find("REQUISITOS", inicio)
                if fim == -1:
                    fim = len(resposta)
                itens = resposta[inicio:fim].strip()
            except:
                pass
        
        # Tentar extrair seção de requisitos
        if "REQUISITOS" in resposta.upper():
            try:
                inicio = resposta.upper().find("REQUISITOS")
                fim = resposta.upper().find("PRAZOS", inicio)
                if fim == -1:
                    fim = len(resposta)
                requisitos = resposta[inicio:fim].strip()
            except:
                pass
        
        return {
            "analise_completa": resposta,
            "itens": itens,
            "requisitos": requisitos
        }
    
    async def _gerar_proposta_docx(
        self,
        template_content: bytes,
        analise: Dict[str, str]
    ) -> Optional[bytes]:
        """
        Gera documento DOCX da proposta usando o template
        """
        try:
            from docx import Document
            
            # Carregar template
            template_file = io.BytesIO(template_content)
            doc = Document(template_file)
            
            # Substituir tags no documento
            texto_dama = analise.get("analise_completa", "")
            
            # Processar parágrafos
            for paragraph in doc.paragraphs:
                if "{{TEXTO_DAMA}}" in paragraph.text:
                    paragraph.text = paragraph.text.replace("{{TEXTO_DAMA}}", texto_dama)
            
            # Processar tabelas
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        if "{{TEXTO_DAMA}}" in cell.text:
                            cell.text = cell.text.replace("{{TEXTO_DAMA}}", texto_dama)
            
            # Salvar documento
            output = io.BytesIO()
            doc.save(output)
            output.seek(0)
            
            logger.info("✅ Proposta DOCX gerada com sucesso")
            return output.getvalue()
            
        except ImportError:
            logger.error("❌ python-docx não instalado")
            return None
        except Exception as e:
            logger.error(f"❌ Erro ao gerar DOCX: {str(e)}")
            return None


def get_dama_service() -> DamaService:
    """
    Retorna instância singleton do DamaService
    """
    global _dama_service_instance
    
    if _dama_service_instance is None:
        _dama_service_instance = DamaService()
    
    return _dama_service_instance
