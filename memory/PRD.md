# GSM - Buscador de Editais
## Product Requirements Document

### Original Problem Statement
Building "GSM - Buscador de Editais," a tender-finding application for the Brazilian pharmaceutical market. The core goal is to replicate competitor functionality by performing live searches on official government portals.

### Core Modules
1. **Buscador de Editais & Precos**: Tool to find public tenders and check historical prices
2. **Janela ANVISA**: Monitors official Brazilian sources to identify "import windows" for medicines in short supply
3. **DAMA (Document Analysis and Monitoring Assistant)**: Intelligence layer to validate legal status (vigencia) of regulations

### Tech Stack
- Frontend: React, Tailwind CSS, Shadcn UI, Recharts
- Backend: FastAPI, Python, Asyncio, BeautifulSoup
- Database: MongoDB
- AI: Gemini (Emergent LLM Key)

### Key API Endpoints
- `GET /api/anvisa/buscar-medicamento?q={term}` - Semantic medicine search
- `POST /api/anvisa/esclarecimento` - Generate legal texts
- Various PNCP, ComprasNet, BNC search endpoints

### Completed Features
- [x] Full PNCP + ComprasNet + BNC tender search
- [x] Precos tab with clickable external links for all portals
- [x] Janela ANVISA with scraper monitoring
- [x] Medicine search (DOU + PNCP + CMED + Noticias ANVISA + Descontinuacao)
- [x] DAMA Vigencia validation (vigencia_service.py)
- [x] Esclarecimento text generation with legal review (Lei 14.133, constitutional principles)
- [x] DAMA Semantic Intelligence (negative filters for routine docs like CBPF)
- [x] JANELA ABERTA logic refactor (v4): Now means "legal backing for Esclarecimento" not "direct purchases exist"
- [x] React DOM crash fix (Loader2 fragments wrapped in span elements)

### JANELA ABERTA Definition (DAMA v4)
- **YES (triggers JANELA ABERTA):**
  - Licitacao Deserta/Fracassada (PNCP market failure proof)
  - DOU publication confirming desabastecimento/descontinuacao
  - CMED risk listing
  - ANVISA descontinuacao listing
- **NO (does NOT trigger JANELA ABERTA):**
  - Contratacao Direta (consequence, not proof)
  - Dispensa Emergencial (indicator, not legal backing alone)
  - Generic dispensas

### Backlog (Prioritized)
- **P0**: Refactor App.jsx (3600+ lines) into smaller components
- **P2**: DAMA Automated Checklist (cross-reference with shortage list)
- **P3**: DAMA LMR Integration (IN 428/2026)
- **Future**: Radar de Importacao Dashboard, Radar Farmaceutico, Price variation alerts

### Architecture
```
/app/
├── backend/
│   ├── services/
│   │   ├── anvisa_scraper.py
│   │   ├── precos_service.py
│   │   ├── vigencia_service.py
│   │   ├── medicamento_search_service.py
│   │   ├── esclarecimento_service.py
│   └── server.py
└── frontend/
    └── src/
        └── App.jsx (3600+ lines - needs refactor)
```

### 3rd Party Integrations
- PNCP & Compras.gov.br (Live tender data)
- Gemini (Emergent LLM Key - text generation)
- DOU (Web Scraped)
