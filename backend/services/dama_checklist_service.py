"""
DAMA Checklist Service - Verificacao automatizada de conformidade
Verifica:
1. Vigencia das normas citadas no edital (RDC, CMED)
2. Status do medicamento na lista de desabastecimento (Janela Aberta)
3. Gera checklist consolidado para tomada de decisao
"""

import logging
import re
from datetime import datetime, timezone
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class DamaChecklistService:
    def __init__(self, db):
        self.db = db

    async def executar_checklist(self, medicamento: str, normas: Optional[List[str]] = None) -> Dict:
        """
        Executa checklist DAMA completo para um medicamento.
        
        Args:
            medicamento: Nome do medicamento
            normas: Lista opcional de normas para verificar (ex: ["RDC 660/2022", "RDC 327/2019"])
        """
        resultado = {
            'medicamento': medicamento,
            'executado_em': datetime.now(timezone.utc).isoformat(),
            'checks': [],
            'score_conformidade': 0,
            'recomendacao': '',
        }

        # Check 1: Vigencia normativa
        checks_vigencia = await self._check_vigencia(normas or [])
        resultado['checks'].extend(checks_vigencia)

        # Check 2: Status desabastecimento (Janela Aberta)
        check_janela = await self._check_janela_aberta(medicamento)
        resultado['checks'].append(check_janela)

        # Check 3: Publicacao oficial DOU/ANVISA
        check_publicacao = await self._check_publicacao_oficial(medicamento)
        resultado['checks'].append(check_publicacao)

        # Calcular score
        total = len(resultado['checks'])
        aprovados = sum(1 for c in resultado['checks'] if c['status'] == 'ok')
        alertas = sum(1 for c in resultado['checks'] if c['status'] == 'alerta')
        bloqueios = sum(1 for c in resultado['checks'] if c['status'] == 'bloqueio')

        if total > 0:
            resultado['score_conformidade'] = round((aprovados / total) * 100)

        if bloqueios > 0:
            resultado['recomendacao'] = 'BLOQUEIO: Existem normas caducas/revogadas ou ausencia de respaldo legal. Revise antes de prosseguir.'
        elif alertas > 0:
            resultado['recomendacao'] = 'ATENCAO: Alguns itens requerem verificacao manual. Revise os alertas antes de prosseguir.'
        else:
            resultado['recomendacao'] = 'APROVADO: Todos os checks passaram. O medicamento possui respaldo legal para oferta de produto importado.'

        resultado['resumo'] = {
            'total': total,
            'aprovados': aprovados,
            'alertas': alertas,
            'bloqueios': bloqueios,
        }

        return resultado

    async def _check_vigencia(self, normas: List[str]) -> List[Dict]:
        """Verifica vigencia de normas CMED/ANVISA citadas"""
        from services.vigencia_service import get_vigencia_service
        vigencia_svc = get_vigencia_service(self.db)

        checks = []

        # Normas padrao sempre verificadas
        normas_padrao = [
            'Resolucao 07/2022',  # CMED precificacao
            'RDC 488/2021',       # Importacao excepcional
        ]

        todas_normas = list(set(normas + normas_padrao))

        for norma in todas_normas:
            try:
                resultado = await vigencia_svc.verificar_vigencia(norma)
                if resultado.get('encontrada'):
                    status_norma = resultado.get('status', 'desconhecido')
                    pode_usar = resultado.get('pode_usar', False)
                    checks.append({
                        'tipo': 'vigencia',
                        'item': f'Norma: {norma}',
                        'status': 'ok' if pode_usar else 'bloqueio',
                        'detalhe': resultado.get('alerta', ''),
                        'status_norma': status_norma,
                        'pode_usar': pode_usar,
                    })
                else:
                    checks.append({
                        'tipo': 'vigencia',
                        'item': f'Norma: {norma}',
                        'status': 'alerta',
                        'detalhe': f'Norma nao encontrada na base CMED. Verifique manualmente.',
                        'status_norma': 'desconhecido',
                        'pode_usar': None,
                    })
            except Exception as e:
                logger.error(f"Erro ao verificar vigencia de {norma}: {e}")
                checks.append({
                    'tipo': 'vigencia',
                    'item': f'Norma: {norma}',
                    'status': 'alerta',
                    'detalhe': f'Erro na verificacao: {str(e)[:100]}',
                    'status_norma': 'erro',
                    'pode_usar': None,
                })

        return checks

    async def _check_janela_aberta(self, medicamento: str) -> Dict:
        """Verifica se o medicamento possui Janela Aberta (publicacao oficial)"""
        from services.medicamento_search_service import get_medicamento_search_service
        try:
            search_svc = get_medicamento_search_service(self.db)
            resultado = await search_svc.buscar(medicamento)

            janela = resultado.get('janela_aberta', False)
            total = resultado.get('total', 0)
            dama = resultado.get('analise_dama', {})
            impacto = dama.get('impacto', 0)
            has_pub = dama.get('has_publicacao_oficial', False)

            if janela and has_pub:
                return {
                    'tipo': 'janela_aberta',
                    'item': f'Desabastecimento: {medicamento}',
                    'status': 'ok',
                    'detalhe': f'Janela Aberta confirmada. {impacto} publicacao(oes) oficial(is) encontrada(s) de {total} resultados.',
                    'janela_aberta': True,
                    'total_resultados': total,
                }
            elif total > 0:
                return {
                    'tipo': 'janela_aberta',
                    'item': f'Desabastecimento: {medicamento}',
                    'status': 'alerta',
                    'detalhe': f'{total} resultado(s) encontrado(s), porem sem publicacao oficial de desabastecimento (DOU/ANVISA/CMED). Indicadores PNCP nao constituem prova legal.',
                    'janela_aberta': False,
                    'total_resultados': total,
                }
            else:
                return {
                    'tipo': 'janela_aberta',
                    'item': f'Desabastecimento: {medicamento}',
                    'status': 'alerta',
                    'detalhe': 'Nenhum resultado encontrado nas fontes oficiais. Verifique a grafia ou tente sinonimos.',
                    'janela_aberta': False,
                    'total_resultados': 0,
                }
        except Exception as e:
            logger.error(f"Erro ao verificar janela aberta para {medicamento}: {e}")
            return {
                'tipo': 'janela_aberta',
                'item': f'Desabastecimento: {medicamento}',
                'status': 'alerta',
                'detalhe': f'Erro na consulta: {str(e)[:100]}',
                'janela_aberta': False,
                'total_resultados': 0,
            }

    async def _check_publicacao_oficial(self, medicamento: str) -> Dict:
        """Verifica se existe publicacao oficial no DOU/ANVISA sobre o medicamento"""
        try:
            alertas = await self.db.anvisa_alerts.find(
                {'$or': [
                    {'medicamento': {'$regex': medicamento, '$options': 'i'}},
                    {'medicamento_detectado': {'$regex': medicamento, '$options': 'i'}},
                    {'principio_ativo': {'$regex': medicamento, '$options': 'i'}},
                ]},
                {'_id': 0}
            ).to_list(length=10)

            if alertas:
                alerta_janela = [a for a in alertas if a.get('janela_importacao')]
                if alerta_janela:
                    return {
                        'tipo': 'publicacao_oficial',
                        'item': f'Publicacao ANVISA/DOU: {medicamento}',
                        'status': 'ok',
                        'detalhe': f'{len(alerta_janela)} alerta(s) com Janela de Importacao. Fonte: Base GSM/ANVISA.',
                        'total_alertas': len(alertas),
                    }
                return {
                    'tipo': 'publicacao_oficial',
                    'item': f'Publicacao ANVISA/DOU: {medicamento}',
                    'status': 'alerta',
                    'detalhe': f'{len(alertas)} alerta(s) encontrado(s), porem nenhum com janela de importacao aberta.',
                    'total_alertas': len(alertas),
                }
            return {
                'tipo': 'publicacao_oficial',
                'item': f'Publicacao ANVISA/DOU: {medicamento}',
                'status': 'alerta',
                'detalhe': 'Nenhum alerta na base GSM. Clique em "Atualizar" na aba JANELA ANVISA para coletar dados recentes.',
                'total_alertas': 0,
            }
        except Exception as e:
            logger.error(f"Erro ao verificar publicacao oficial: {e}")
            return {
                'tipo': 'publicacao_oficial',
                'item': f'Publicacao ANVISA/DOU: {medicamento}',
                'status': 'alerta',
                'detalhe': f'Erro na consulta: {str(e)[:100]}',
                'total_alertas': 0,
            }


_checklist_service = None

def get_checklist_service(db) -> DamaChecklistService:
    global _checklist_service
    if _checklist_service is None:
        _checklist_service = DamaChecklistService(db)
    return _checklist_service
