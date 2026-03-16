# GSM - Buscador de Editais (PRD)

## Problema Original
Sistema de busca de editais de licitação 100% independente de dados de terceiros. O módulo principal é a "Janela ANVISA" que monitora fontes oficiais brasileiras (ANVISA, DOU) para detectar quando a ANVISA autoriza importação de medicamentos por desabastecimento, e imediatamente buscar todos os pregões para aquele medicamento.

## Fluxo Principal do Usuário
1. ANVISA autoriza importação do medicamento X
2. O sistema detecta e mostra o nome do medicamento em destaque
3. Usuário clica "Buscar Licitações" → busca automática por pregões do medicamento X

## Arquitetura
- Frontend: React (App.jsx monolítico ~2900 linhas)
- Backend: FastAPI + MongoDB
- Scraper: ANVISA news + DOU (BeautifulSoup + aiohttp)
- IA: Gemini (Emergent LLM Key) para análise de alertas
- Busca: PNCP + Compras.gov.br (motor independente)

## O que foi implementado
- [x] Motor de busca independente (PNCP + ComprasNet)
- [x] Scraper ANVISA (notícias + DOU)
- [x] Análise Gemini para extração de medicamentos
- [x] Aba "Janela ANVISA" com cards simplificados (v4)
- [x] Nome do medicamento em DESTAQUE (grande, bold, uppercase)
- [x] Botão "Buscar Licitações" em cada card
- [x] Fluxo completo: ANVISA → Buscar Licitações → Resultados
- [x] Extração de nomes limpos (ex: TIRZEPATIDA, CANABIDIOL, KEFADIM)
- [x] Tags de tipo, risco, fonte e índice em cada card
- [x] APScheduler para coleta automática
- [x] DAMA IA (geração de propostas)
- [x] Central de Preços
- [x] Gestão de empresas e timbrados

## Backlog (P0/P1/P2)
### P0
- [ ] Refatorar App.jsx em componentes menores

### P1
- [ ] Índice de Oportunidade avançado (gatilhos RDC 488, RDC 203)
- [ ] Novas fontes de dados (Painel Desabastecimento, CMED, judicial)
- [ ] Radar de Importação dedicado

### P2
- [ ] Detecção de medicamentos com baixa concorrência
- [ ] Radar Farmacêutico unificado
- [ ] Remover comprasnet_client.py (redundante)
