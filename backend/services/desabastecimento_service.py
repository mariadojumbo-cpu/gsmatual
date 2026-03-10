"""
Serviço de Desabastecimento - Radar ANVISA v2
==============================================
Usa Gemini para analisar alertas da ANVISA e gerar dados
estruturados sobre medicamentos em risco.

Campos estruturados:
- medicamento_detectado: nome comercial / produto
- principio_ativo: princípio ativo / substância
- tipo_alerta: classificação detalhada
- gatilhos_regulatorios: RDCs e marcos regulatórios detectados
- indice_oportunidade: 0-100% baseado em scoring multi-fator
"""

import os
import logging
import hashlib
from datetime import datetime, timezone
from typing import List, Dict
from motor.motor_asyncio import AsyncIOMotorDatabase

logger = logging.getLogger(__name__)

COLLECTION = 'anvisa_alertas'

# ============================================================
# GATILHOS REGULATÓRIOS - Regras de negócio do setor farmacêutico
# ============================================================
GATILHOS = {
    'importacao_excepcional': {
        'keywords': ['rdc 488', 'importação excepcional', 'indisponibilidade no mercado', 'importação temporária'],
        'peso': 30,
        'label': 'Importação Excepcional (RDC 488)',
    },
    'emergencia_saude': {
        'keywords': ['emergência de saúde pública', 'rdc 203', 'programas públicos', 'esocial saúde', 'crise sanitária'],
        'peso': 25,
        'label': 'Emergência Saúde Pública (RDC 203)',
    },
    'interrupcao_fabricacao': {
        'keywords': ['interrupção de fabricação', 'interrupção fabricação', 'suspensão de fabricação', 'parada de produção', 'fábrica interditada'],
        'peso': 30,
        'label': 'Interrupção de Fabricação',
    },
    'desabastecimento': {
        'keywords': ['desabastecimento', 'falta de medicamento', 'falta no mercado', 'ruptura de estoque', 'indisponibilidade', 'medicamento em falta'],
        'peso': 30,
        'label': 'Risco de Desabastecimento',
    },
    'descontinuacao': {
        'keywords': ['descontinuação', 'descontinuado', 'cancelamento de registro', 'registro cancelado', 'saída do mercado'],
        'peso': 25,
        'label': 'Descontinuação / Cancelamento',
    },
    'recolhimento': {
        'keywords': ['recolhimento', 'recall', 'interdição', 'apreensão', 'proibição', 'proíbe'],
        'peso': 20,
        'label': 'Recolhimento / Interdição',
    },
    'judicializacao': {
        'keywords': ['stf', 'tema 500', 'judicialização', 'fornecimento pelo estado', 'mandado judicial', 'ação judicial', 'liminar'],
        'peso': 15,
        'label': 'Judicialização / Demanda Crescente',
    },
    'alerta_seguranca': {
        'keywords': ['farmacovigilância', 'alerta sanitário', 'efeito adverso', 'risco à saúde', 'falsificação', 'falsificado', 'sem registro'],
        'peso': 15,
        'label': 'Alerta de Segurança',
    },
}


def detectar_gatilhos(texto: str) -> List[Dict]:
    """Detecta gatilhos regulatórios no texto."""
    texto_lower = texto.lower()
    encontrados = []
    for key, config in GATILHOS.items():
        for kw in config['keywords']:
            if kw in texto_lower:
                encontrados.append({
                    'id': key,
                    'label': config['label'],
                    'peso': config['peso'],
                    'keyword': kw,
                })
                break  # Um match por gatilho é suficiente
    return encontrados


def calcular_indice_oportunidade(gatilhos: List[Dict], risco: str, oportunidade: str, licitacoes_encontradas: int = 0) -> int:
    """Calcula índice de oportunidade 0-100 baseado em múltiplos fatores."""
    score = 10  # Base mínima para qualquer alerta ANVISA

    # Soma dos pesos dos gatilhos (max ~80)
    for g in gatilhos:
        score += g['peso']

    # Bônus por risco
    if risco == 'ALTO':
        score += 10
    elif risco == 'MEDIO':
        score += 5

    # Bônus por oportunidade classificada
    if oportunidade == 'Importação':
        score += 10
    elif oportunidade == 'Licitação provável':
        score += 5

    # Bônus por licitações ativas encontradas
    if licitacoes_encontradas > 0:
        score += min(licitacoes_encontradas * 3, 15)

    return min(score, 100)


