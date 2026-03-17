# GSM - Buscador de Editais - PRD

## Problema Original
Construir o "GSM - Buscador de Editais", uma aplicação de busca de licitações 100% independente de dados, que realiza buscas ao vivo em portais governamentais oficiais brasileiros.

## Funcionalidades Principais

### 1. Janela ANVISA
- Monitorar fontes oficiais (ANVISA, DOU, CMED)
- Detectar janelas de importação para medicamentos em desabastecimento
- Cards com botões: Localizar Editais, Ver Prova Documental, Gerar Esclarecimento

### 2. Buscador de Editais & Preços
- Busca geral de licitações em portais governamentais
- Central de Preços com histórico de 24 meses

## Arquitetura
- **Frontend**: React + Shadcn/UI
- **Backend**: FastAPI + MongoDB
- **Integrações**: PNCP, Compras.gov.br, DOU, ANVISA, CMED, Gemini (LLM)

## O que foi implementado

### Completo
- Scraper CMED para medicamentos em risco de desabastecimento
- Feature "Gerar Texto de Esclarecimento" com modal e seleção de empresa
- Correção de paginação de itens de editais (até 500 itens)
- Highlighting avançado de keywords (2 cores: primário/secundário)
- Scraping assíncrono com BackgroundTasks
- Limpeza de UI nos cards ANVISA
- **[2026-03-17] Bug fix: Central de Preços - filtragem por relevância**
  - Adicionada expansão de sinônimos (Prolia → Denosumabe → Xgeva)
  - Filtragem pós-busca para remover resultados irrelevantes do PNCP
  - Agrupamento por apresentação/dosagem (ex: 60MG, 120MG)
  - Arredondamento de preços para 2 casas decimais

### Backlog Priorizado

#### P0
- Refatorar App.jsx monolítico (~3000+ linhas) em componentes menores

#### P1
- Aprimorar "Gerar Esclarecimento" com dados do edital específico

#### P2
- Implementar detecção de medicamentos com baixa concorrência

#### P3
- Dashboard "Radar de Importação"
- "Radar Farmacêutico" unificado
- Integrar PowerBI da ANVISA
- Monitoramento de decisões judiciais
- Limpeza: revisar/remover comprasnet_client.py redundante

## DB Schema
- `anvisa_alerts`: medicamento_detectado, principio_ativo, tipo_alerta, situacao, fonte, link, janela_importacao, numero_re, decisao_judicial
- `empresas`: id, razao_social, cnpj, endereco
- `precos_cache`: cache_key, dados, criado_em

## Key API Endpoints
- `GET /api/search/unified` - Busca principal de editais
- `POST /api/anvisa/run_scraper` - Executa scraper multi-fonte
- `GET /api/anvisa/status` - Recupera alertas
- `POST /api/anvisa/gerar_esclarecimento` - Gera texto de esclarecimento
- `GET /api/precos/search` - Central de Preços (v44 com agrupamento por apresentação)
