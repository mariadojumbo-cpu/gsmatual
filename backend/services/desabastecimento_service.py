"""
Serviço de Desabastecimento - Janela de Importação v3
=====================================================
Processa alertas coletados do scraper (ANVISA + DOU + Votos),
usa Gemini para extrair nome do medicamento e detectar janelas
de importação.

Fluxo regulatório implementado:
1. Detecta descontinuidade/desabastecimento
2. Classifica o tipo de janela (RDC 488, RDC 203, etc.)
3. Atribui índice de oportunidade (0-100%)
4. Cruza com licitações no PNCP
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
# GATILHOS REGULATÓRIOS
# ============================================================
GATILHOS = {
    'importacao_excepcional': {
        'keywords': ['rdc 488', 'importação excepcional', 'importação em caráter excepcional', 'importação temporária', 'importação sem registro', 'indisponibilidade no mercado'],
        'peso': 35,
        'label': 'Importação Excepcional (RDC 488)',
    },
    'emergencia_saude': {
        'keywords': ['emergência de saúde pública', 'rdc 203', 'programas públicos', 'crise sanitária'],
        'peso': 30,
        'label': 'Emergência Saúde Pública (RDC 203)',
    },
    'interrupcao_fabricacao': {
        'keywords': ['interrupção de fabricação', 'interrupção fabricação', 'suspensão de fabricação', 'parada de produção', 'fábrica interditada'],
        'peso': 30,
        'label': 'Interrupção de Fabricação',
    },
    'desabastecimento': {
        'keywords': ['desabastecimento', 'falta de medicamento', 'falta no mercado', 'ruptura de estoque', 'medicamento em falta'],
        'peso': 30,
        'label': 'Risco de Desabastecimento',
    },
    'descontinuacao': {
        'keywords': ['descontinuação', 'descontinuidade', 'descontinuado', 'cancelamento de registro', 'registro cancelado', 'saída do mercado'],
        'peso': 25,
        'label': 'Descontinuação / Cancelamento',
    },
    'recolhimento': {
        'keywords': ['recolhimento', 'recall', 'interdição', 'apreensão', 'proibição', 'proíbe'],
        'peso': 20,
        'label': 'Recolhimento / Interdição',
    },
    'judicializacao': {
        'keywords': ['stf', 'tema 500', 'judicialização', 'fornecimento pelo estado', 'mandado judicial', 'liminar'],
        'peso': 15,
        'label': 'Judicialização / Demanda Crescente',
    },
    'falsificacao': {
        'keywords': ['falsificação', 'falsificado', 'sem registro', 'irregular'],
        'peso': 20,
        'label': 'Produto Irregular / Falsificado',
    },
}


def detectar_gatilhos(texto: str) -> List[Dict]:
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
                break
    return encontrados


def calcular_indice(gatilhos, risco, oportunidade, licitacoes=0):
    score = 10
    for g in gatilhos:
        score += g['peso']
    if risco == 'ALTO':
        score += 10
    elif risco == 'MEDIO':
        score += 5
    if oportunidade == 'Importação':
        score += 10
    elif oportunidade == 'Licitação provável':
        score += 5
    elif oportunidade == 'Demanda pública crítica':
        score += 8
    if licitacoes > 0:
        score += min(licitacoes * 3, 15)
    return min(score, 100)


class DesabastecimentoService:

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.collection = db[COLLECTION]

    async def processar_alertas(self, alertas_brutos: List[Dict]) -> List[Dict]:
        if not alertas_brutos:
            return []

        vistos = set()
        unicos = []
        for a in alertas_brutos:
            key = hashlib.md5(a['titulo'].encode()).hexdigest()
            if key not in vistos:
                vistos.add(key)
                unicos.append(a)

        analisados = await self._analisar_com_ia(unicos)

        for item in analisados:
            texto = f"{item.get('titulo','')} {item.get('descricao','')} {item.get('situacao','')}"
            item['gatilhos'] = detectar_gatilhos(texto)
            item['indice_oportunidade'] = calcular_indice(
                item['gatilhos'], item.get('risco', 'BAIXO'), item.get('oportunidade', 'Monitorar')
            )

        salvos = 0
        for item in analisados:
            item_id = hashlib.md5(item['titulo'].encode()).hexdigest()
            item['_hash'] = item_id
            item['atualizado_em'] = datetime.now(timezone.utc).isoformat()
            await self.collection.update_one(
                {'_hash': item_id}, {'$set': item}, upsert=True
            )
            salvos += 1

        logger.info(f"Desabastecimento: {salvos} alertas salvos")
        return analisados

    async def _analisar_com_ia(self, alertas: List[Dict]) -> List[Dict]:
        try:
            from emergentintegrations.llm.chat import LlmChat, UserMessage
            from dotenv import load_dotenv
            load_dotenv()

            api_key = os.environ.get('EMERGENT_LLM_KEY', '')
            if not api_key:
                return self._analise_keywords(alertas)

            chat = LlmChat(
                api_key=api_key,
                session_id=f"anvisa-{datetime.now().strftime('%Y%m%d%H%M')}",
                system_message="""Você é um especialista em regulação farmacêutica brasileira e importação de medicamentos.