class DesabastecimentoService:

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.collection = db[COLLECTION]

    async def processar_alertas(self, alertas_brutos: List[Dict]) -> List[Dict]:
        """Processa alertas brutos do scraper, analisa com IA e salva."""
        if not alertas_brutos:
            return []

        # Dedup por título
        vistos = set()
        unicos = []
        for a in alertas_brutos:
            key = hashlib.md5(a['titulo'].encode()).hexdigest()
            if key not in vistos:
                vistos.add(key)
                unicos.append(a)

        # Analisar com Gemini
        analisados = await self._analisar_com_ia(unicos)

        # Enriquecer com gatilhos regulatórios e índice
        for item in analisados:
            texto_completo = f"{item.get('titulo','')} {item.get('descricao','')} {item.get('situacao','')}"
            item['gatilhos'] = detectar_gatilhos(texto_completo)
            item['indice_oportunidade'] = calcular_indice_oportunidade(
                item['gatilhos'], item.get('risco', 'BAIXO'), item.get('oportunidade', 'Monitorar')
            )

        # Salvar no MongoDB
        salvos = 0
        for item in analisados:
            item_id = hashlib.md5(item['titulo'].encode()).hexdigest()
            item['_hash'] = item_id
            item['atualizado_em'] = datetime.now(timezone.utc).isoformat()

            await self.collection.update_one(
                {'_hash': item_id},
                {'$set': item},
                upsert=True
            )
            salvos += 1

        logger.info(f"Desabastecimento: {salvos} alertas processados e salvos")
        return analisados

    async def _analisar_com_ia(self, alertas: List[Dict]) -> List[Dict]:
        """Usa Gemini para analisar os alertas e extrair dados estruturados."""
        try:
            from emergentintegrations.llm.chat import LlmChat, UserMessage
            from dotenv import load_dotenv
            load_dotenv()

            api_key = os.environ.get('EMERGENT_LLM_KEY', '')
            if not api_key:
                logger.warning("EMERGENT_LLM_KEY não configurada, usando análise por keywords")
                return self._analise_keywords(alertas)

            chat = LlmChat(
                api_key=api_key,
                session_id=f"anvisa-{datetime.now().strftime('%Y%m%d%H%M')}",
                system_message="""Você é um especialista em regulação farmacêutica brasileira, mercado de saúde pública e importação de medicamentos.

Sua tarefa: analisar alertas da ANVISA e extrair dados ESTRUTURADOS para cada um.

Para CADA alerta, retorne um objeto JSON com:

1. "medicamento_detectado": Nome comercial ou nome do produto/dispositivo afetado.
   - Ex: "Enoxaparina Clexane", "Luvas Mucambo", "Suplemento Gecaps Power", "Caneta Ozempic"
   - Se for genérico sem marca, use a categoria: "Canetas emagrecedoras", "Sutura de nylon"
   - NUNCA retorne "N/A", "Diversos" ou "Medicamentos"

2. "principio_ativo": O princípio ativo ou substância química.
   - Ex: "Enoxaparina sódica", "Semaglutida", "Carbamazepina", "Nylon cirúrgico"
   - Se for dispositivo médico ou alimento, use a categoria técnica: "Poliéster cirúrgico", "Suplemento proteico"
   - Se não for possível determinar, retorne a classe terapêutica: "Anti-inflamatório", "Anticoagulante"

3. "tipo_alerta": Classificação EXATA entre:
   - "interrupção fabricação"
   - "desabastecimento"
   - "descontinuação"
   - "importação excepcional"
   - "recolhimento"
   - "proibição"
   - "alerta segurança"
   - "falsificação"
   - "regulamentação"
   - "informativo"

4. "situacao": Resumo curto do que está acontecendo (máximo 10 palavras)

5. "risco": ALTO, MEDIO ou BAIXO:
   - ALTO: desabastecimento, interrupção, proibição, recolhimento obrigatório
   - MEDIO: alerta segurança, recolhimento preventivo, irregularidade
   - BAIXO: informativo, consulta pública, regulamentação

6. "oportunidade": Classificar como:
   - "Importação" → falta/descontinuação/interrupção → pode importar
   - "Licitação provável" → recolhimento/proibição → órgãos precisarão substituir
   - "Demanda pública crítica" → emergência saúde/judicialização → demanda crescente
   - "Monitorar" → informativo, sem ação imediata

Responda APENAS em JSON array puro, sem markdown. Exemplo:
[{"medicamento_detectado":"Enoxaparina Clexane","principio_ativo":"Enoxaparina sódica","tipo_alerta":"interrupção fabricação","situacao":"fábrica suspendeu produção temporariamente","risco":"ALTO","oportunidade":"Importação"},{"medicamento_detectado":"Luvas Mucambo","principio_ativo":"Látex natural","tipo_alerta":"recolhimento","situacao":"lotes com defeito recolhidos","risco":"MEDIO","oportunidade":"Licitação provável"}]"""
            ).with_model("gemini", "gemini-2.5-flash")

            # Montar texto dos alertas COM descrição para melhor contexto
            textos = []
            for i, a in enumerate(alertas[:20]):
                desc = a.get('descricao', '')
                desc_part = f" | Resumo: {desc}" if desc else ''
                cat = a.get('categoria', '')
                cat_part = f" | Categoria: {cat}" if cat else ''
                textos.append(f"{i+1}. [{a.get('tipo_alerta','')}] {a['titulo']}{cat_part}{desc_part}")

            prompt = f"Analise estes {len(textos)} alertas ANVISA. Extraia medicamento, princípio ativo e classifique cada um:\n\n" + "\n".join(textos)

            response = await chat.send_message(UserMessage(text=prompt))

            # Parse JSON da resposta
            import json
            json_match = response
            if '```json' in response:
                json_match = response.split('```json')[1].split('```')[0]
            elif '```' in response:
                json_match = response.split('```')[1].split('```')[0]
            start = json_match.find('[')
            end = json_match.rfind(']') + 1
            if start >= 0 and end > start:
                dados_ia = json.loads(json_match[start:end])
            else:
                logger.warning("Gemini não retornou JSON válido, usando keywords")
                return self._analise_keywords(alertas)

            # Mesclar dados da IA com alertas originais
            resultado = []
            for i, alerta in enumerate(alertas[:20]):
                ia = dados_ia[i] if i < len(dados_ia) else {}

                med = ia.get('medicamento_detectado', '') or ''
                if not med or med in ('N/A', 'Diversos', 'Medicamentos', '-'):
                    med = self._extrair_medicamento(alerta['titulo'])

                pa = ia.get('principio_ativo', '') or ''
                if not pa or pa in ('N/A', 'Diversos', '-'):
                    pa = med  # fallback para nome do medicamento

                resultado.append({
                    'titulo': alerta['titulo'],
                    'link': alerta.get('link', ''),
                    'descricao': alerta.get('descricao', ''),
                    'data_publicacao': alerta.get('data_publicacao', ''),
                    'categoria': alerta.get('categoria', ''),
                    'fonte': alerta.get('fonte', 'Notícias ANVISA'),
                    # Campos estruturados IA
                    'medicamento_detectado': med,
                    'principio_ativo': pa,
                    'tipo_alerta': ia.get('tipo_alerta', alerta.get('tipo_alerta', 'informativo')),
                    'situacao': ia.get('situacao', alerta.get('palavra_chave', '')),
                    'risco': ia.get('risco', 'MEDIO'),
                    'oportunidade': ia.get('oportunidade', 'Monitorar'),
                    # Compat: manter 'medicamento' para código existente
                    'medicamento': med,
                    'coletado_em': alerta.get('coletado_em', ''),
                })

            return resultado

        except Exception as e:
            logger.error(f"Gemini análise erro: {e}")
            return self._analise_keywords(alertas)

    def _analise_keywords(self, alertas: List[Dict]) -> List[Dict]:
        """Fallback: análise por palavras-chave sem IA."""
        resultado = []
        for alerta in alertas:
            titulo_lower = alerta['titulo'].lower()
            desc_lower = alerta.get('descricao', '').lower()
            texto = f"{titulo_lower} {desc_lower}"
            medicamento = self._extrair_medicamento(alerta['titulo'])

            if any(p in texto for p in ['interrupção', 'descontinua', 'falta', 'desabastecimento', 'indisponibilidade']):
                tipo = 'interrupção fabricação' if 'interrupção' in texto else 'desabastecimento'
                situacao = 'interrupção/falta detectada'
                risco = 'ALTO'
                oportunidade = 'Importação'
            elif 'importação excepcional' in texto:
                tipo = 'importação excepcional'
                situacao = 'importação excepcional autorizada'
                risco = 'ALTO'
                oportunidade = 'Importação'
            elif any(p in texto for p in ['recolhimento', 'recall', 'proíbe', 'proibição', 'interdição', 'apreensão']):
                tipo = 'recolhimento' if 'recolhimento' in texto else 'proibição'
                situacao = 'recolhimento/proibição em curso'
                risco = 'ALTO'
                oportunidade = 'Licitação provável'
            elif any(p in texto for p in ['falsificação', 'falsificado', 'sem registro']):
                tipo = 'falsificação'
                situacao = 'produto irregular detectado'
                risco = 'ALTO'
                oportunidade = 'Licitação provável'
            elif any(p in texto for p in ['suspensão', 'suspenso', 'suspende']):
                tipo = 'alerta segurança'
                situacao = 'suspensão temporária'
                risco = 'MEDIO'
                oportunidade = 'Licitação provável'
            elif any(p in texto for p in ['alerta', 'farmacovigilância', 'risco']):
                tipo = 'alerta segurança'
                situacao = 'alerta sanitário emitido'
                risco = 'MEDIO'
                oportunidade = 'Monitorar'
            else:
                tipo = 'informativo'
                situacao = alerta.get('palavra_chave', 'alerta')
                risco = 'BAIXO'
                oportunidade = 'Monitorar'

            resultado.append({
                'titulo': alerta['titulo'],
                'link': alerta.get('link', ''),
                'descricao': alerta.get('descricao', ''),
                'data_publicacao': alerta.get('data_publicacao', ''),
                'categoria': alerta.get('categoria', ''),
                'fonte': alerta.get('fonte', 'Notícias ANVISA'),
                'medicamento_detectado': medicamento,
                'principio_ativo': medicamento,
                'tipo_alerta': tipo,
                'situacao': situacao,
                'risco': risco,
                'oportunidade': oportunidade,
                'medicamento': medicamento,
                'coletado_em': alerta.get('coletado_em', ''),
            })

        return resultado

    @staticmethod
    def _extrair_medicamento(titulo: str) -> str:
        """Tenta extrair nome do medicamento/produto do título."""
        import re
        patterns = [
            r'[Dd]escontinuação[:\s]+(.+?)(?:\s*[-–]|\s*$)',
            r'falta de (.+?)(?:\s*[-–]|\s*no|\s*$)',
            r'interrupção.*?de (.+?)(?:\s*[-–]|\s*$)',
            r'[Aa]nvisa\s+(?:suspende|proíbe|interdita|recolhe|apreende|determina.*?recolhimento de)\s+(.+?)(?:\s*$)',
            r'recolhimento\s+de\s+(?:lote\s+de\s+)?(.+?)(?:\s*$)',
            r'[Dd]eterminado.*?recolhimento de\s+(?:lote\s+de\s+)?(.+?)(?:\s*$)',
            r'alerta para.*?(?:por|de)\s+(.+?)(?:\s*$)',
        ]
        for p in patterns:
            match = re.search(p, titulo)
            if match:
                result = match.group(1).strip()
                for prefix in ['produtos e interdita ', 'produtos ', 'medidas contra ']:
                    if result.lower().startswith(prefix):
                        result = result[len(prefix):]
                return result[:80]
        clean = re.sub(r'^(?:Anvisa|ANVISA)\s+\w+\s+', '', titulo)
        return clean[:80]

    async def listar_alertas(self, limit: int = 50) -> List[Dict]:
        """Lista alertas do banco, ordenados por índice de oportunidade."""
        cursor = self.collection.find(
            {},
            {'_id': 0, '_hash': 0}
        ).sort([('indice_oportunidade', -1), ('coletado_em', -1)]).limit(limit)
        return await cursor.to_list(length=limit)

    async def estatisticas(self) -> Dict:
        """Estatísticas do radar."""
        total = await self.collection.count_documents({})
        alto = await self.collection.count_documents({'risco': 'ALTO'})
        medio = await self.collection.count_documents({'risco': 'MEDIO'})
        importacao = await self.collection.count_documents({'oportunidade': 'Importação'})
        licitacao = await self.collection.count_documents({'oportunidade': 'Licitação provável'})
        demanda = await self.collection.count_documents({'oportunidade': 'Demanda pública crítica'})

        # Alertas com índice >= 70
        oportunidade_alta = await self.collection.count_documents({'indice_oportunidade': {'$gte': 70}})

        pipeline = [
            {'$group': {'_id': '$tipo_alerta', 'count': {'$sum': 1}}},
            {'$sort': {'count': -1}}
        ]
        por_tipo = {r['_id']: r['count'] for r in await self.collection.aggregate(pipeline).to_list(20)}

        return {
            'total_alertas': total,
            'risco_alto': alto,
            'risco_medio': medio,
            'oportunidades_importacao': importacao,
            'oportunidades_licitacao': licitacao,
            'demanda_publica_critica': demanda,
            'oportunidade_alta': oportunidade_alta,
            'por_tipo': por_tipo
        }
