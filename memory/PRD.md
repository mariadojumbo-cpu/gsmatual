# GSM - Buscador de Editais | PRD

## Problem Statement
Build "GSM - Buscador de Editais," a tender-finding application that is 100% data-independent. Includes "Janela ANVISA" module for monitoring drug shortage alerts, extracting structured medicine data, detecting regulatory triggers, scoring opportunities, and cross-referencing with active government tenders.

## Architecture
- **Frontend**: React (App.jsx) with Tailwind CSS, Shadcn UI, Lucide icons, Sonner toasts
- **Backend**: FastAPI + MongoDB (motor async driver)
- **Search Engine**: PNCP + Compras.gov.br APIs (100% independent)
- **ANVISA Module**: BeautifulSoup scraper + Gemini AI analysis + APScheduler + PNCP cross-reference + Regulatory trigger detection + Opportunity scoring

## Core Features Implemented

### Search Engine (100% Independent)
- Live searches via PNCP/Compras.gov.br official APIs
- PDF download proxy for PNCP documents
- Tender items on-demand fetching

### ANVISA Radar de Desabastecimento v2
- **Structured fields**: medicamento_detectado, principio_ativo, tipo_alerta, situacao, gatilhos, indice_oportunidade
- **Regulatory trigger detection**: RDC 488 (importação excepcional), RDC 203 (emergência saúde), interrupção fabricação, desabastecimento, descontinuação, recolhimento, judicialização, alerta segurança
- **Opportunity Index 0-100%**: Multi-factor scoring (trigger weights + risk level + opportunity type + active tenders bonus)
- **Cross-reference ANVISA ↔ PNCP**: Searches tenders by principio_ativo and medicamento_detectado
- **10-column dashboard table**: Medicamento, Princípio Ativo, Tipo de Alerta, Situação (+gatilho badges), Fonte, Risco, Oportunidade, Índice (% + progress bar), Licitações (expandable), Ação
- **Oportunidades Detectadas section**: Shows medicines with active matching tenders + HOT badge for high index
- Buscar (search tenders) + Monitorar (add to watch list) actions per medicine

### Listas & Radares
- Custom medication lists with keyword monitoring
- Email alert radars

## Key API Endpoints
- `GET /api/search/unified` - Main search (PNCP + Compras.gov.br)
- `GET /api/editais/download/{cnpj}/{ano}/{seq}` - PDF proxy
- `GET /api/anvisa/alertas` - ANVISA alerts (sorted by indice_oportunidade DESC)
- `POST /api/anvisa/atualizar` - Trigger ANVISA scraper + Gemini analysis
- `GET /api/anvisa/stats` - Statistics including oportunidade_alta count
- `POST /api/anvisa/cruzar-licitacoes` - Cross-reference medicines with PNCP tenders

## DB Schema: anvisa_alertas
```
{
  medicamento_detectado: string,  // "Enoxaparina Clexane"
  principio_ativo: string,        // "Enoxaparina sódica"  
  tipo_alerta: string,            // "interrupção fabricação" | "desabastecimento" | "recolhimento" | ...
  situacao: string,               // "fábrica suspendeu produção"
  risco: string,                  // "ALTO" | "MEDIO" | "BAIXO"
  oportunidade: string,           // "Importação" | "Licitação provável" | "Demanda pública crítica" | "Monitorar"
  indice_oportunidade: number,    // 0-100
  gatilhos: array,                // [{id, label, peso, keyword}]
  titulo: string,
  link: string,
  descricao: string,
  fonte: string,
  medicamento: string,            // compat alias
  _hash: string,
  coletado_em: string,
  atualizado_em: string
}
```

## Backlog (Prioritized)

### P1 - High Priority
- Refactor App.jsx (~2900 lines) into smaller components
- "Radar de Importação" sub-panel focused on import opportunities
- Expand scraper coverage to additional portals

### P2 - Medium Priority
- "Radar Farmacêutico" unified panel (ANVISA + Licitações + Judicialização)
- Detector de poucos fabricantes (consultar registros ANVISA por substância)
- Auto-trigger cruzamento on ANVISA data refresh
- Comparative Dashboard for tender prices
- Export oportunidades as PDF/Excel

### P3 - Future
- User authentication system
- Historical price analysis
- PDF content extraction and indexing
- Email alerts for new oportunidades
