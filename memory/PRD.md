# GSM - Buscador de Editais - PRD

## Problema Original
Construir o "GSM - Buscador de Editais", aplicação de busca de licitações 100% independente de dados, com buscas ao vivo em portais governamentais oficiais brasileiros.

## Funcionalidades Principais

### 1. Janela ANVISA
- Monitorar fontes oficiais (ANVISA, DOU, CMED)
- Detectar janelas de importação para medicamentos em desabastecimento
- Cards com botões: Localizar Editais, Ver Prova Documental, Gerar Esclarecimento

### 2. Buscador de Editais & Preços
- Busca geral de licitações em portais governamentais (PNCP, Compras.gov.br)
- Central de Preços com filtro de período (3-24 meses, intervalos de 3)
- Agrupamento por apresentação/dosagem com mini gráficos de tendência
- Gráfico expandido com linhas Min/Médio/Max
- Indicador percentual de tendência (verde=queda, vermelho=alta)
- Exportação Excel com logo GSM

## Arquitetura
- **Frontend**: React + Shadcn/UI + Recharts
- **Backend**: FastAPI + MongoDB + openpyxl
- **Integrações**: PNCP, Compras.gov.br, DOU, ANVISA, CMED, Gemini (LLM)

## O que foi implementado

### Completo
- Scraper CMED para medicamentos em risco de desabastecimento
- Feature "Gerar Texto de Esclarecimento" com modal e seleção de empresa
- Correção de paginação de itens de editais (até 500 itens)
- Highlighting avançado de keywords (2 cores)
- Scraping assíncrono com BackgroundTasks
- **[2026-03-17] Central de Preços v44**: filtragem por relevância, expansão de sinônimos, volume 57-75 resultados, agrupamento por apresentação/dosagem
- **[2026-03-17] Exportar Excel**: .xlsx com logo GSM, aba Resumo, abas por apresentação
- **[2026-03-17] Filtro de Período**: Dropdown 3/6/9/12/18/24 meses (default 12m)
- **[2026-03-17] Gráficos de Tendência**: Sparklines inline + gráficos expandidos com Min/Médio/Max + indicador percentual de tendência

### Backlog Priorizado

#### P0
- Refatorar App.jsx monolítico (~3200+ linhas) em componentes menores

#### P1
- Aprimorar "Gerar Esclarecimento" com dados do edital específico

#### P2
- Implementar detecção de medicamentos com baixa concorrência

#### P3
- Dashboard "Radar de Importação"
- "Radar Farmacêutico" unificado
- Integrar PowerBI da ANVISA
- Monitoramento de decisões judiciais

## Key API Endpoints
- `GET /api/search/unified` - Busca principal de editais
- `POST /api/anvisa/run_scraper` - Executa scraper multi-fonte
- `GET /api/anvisa/status` - Recupera alertas
- `POST /api/anvisa/gerar_esclarecimento` - Gera texto de esclarecimento
- `GET /api/precos/search?q=&meses=&uf=` - Central de Preços v45 (com tendência)
- `GET /api/precos/export-excel?q=&meses=&uf=` - Exportar preços em Excel
