"""
Serviço de Esclarecimento - Gera texto técnico para informar órgão público
sobre desabastecimento de medicamento e oferta de produto importado.

Integra com:
- Dados ANVISA (medicamento em desabastecimento + link prova documental)
- Dados da empresa cadastrada (razão social, CNPJ, etc.)
- Gemini para geração do texto técnico
"""

import os
import logging
from datetime import datetime, timezone
from typing import Dict, Optional

logger = logging.getLogger(__name__)


async def gerar_esclarecimento(
    medicamento: str,
    principio_ativo: str,
    situacao: str,
    link_prova: str,
    tipo_alerta: str,
    empresa: Dict,
    edital_info: Optional[Dict] = None,
    vigencia_context: Optional[str] = None,
) -> Dict:
    """
    Gera texto de esclarecimento técnico para órgão público.
    
    Args:
        medicamento: Nome do medicamento em desabastecimento
        principio_ativo: Princípio ativo
        situacao: Situação do desabastecimento
        link_prova: URL da publicação oficial ANVISA/DOU
        tipo_alerta: Tipo (desabastecimento, importação excepcional, etc.)
        empresa: Dados da empresa (name, cnpj, address, phone, email)
        edital_info: Info do edital (opcional - orgao, numero, objeto)
    
    Returns:
        Dict com texto gerado e metadados
    """
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        from dotenv import load_dotenv
        load_dotenv()

        api_key = os.environ.get('EMERGENT_LLM_KEY', '')
        if not api_key:
            return _gerar_template_fixo(medicamento, principio_ativo, situacao, link_prova, tipo_alerta, empresa, edital_info)

        chat = LlmChat(
            api_key=api_key,
            session_id=f"esclarecimento-{datetime.now().strftime('%Y%m%d%H%M')}",
            system_message="""Você é um advogado especialista em licitações públicas e regulação farmacêutica brasileira.

Você é um advogado especialista em licitações públicas e regulação farmacêutica brasileira.

Sua tarefa é gerar um TEXTO DE ESCLARECIMENTO formal para ser apresentado a um órgão público em processo licitatório.

CONTEXTO: O medicamento solicitado no edital está em situação de desabastecimento/descontinuação no mercado nacional, conforme publicação oficial da ANVISA ou DOU. A empresa participante da licitação oferecerá produto importado como alternativa.

REGRA CRÍTICA DE VIGÊNCIA NORMATIVA (DAMA):
- Cite APENAS resoluções CMED/ANVISA que estejam VIGENTES.
- NUNCA cite resoluções com status "caduca" ou "revogada" como base legal.
- Se uma resolução estiver caduca/revogada, substitua pela norma vigente equivalente.

O texto deve:
1. Ser formal, técnico e respeitoso
2. Citar a publicação oficial (link ANVISA/DOU) como prova documental
3. Informar que o produto nacional está indisponível
4. Informar que a empresa oferecerá produto importado equivalente
5. Mencionar a base legal (Lei 14.133/2021, RDC 488 ou RDC 203 quando aplicável)
6. Incluir APENAS normas VIGENTES conforme lista de vigência fornecida
7. Incluir dados da empresa (razão social, CNPJ)
8. Ter entre 300-500 palavras
9. Usar formato de carta/ofício com data, destinatário e assinatura

Responda APENAS com o texto do esclarecimento, sem markdown."""
        ).with_model("gemini", "gemini-2.5-flash")

        empresa_nome = empresa.get('name', '')
        empresa_cnpj = empresa.get('cnpj', '')
        empresa_endereco = empresa.get('address', '')
        empresa_phone = empresa.get('phone', '')
        empresa_email = empresa.get('email', '')

        edital_str = ''
        if edital_info:
            edital_str = f"""
Edital: {edital_info.get('numero', 'N/A')}
Órgão: {edital_info.get('orgao', 'N/A')}
Objeto: {edital_info.get('objeto', 'N/A')}"""

        vigencia_str = ''
        if vigencia_context:
            vigencia_str = f"""

VIGÊNCIA NORMATIVA (DAMA - Lista atualizada de resoluções CMED):
{vigencia_context}
IMPORTANTE: Use APENAS as normas marcadas como "vigente" ou "vigente com alterações". NÃO cite normas marcadas como BLOQUEADA."""

        prompt = f"""Gere um Texto de Esclarecimento formal com os seguintes dados:

MEDICAMENTO EM DESABASTECIMENTO:
- Nome: {medicamento}
- Princípio Ativo: {principio_ativo}
- Situação: {situacao}
- Tipo do Alerta: {tipo_alerta}
- Link da Publicação Oficial (Prova Documental): {link_prova}

EMPRESA PARTICIPANTE:
- Razão Social: {empresa_nome}
- CNPJ: {empresa_cnpj}
- Endereço: {empresa_endereco}
- Telefone: {empresa_phone}
- E-mail: {empresa_email}
{edital_str}{vigencia_str}

Data: {datetime.now().strftime('%d de %B de %Y').replace('January', 'janeiro').replace('February', 'fevereiro').replace('March', 'março').replace('April', 'abril').replace('May', 'maio').replace('June', 'junho').replace('July', 'julho').replace('August', 'agosto').replace('September', 'setembro').replace('October', 'outubro').replace('November', 'novembro').replace('December', 'dezembro')}

Gere o texto completo do esclarecimento."""

        response = await chat.send_message(UserMessage(text=prompt))

        return {
            'texto': response.strip(),
            'medicamento': medicamento,
            'principio_ativo': principio_ativo,
            'link_prova': link_prova,
            'empresa': empresa_nome,
            'empresa_cnpj': empresa_cnpj,
            'gerado_em': datetime.now(timezone.utc).isoformat(),
            'gerado_por': 'gemini',
        }

    except Exception as e:
        logger.error(f"Erro ao gerar esclarecimento com IA: {e}")
        return _gerar_template_fixo(medicamento, principio_ativo, situacao, link_prova, tipo_alerta, empresa, edital_info)


