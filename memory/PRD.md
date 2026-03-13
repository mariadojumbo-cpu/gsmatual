# GSM - Buscador de Editais | PRD

## Problem Statement
Build "GSM - Buscador de Editais," a 100% independent tender-finding system. Core feature: "Janela ANVISA" - monitors Brazilian drug shortage alerts from 3 sources (ANVISA News, DOU, ANVISA Diretoria Votos) to detect import windows (RDC 488, RDC 203) and cross-reference with active government tenders.

## Architecture
- **Frontend**: React + Tailwind + Shadcn + Lucide + Sonner
- **Backend**: FastAPI + MongoDB + APScheduler
- **Search Engine**: PNCP + Compras.gov.br (100% independent)
- **ANVISA Module**: 3-source scraper + Gemini AI + Regulatory trigger detection + Opportunity scoring + PNCP cross-reference

## Key Features

### Search Engine
- Live PNCP/Compras.gov.br search, PDF proxy, tender items viewer

### Janela ANVISA v3
- **3 Sources**: ANVISA News, DOU (Diário Oficial - jsonArray), ANVISA Diretoria Votos
- **Structured extraction**: medicamento_detectado, principio_ativo, tipo_alerta
- **Import window detection**: janela_importacao boolean + motivo_janela (RDC 488/203 triggers)
- **Regulatory triggers**: 8 categories (importação excepcional, desabastecimento, descontinuação, etc.)
- **Opportunity Index**: 0-100% multi-factor scoring
- **PNCP cross-reference**: Automatic tender matching per medicine
- **UI**: Stats cards (incl. "JANELAS ABERTAS"), "JANELAS DE IMPORTAÇÃO ABERTAS" highlight section, 11-column table, expandable tender rows

## Key Endpoints
- `GET /api/search/unified`, `GET /api/editais/download/{cnpj}/{ano}/{seq}`
- `GET /api/anvisa/alertas`, `POST /api/anvisa/atualizar`, `GET /api/anvisa/stats`
- `POST /api/anvisa/cruzar-licitacoes`

## DB Schema: anvisa_alertas
medicamento_detectado, principio_ativo, tipo_alerta, situacao, risco, oportunidade, janela_importacao (bool), motivo_janela, indice_oportunidade (0-100), gatilhos (array), fonte, titulo, link, descricao, _hash, coletado_em, atualizado_em

## Backlog
### P1
- Refactor App.jsx (~2900 lines) into components
- "Radar de Importação" sub-panel
- Expand scraper to additional portals

### P2
- "Radar Farmacêutico" unified panel (ANVISA + Licitações + Judicialização)
- Poucos fabricantes detector (ANVISA registry query)
- Auto-cruzamento on scheduler
- Comparative Dashboard, Export PDF/Excel

### P3
- Auth system, Historical prices, PDF extraction, Email alerts
