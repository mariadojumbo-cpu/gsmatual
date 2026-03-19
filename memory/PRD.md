# GSM - Buscador de Editais - PRD

## Problema Original
Construir o "GSM - Buscador de Editais", aplicação de busca de licitações 100% independente de dados, com buscas ao vivo em portais governamentais oficiais brasileiros.

## Funcionalidades Principais

### 1. Janela ANVISA
- Monitorar fontes oficiais (ANVISA, DOU, CMED)
- Detectar janelas de importação para medicamentos em desabastecimento
- Cards com botões: Localizar Editais, Ver Prova Documental, Gerar Esclarecimento
- **[NOVO] Buscar Medicamento**: Campo de busca inteligente que consulta 5 fontes simultaneamente

### 2. Buscador de Editais & Preços
- Busca geral de licitações em portais governamentais (PNCP, Compras.gov.br)
- Central de Preços com filtro de período (3-24 meses)
- Agrupamento por apresentação/dosagem com mini gráficos de tendência
- Exportação Excel com logo GSM
- Links clicáveis na coluna Fonte (PNCP, Licitar Digital, ComprasNet, BNC, BLL Compras)

### 3. DAMA - Validador de Vigência Normativa (P0)
- Scraping automático da página de resoluções CMED/ANVISA
- Verificação de vigência: vigente, caduca, revogada, vigente com alterações
- Painel de validação integrado ao modal "Gerar Esclarecimento"
- Bloqueio automático com override checkbox

## Arquitetura
- **Frontend**: React + Shadcn/UI + Recharts
- **Backend**: FastAPI + MongoDB + openpyxl + BeautifulSoup + aiohttp
- **Integrações**: PNCP, Compras.gov.br, DOU, ANVISA, CMED, Gemini (LLM)

## O que foi implementado

### Completo
- Scraper CMED para medicamentos em risco de desabastecimento
- Feature "Gerar Texto de Esclarecimento" com modal e seleção de empresa
- **[2026-03-17] Central de Preços v44**: filtragem por relevância, agrupamento por apresentação
- **[2026-03-17] Exportar Excel**: .xlsx com logo GSM, aba Resumo
- **[2026-03-17] Filtro de Período**: Dropdown 3/6/9/12/18/24 meses
- **[2026-03-17] Gráficos de Tendência**: Sparklines + gráficos expandidos
- **[2026-03-18] DAMA P0 - Filtro de Vigência Automático**: 87 resoluções CMED, validação no fluxo "Gerar Esclarecimento"
- **[2026-03-18] Links clicáveis na coluna Fonte**: PNCP, Licitar Digital, ComprasNet, BNC, BLL Compras
- **[2026-03-19] Buscar Medicamento (Janela ANVISA)**: Busca em DOU, CMED, Notícias ANVISA, AnvisaLegis, Base GSM. 10+ resultados para Ravulizumabe, 13+ para canabidiol.

### Backlog Priorizado

#### P1
- Refatorar App.jsx monolítico (~3500+ linhas) em componentes menores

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
- `GET /api/anvisa/buscar-medicamento?q=` - **NOVO**: Busca medicamento em 5 fontes
- `POST /api/anvisa/esclarecimento` - Gera texto com validação DAMA
- `GET /api/precos/search?q=&meses=&uf=` - Central de Preços
- `GET /api/precos/export-excel?q=&meses=&uf=` - Exportar preços em Excel
- `GET /api/dama/vigencia/stats` - Estatísticas de vigência CMED
- `GET /api/dama/vigencia/check?referencia=` - Verificar vigência de resolução
- `POST /api/dama/vigencia/validar-esclarecimento` - Validar normas-chave