CONTEXTO: O sistema monitora a ANVISA e o DOU para detectar JANELAS DE IMPORTAÇÃO.
Uma "janela de importação" se abre quando:
- Um medicamento é descontinuado ou tem fabricação interrompida
- A ANVISA publica uma RDC autorizando importação excepcional (RDC 488, RDC 203)
- Há risco de desabastecimento no SUS
- Um pregão fracassou por falta de fornecedores

Sua tarefa: Para CADA alerta, extraia:

1. "medicamento_detectado": Nome EXATO do medicamento/produto afetado.
   - Use nome comercial + princípio ativo quando disponível
   - Ex: "Enoxaparina Clexane", "Nevirapina", "Imunoglobulina Humana"
   - Se for produto médico-hospitalar: "Cateter venoso central", "Sutura nylon"
   - NUNCA retorne "N/A", "Diversos" ou "Vários"

2. "principio_ativo": Princípio ativo (INN/DCB).
   - Ex: "Enoxaparina sódica", "Nevirapina", "Imunoglobulina G humana"
   - Para dispositivos: use categoria técnica

3. "tipo_alerta": EXATAMENTE um de:
   - "importação excepcional" → ANVISA autorizou importação sem registro
   - "desabastecimento" → falta confirmada ou iminente
   - "descontinuação" → fabricante comunicou saída do mercado
   - "interrupção fabricação" → parada temporária de produção
   - "recolhimento" → produto recolhido do mercado
   - "proibição" → produto proibido/interditado
   - "alerta segurança" → farmacovigilância/evento adverso
   - "regulamentação" → mudança de norma/regra
   - "informativo" → notícia geral

4. "situacao": Resumo curto (máx 15 palavras)

5. "risco": ALTO / MEDIO / BAIXO
   - ALTO: desabastecimento confirmado, importação excepcional autorizada, proibição, interrupção fabricação
   - MEDIO: risco de falta, recolhimento, descontinuação anunciada
   - BAIXO: informativo, consulta pública

6. "oportunidade": EXATAMENTE um de:
   - "Importação" → janela de importação aberta ou provável
   - "Licitação provável" → órgãos precisarão substituir via licitação
   - "Demanda pública crítica" → judicialização/emergência = demanda crescente SUS
   - "Monitorar" → sem ação imediata

7. "janela_importacao": true/false — marcar TRUE se:
   - O texto menciona autorização de importação excepcional
   - O texto menciona RDC 488 ou RDC 203
   - Há desabastecimento + sem substituto nacional
   - Há descontinuação definitiva de fabricante único

