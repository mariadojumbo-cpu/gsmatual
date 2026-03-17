# GSM - Buscador de Editais (PRD)

## Problema Original
Sistema de busca de editais de licitação 100% independente. Módulo principal: "Janela ANVISA" monitora ANVISA + DOU para detectar autorizações de importação excepcional de medicamentos por desabastecimento, permitindo buscar imediatamente todos os pregões para aquele medicamento.

## Fluxo Principal
1. ANVISA autoriza importação do medicamento X (via Resolução-RE, decisão judicial, RDC 488/203)
2. Sistema detecta e mostra nome do medicamento em destaque
3. Usuário clica "Buscar Licitações" → busca automática de pregões

## Arquitetura
- Frontend: React (App.jsx ~2900 linhas)
- Backend: FastAPI + MongoDB
- Scraper v6: ANVISA news + DOU Seção 1 + Full Content Crawler
- IA: Gemini 2.5 Flash (Emergent LLM Key)
- Busca: PNCP + Compras.gov.br

## Implementado
- [x] Motor de busca independente (PNCP + ComprasNet)
- [x] Scraper ANVISA v6 (notícias + DOU Seção 1 + full content crawler)
- [x] DOU Full Content Crawler (segue links para extrair texto completo)
- [x] Análise Gemini (11 campos estruturados, rejeição de falsos positivos AFE)
- [x] Aba "Janela ANVISA" com cards (nome em DESTAQUE, botão Buscar Licitações)
- [x] Dados estruturados: Resolução-RE, processo judicial, órgão, quantidade
- [x] N/A values cleaned (não exibidos quando vazios)
- [x] Background processing (scraper roda async, sem timeout)
- [x] Polling frontend (atualiza a cada 10s enquanto coleta em background)
- [x] Índice de Oportunidade com boosts (janela +20, judicial +15, RE +15)

## Fontes de Dados
1. ANVISA Notícias (gov.br/anvisa/noticias)
2. DOU Seção 1 - Resolução-RE, importação excepcional, decisão judicial
3. DOU Full Content - crawler que acessa o texto completo de cada publicação
4. PNCP API - licitações
5. Compras.gov.br - pregões

## Backlog
### P0
- [ ] Refatorar App.jsx em componentes menores

### P1
- [ ] Integrar CMED Desabastecimento (dados da página gov.br/anvisa/cmed)
- [ ] Monitorar processos SEI
- [ ] Radar de Importação dedicado

### P2
- [ ] Detecção de medicamentos com baixa concorrência
- [ ] Decisões judiciais mais profundas
- [ ] Radar Farmacêutico unificado
