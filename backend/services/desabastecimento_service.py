"""
Serviço de Desabastecimento - Radar ANVISA
==========================================
Usa Gemini (via Emergent LLM Key) para analisar alertas da ANVISA
e gerar dados estruturados sobre medicamentos em risco.

Funcionalidades:
- Analisa alertas e extrai medicamentos afetados
- Calcula nível de risco (ALTO/MÉDIO/BAIXO)
- Detecta oportunidades (Importação/Licitação/Monitorar)
- Persiste no MongoDB para consulta via dashboard
"""

import os
import logging
import hashlib
from datetime import datetime, timezone
from typing import List, Dict
from motor.motor_asyncio import AsyncIOMotorDatabase

logger = logging.getLogger(__name__)

COLLECTION = 'anvisa_alertas'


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
                system_message="""Você é um especialista em regulação farmacêutica brasileira.
Analise os alertas da ANVISA e para CADA um, extraia:
1. medicamento: nome do medicamento afetado (ou "Diversos" se vários)
2. situacao: resumo curto (ex: "interrupção de fabricação", "risco de falta", "descontinuação")
3. risco: ALTO, MEDIO ou BAIXO
4. oportunidade: "Importação", "Licitação provável" ou "Monitorar"

Responda APENAS em JSON array. Exemplo:
[{"medicamento":"Enoxaparina","situacao":"interrupção de fabricação","risco":"ALTO","oportunidade":"Importação"}]"""
            ).with_model("gemini", "gemini-2.5-flash")

            # Montar texto dos alertas
            textos = []
            for i, a in enumerate(alertas[:20]):  # Max 20 por vez
                textos.append(f"{i+1}. [{a.get('tipo_alerta','')}] {a['titulo']}")

            prompt = f"Analise estes {len(textos)} alertas ANVISA:\n\n" + "\n".join(textos)

            response = await chat.send_message(UserMessage(text=prompt))

            # Parse JSON da resposta
            import json
            # Extrair JSON do texto
            json_match = response
            if '```json' in response:
                json_match = response.split('```json')[1].split('```')[0]
            elif '```' in response:
                json_match = response.split('```')[1].split('```')[0]
            # Tentar encontrar array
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
                resultado.append({
                    'titulo': alerta['titulo'],
                    'link': alerta.get('link', ''),
                    'tipo_alerta': alerta.get('tipo_alerta', ''),
                    'fonte': alerta.get('fonte', ''),
                    'medicamento': ia.get('medicamento', self._extrair_medicamento(alerta['titulo'])),
                    'situacao': ia.get('situacao', alerta.get('palavra_chave', '')),
                    'risco': ia.get('risco', 'MEDIO'),
                    'oportunidade': ia.get('oportunidade', 'Monitorar'),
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
            medicamento = self._extrair_medicamento(alerta['titulo'])

            if 'interrupção' in titulo_lower or 'descontinua' in titulo_lower:
                situacao = 'interrupção de fabricação'
                risco = 'ALTO'
                oportunidade = 'Importação'
            elif 'falta' in titulo_lower or 'desabastecimento' in titulo_lower:
                situacao = 'risco de falta'
                risco = 'ALTO'
                oportunidade = 'Licitação provável'
            elif 'importação excepcional' in titulo_lower:
                situacao = 'importação excepcional autorizada'
                risco = 'MEDIO'
                oportunidade = 'Importação'
            else:
                situacao = alerta.get('palavra_chave', 'alerta')
                risco = 'MEDIO'
                oportunidade = 'Monitorar'

            resultado.append({
                'titulo': alerta['titulo'],
                'link': alerta.get('link', ''),
                'tipo_alerta': alerta.get('tipo_alerta', ''),
                'fonte': alerta.get('fonte', ''),
                'medicamento': medicamento,
                'situacao': situacao,
                'risco': risco,
                'oportunidade': oportunidade,
                'coletado_em': alerta.get('coletado_em', ''),
            })

        return resultado

    @staticmethod
    def _extrair_medicamento(titulo: str) -> str:
        """Tenta extrair nome do medicamento do título."""
        import re
        # Padrões comuns: "Descontinuação: NomeMed", "falta de NomeMed"
        patterns = [
            r'[Dd]escontinuação[:\s]+(.+?)(?:\s*[-–]|\s*$)',
            r'falta de (.+?)(?:\s*[-–]|\s*no|\s*$)',
            r'interrupção.*?de (.+?)(?:\s*[-–]|\s*$)',
        ]
        for p in patterns:
            match = re.search(p, titulo)
            if match:
                return match.group(1).strip()[:60]
        return titulo[:60]

    async def listar_alertas(self, limit: int = 50) -> List[Dict]:
        """Lista alertas do banco, mais recentes primeiro."""
        cursor = self.collection.find(
            {},
            {'_id': 0, '_hash': 0}
        ).sort('coletado_em', -1).limit(limit)
        return await cursor.to_list(length=limit)

    async def estatisticas(self) -> Dict:
        """Estatísticas do radar."""
        total = await self.collection.count_documents({})
        alto = await self.collection.count_documents({'risco': 'ALTO'})
        medio = await self.collection.count_documents({'risco': 'MEDIO'})
        importacao = await self.collection.count_documents({'oportunidade': 'Importação'})
        licitacao = await self.collection.count_documents({'oportunidade': 'Licitação provável'})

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
            'por_tipo': por_tipo
        }