8. "motivo_janela": Se janela_importacao=true, explicar o motivo em 1 frase.
   Ex: "Importação excepcional autorizada por RDC 488 devido à falta de fabricante nacional"

Responda APENAS em JSON array puro. Exemplo:
[{"medicamento_detectado":"Nevirapina","principio_ativo":"Nevirapina","tipo_alerta":"importação excepcional","situacao":"ANVISA autorizou importação sem registro por desabastecimento","risco":"ALTO","oportunidade":"Importação","janela_importacao":true,"motivo_janela":"Importação excepcional autorizada por falta de fabricante com registro ativo"}]"""
            ).with_model("gemini", "gemini-2.5-flash")

            textos = []
            for i, a in enumerate(alertas[:25]):
                desc = a.get('descricao', '')
                fonte = a.get('fonte', '')
                cat = a.get('categoria', '')
                parts = [f'{i+1}. [{fonte}]']
                if cat:
                    parts.append(f'[{cat}]')
                parts.append(a['titulo'])
                if desc:
                    parts.append(f'| {desc[:200]}')
                textos.append(' '.join(parts))

            prompt = f"Analise {len(textos)} alertas coletados da ANVISA e DOU. Identifique o MEDICAMENTO e se há JANELA DE IMPORTAÇÃO:\n\n" + "\n".join(textos)

            response = await chat.send_message(UserMessage(text=prompt))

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
                return self._analise_keywords(alertas)

            resultado = []
            for i, alerta in enumerate(alertas[:25]):
                ia = dados_ia[i] if i < len(dados_ia) else {}

                med = ia.get('medicamento_detectado', '') or ''
                if not med or med in ('N/A', 'Diversos', 'Medicamentos', '-', 'Vários'):
                    med = self._extrair_medicamento(alerta['titulo'])

                pa = ia.get('principio_ativo', '') or ''
                if not pa or pa in ('N/A', 'Diversos', '-'):
                    pa = med

                resultado.append({
                    'titulo': alerta['titulo'],
                    'link': alerta.get('link', ''),
                    'descricao': alerta.get('descricao', ''),
                    'data_publicacao': alerta.get('data_publicacao', ''),
                    'categoria': alerta.get('categoria', ''),
                    'fonte': alerta.get('fonte', ''),
                    'medicamento_detectado': med,
                    'principio_ativo': pa,
                    'tipo_alerta': ia.get('tipo_alerta', alerta.get('tipo_alerta', 'informativo')),
                    'situacao': ia.get('situacao', alerta.get('palavra_chave', '')),
                    'risco': ia.get('risco', 'MEDIO'),
                    'oportunidade': ia.get('oportunidade', 'Monitorar'),
                    'janela_importacao': ia.get('janela_importacao', False),
                    'motivo_janela': ia.get('motivo_janela', ''),
                    'medicamento': med,
                    'coletado_em': alerta.get('coletado_em', ''),
                })

            return resultado

        except Exception as e:
            logger.error(f"Gemini análise erro: {e}")
            return self._analise_keywords(alertas)

    def _analise_keywords(self, alertas: List[Dict]) -> List[Dict]:
        resultado = []
        for alerta in alertas:
            texto = f"{alerta['titulo'].lower()} {alerta.get('descricao','').lower()}"
            medicamento = self._extrair_medicamento(alerta['titulo'])

            is_import = any(kw in texto for kw in ['importação excepcional', 'rdc 488', 'rdc 203', 'importação sem registro'])
            is_desab = any(kw in texto for kw in ['desabastecimento', 'falta', 'ruptura', 'indisponibilidade'])
            is_interr = any(kw in texto for kw in ['interrupção', 'suspensão fabricação', 'parada produção'])
            is_desc = any(kw in texto for kw in ['descontinuação', 'descontinuado', 'cancelamento registro'])
            is_recolh = any(kw in texto for kw in ['recolhimento', 'recall', 'proíbe', 'proibição', 'interdição', 'apreensão'])

            if is_import:
                tipo, sit, risco, oport = 'importação excepcional', 'importação excepcional autorizada', 'ALTO', 'Importação'
                janela, motivo = True, 'Autorização de importação excepcional detectada'
            elif is_desab:
                tipo, sit, risco, oport = 'desabastecimento', 'falta de medicamento detectada', 'ALTO', 'Importação'
                janela, motivo = True, 'Desabastecimento confirmado pode gerar janela de importação'
            elif is_interr:
                tipo, sit, risco, oport = 'interrupção fabricação', 'interrupção temporária', 'ALTO', 'Importação'
                janela, motivo = True, 'Interrupção de fabricação pode gerar importação excepcional'
            elif is_desc:
                tipo, sit, risco, oport = 'descontinuação', 'saída do mercado', 'ALTO', 'Importação'
                janela, motivo = True, 'Descontinuação pode abrir janela de importação'
            elif is_recolh:
                tipo, sit, risco, oport = 'recolhimento', 'recolhimento em curso', 'ALTO', 'Licitação provável'
                janela, motivo = False, ''
            else:
                tipo, sit, risco, oport = 'informativo', alerta.get('palavra_chave', 'alerta'), 'BAIXO', 'Monitorar'
                janela, motivo = False, ''

            resultado.append({
                'titulo': alerta['titulo'],
                'link': alerta.get('link', ''),
                'descricao': alerta.get('descricao', ''),
                'data_publicacao': alerta.get('data_publicacao', ''),
                'categoria': alerta.get('categoria', ''),
                'fonte': alerta.get('fonte', ''),
                'medicamento_detectado': medicamento,
                'principio_ativo': medicamento,
                'tipo_alerta': tipo,
                'situacao': sit,
                'risco': risco,
                'oportunidade': oport,
                'janela_importacao': janela,
                'motivo_janela': motivo,
                'medicamento': medicamento,
                'coletado_em': alerta.get('coletado_em', ''),
            })

        return resultado

    @staticmethod
    def _extrair_medicamento(titulo: str) -> str:
        import re
        patterns = [
            r'[Dd]escontinuação[:\s]+(.+?)(?:\s*[-–]|\s*$)',
            r'falta de (.+?)(?:\s*[-–]|\s*no|\s*$)',
            r'interrupção.*?de (.+?)(?:\s*[-–]|\s*$)',
            r'[Aa]nvisa\s+(?:suspende|proíbe|interdita|recolhe|apreende|determina.*?recolhimento de)\s+(.+?)(?:\s*$)',
            r'recolhimento\s+de\s+(?:lote\s+de\s+)?(.+?)(?:\s*$)',
            r'[Dd]eterminado.*?recolhimento de\s+(?:lote\s+de\s+)?(.+?)(?:\s*$)',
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
        cursor = self.collection.find(
            {}, {'_id': 0, '_hash': 0}
        ).sort([('indice_oportunidade', -1), ('coletado_em', -1)]).limit(limit)
        return await cursor.to_list(length=limit)

    async def estatisticas(self) -> Dict:
        total = await self.collection.count_documents({})
        alto = await self.collection.count_documents({'risco': 'ALTO'})
        medio = await self.collection.count_documents({'risco': 'MEDIO'})
        importacao = await self.collection.count_documents({'oportunidade': 'Importação'})
        licitacao = await self.collection.count_documents({'oportunidade': 'Licitação provável'})
        demanda = await self.collection.count_documents({'oportunidade': 'Demanda pública crítica'})
        janelas = await self.collection.count_documents({'janela_importacao': True})
        oport_alta = await self.collection.count_documents({'indice_oportunidade': {'$gte': 70}})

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
            'janelas_abertas': janelas,
            'oportunidade_alta': oport_alta,
            'por_tipo': por_tipo,
        }
