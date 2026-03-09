# GSM - Buscador de Editais | PRD

## Problem Statement
Build "GSM - Buscador de Editais," a tender-finding application that is 100% data-independent. The system replicates multi-portal search capability and direct PDF downloads using official government APIs (PNCP, Compras.gov.br). Includes "Janela ANVISA" module for monitoring drug shortage alerts and cross-referencing with active tenders.

## Architecture
- **Frontend**: React (App.jsx) with Tailwind CSS, Shadcn UI, Lucide icons, Sonner toasts
- **Backend**: FastAPI + MongoDB (motor async driver)
- **Search Engine**: PNCP + Compras.gov.br APIs (100% independent)
- **ANVISA Module**: BeautifulSoup scraper + Gemini AI analysis + APScheduler + PNCP cross-reference

## Core Features Implemented
1. **Independent Search Engine** - Live searches via PNCP/Compras.gov.br
2. **PDF Download Proxy** - Backend proxy for PNCP document downloads
3. **Tender Items Viewer** - On-demand item fetching from PNCP
4. **ANVISA Radar de Desabastecimento** - Drug shortage monitoring with:
   - Specific medicine name extraction (princípio ativo/produto)
   - Cross-referencing ANVISA alerts with PNCP tenders
   - "Oportunidades Detectadas" section showing medicines with active tenders
   - Inline expandable rows showing matching tenders per medicine
   - Licitações badges with count per medicine
5. **Listas & Radares** - Custom medication lists and email alert radars
6. **Data Enrichment** - Health tags, relevance scoring, urgency classification

## Key API Endpoints
- `GET /api/search/unified` - Main search (PNCP + Compras.gov.br)
- `GET /api/editais/download/{cnpj}/{ano}/{seq}` - PDF proxy
- `GET /api/editais/itens/{cnpj}/{ano}/{seq}` - Tender items
- `GET /api/anvisa/alertas` - ANVISA alerts list
- `POST /api/anvisa/atualizar` - Trigger ANVISA scraper
- `GET /api/anvisa/stats` - ANVISA statistics
- `POST /api/anvisa/cruzar-licitacoes` - Cross-reference ANVISA medicines with PNCP tenders

## Backlog (Prioritized)
### P1 - High Priority
- Refactor App.jsx (~2870 lines) into smaller components (SearchPanel, ResultsList, AnvisaDashboard)
- Expand scraper coverage to additional government portals

### P2 - Medium Priority
- Comparative Dashboard for tender prices
- Auto-trigger cruzamento on ANVISA data refresh
- Export oportunidades as PDF/Excel report

### P3 - Future
- User authentication system
- Historical price analysis
- PDF content extraction and indexing
- Email alerts for new oportunidades detectadas