def _gerar_template_fixo(
    medicamento, principio_ativo, situacao, link_prova, tipo_alerta, empresa, edital_info
) -> Dict:
    """Template fixo de fallback quando Gemini não está disponível."""
    from datetime import datetime
    
    meses = ['janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro']
    hoje = datetime.now()
    data_str = f"{hoje.day} de {meses[hoje.month-1]} de {hoje.year}"
    
    empresa_nome = empresa.get('name', '[EMPRESA]')
    empresa_cnpj = empresa.get('cnpj', '[CNPJ]')
    empresa_endereco = empresa.get('address', '[ENDEREÇO]')
    empresa_phone = empresa.get('phone', '')
    empresa_email = empresa.get('email', '')

    edital_ref = ''
    orgao_dest = 'Ao Pregoeiro/Comissão de Licitação'
    if edital_info:
        if edital_info.get('orgao'):
            orgao_dest = f"Ao {edital_info['orgao']}"
        if edital_info.get('numero'):
            edital_ref = f"\nRef.: Pregão Eletrônico nº {edital_info['numero']}"

    texto = f"""{empresa_nome}
CNPJ: {empresa_cnpj}
{empresa_endereco}

{data_str}

{orgao_dest}{edital_ref}

ESCLARECIMENTO TÉCNICO - DESABASTECIMENTO DE {medicamento.upper()}

Prezados Senhores,

A empresa {empresa_nome}, inscrita no CNPJ nº {empresa_cnpj}, vem respeitosamente apresentar o presente ESCLARECIMENTO TÉCNICO referente ao medicamento {medicamento} ({principio_ativo}), objeto do certame em referência.

1. DO DESABASTECIMENTO

Informamos que o medicamento {medicamento} ({principio_ativo}) encontra-se em situação de {situacao}, conforme publicação oficial da Agência Nacional de Vigilância Sanitária (ANVISA), disponível no seguinte endereço eletrônico:

{link_prova}

2. DA OFERTA DE PRODUTO IMPORTADO

Em razão da indisponibilidade do produto de fabricação nacional, e com fundamento na Lei Federal nº 14.133/2021 e na Resolução da Diretoria Colegiada (RDC) nº 488 da ANVISA, que autoriza a importação excepcional de medicamentos em casos de desabastecimento, a empresa {empresa_nome} se propõe a fornecer produto importado equivalente, devidamente autorizado pela ANVISA.

3. DA BASE LEGAL

A oferta de produto importado encontra respaldo na:
- Lei Federal nº 14.133/2021, Art. 41, que assegura o princípio da competitividade;
- RDC nº 488/2021 da ANVISA, que regulamenta a importação excepcional de medicamentos;
- Princípio da supremacia do interesse público, visando garantir o abastecimento e a continuidade do atendimento à população.

4. DA DOCUMENTAÇÃO COMPROBATÓRIA

Segue anexa a publicação oficial da ANVISA que comprova a situação de desabastecimento do produto em questão, servindo como prova documental para fins de esclarecimento junto a este órgão público.

Colocamo-nos à disposição para quaisquer esclarecimentos adicionais.

Atenciosamente,

{empresa_nome}
CNPJ: {empresa_cnpj}"""

    if empresa_phone:
        texto += f"\nTelefone: {empresa_phone}"
    if empresa_email:
        texto += f"\nE-mail: {empresa_email}"

    return {
        'texto': texto,
        'medicamento': medicamento,
        'principio_ativo': principio_ativo,
        'link_prova': link_prova,
        'empresa': empresa_nome,
        'empresa_cnpj': empresa_cnpj,
        'gerado_em': datetime.now(timezone.utc).isoformat(),
        'gerado_por': 'template',
    }
