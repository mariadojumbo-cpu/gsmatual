# GSM - Buscador de Editais | PRD

## Problem Statement
Build "GSM - Buscador de Editais," a tender-finding application that is 100% data-independent. The system replicates multi-portal search capability and direct PDF downloads without relying on third-party credentials. Includes a "Janela ANVISA" module for monitoring drug shortage alerts from ANVISA.

## Architecture
- **Frontend**: React (single-page App.jsx) with Tailwind CSS, Shadcn UI, Lucide icons
- **Backend**: FastAPI + MongoDB (motor async driver)
- **Search Engine**: PNCP + Compras.gov.br APIs (100% independent)
- **ANVISA Module**: BeautifulSoup scraper + Gemini AI analysis + APScheduler

## Core Features Implemented
1. **Independent Search Engine** - Live searches via PNCP/Compras.gov.br
2. **PDF Download Proxy** - Backend proxy for PNCP document downloads
3. **Tender Items Viewer** - On-demand item fetching from PNCP
4. **ANVISA Radar de Desabastecimento** - Drug shortage monitoring (scraper + AI + dashboard)
5. **Listas & Radares** - Custom medication lists and email alert radars
6. **Data Enrichment** - Health tags, relevance scoring, urgency classification

## What's Been Implemented

### Session March 9, 2026 (Current)
- **FIXED**: ANVISA scraper rewritten with correct HTML selectors for gov.br/anvisa news page
  - Properly parses `ul.noticias > li > div.conteudo` structure
  - Extracts: title, link, date, description, category, tags
  - Multi-page scraping (3 pages for wider coverage)
  - Keyword-based filtering for drug shortage relevance
- **IMPLEMENTED**: "Adicionar ao Monitor" button on ANVISA dashboard
  - Two action buttons per alert: "Buscar" (search tenders) and "Monitorar" (add to list)
  - Toast notifications via Sonner for user feedback
- **CLEANED**: Removed obsolete files (motor_busca_gsm.py, motor_busca_unificado.py)
- **FIXED**: Bug in "Buscar" button (handleSearch → executarBusca)
- **Testing**: 100% pass rate (12/12 backend, 9/9 frontend tests)

### Previous Sessions
- Achieved 100% independence from third-party platforms (Conlicitação removed)
- PDF download proxy for PNCP documents
- Date filtering for active/recent tenders
- Correct date display on result cards
- Loading states on download buttons

## Key API Endpoints
- `GET /api/search/unified` - Main search (PNCP + Compras.gov.br)
- `GET /api/editais/download/{cnpj}/{ano}/{seq}` - PDF proxy
- `GET /api/editais/itens/{cnpj}/{ano}/{seq}` - Tender items
- `GET /api/anvisa/alertas` - ANVISA alerts list
- `POST /api/anvisa/atualizar` - Trigger ANVISA scraper
- `GET /api/anvisa/stats` - ANVISA statistics

## Backlog (Prioritized)
### P1 - High Priority
- Refactor App.jsx (~2700 lines) into smaller components
- Expand scraper coverage to additional government portals

### P2 - Medium Priority
- Comparative Dashboard for tender prices
- Improve Gemini analysis to better classify importação/licitação opportunities

### P3 - Future
- User authentication system
- Historical price analysis
- PDF content extraction and indexing
