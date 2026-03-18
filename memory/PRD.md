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

### 3. DAMA - Validador de Vigência Normativa (P0)
- Scraping automático da página de resoluções CMED/ANVISA
- Verificação de vigência: vigente, caduca, revogada, vigente com alterações
- Painel de validação integrado ao modal "Gerar Esclarecimento"
- Bloqueio automático de geração com normas caducas/revogadas
- Override com checkbox "Estou ciente e desejo gerar mesmo assim"
- Contexto de vigência injetado no prompt LLM para evitar citação de normas inválidas

## Arquitetura
- **Frontend**: React + Shadcn/UI + Recharts
- **Backend**: FastAPI + MongoDB + openpyxl + BeautifulSoup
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
- **[2026-03-18] DAMA P0 - Filtro de Vigência Automático**: Scraping de 87 resoluções CMED, validação automática no fluxo "Gerar Esclarecimento", painel com badges coloridos (CADUCA/VIGENTE/REVOGADA), bloqueio com override, contexto de vigência para LLM

### Backlog Priorizado

#### P1
- Refatorar App.jsx monolítico (~3250+ linhas) em componentes menores

#### P2
- DAMA - Checklist Automatizado (verificar revogações, cruzar com lista desabastecimento)
- Aprimorar "Gerar Esclarecimento" com dados do edital específico

#### P3
- DAMA - Integração LMR (IN 428/2026)
- Dashboard "Radar de Importação"
- Detecção de medicamentos com baixa concorrência

#### P4
- "Radar Farmacêutico" unificado
- Integrar PowerBI da ANVISA
- Monitoramento de decisões judiciais

## Key API Endpoints
- `GET /api/search/unified` - Busca principal de editais
- `POST /api/anvisa/run_scraper` - Executa scraper multi-fonte
- `GET /api/anvisa/status` - Recupera alertas
- `POST /api/anvisa/esclarecimento` - Gera texto com validação DAMA
- `GET /api/precos/search?q=&meses=&uf=` - Central de Preços v45
- `GET /api/precos/export-excel?q=&meses=&uf=` - Exportar preços em Excel
- `GET /api/dama/vigencia/stats` - Estatísticas de vigência CMED
- `GET /api/dama/vigencia/check?referencia=` - Verificar vigência de resolução
- `GET /api/dama/vigencia/resolucoes` - Listar resoluções com status
- `POST /api/dama/vigencia/sync` - Forçar re-scraping CMED
- `POST /api/dama/vigencia/validar-esclarecimento` - Validar normas-chave
