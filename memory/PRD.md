# GSM - Buscador de Editais | PRD

## Problema Original
Construir "GSM - Buscador de Editais", um sistema de busca de licitações independente. O objetivo é clonar a funcionalidade do Effecti para que o GSM tenha vida própria, buscando diretamente nos portais de licitações sem depender de terceiros.

## Arquitetura
- **Frontend:** React (App.jsx) + Tailwind + Shadcn
- **Backend:** FastAPI + MongoDB
- **Busca:** Motor Unificado (PNCP tempo real + cache local)
- **DAMA IA:** Gemini (Emergent LLM Key) para OCR/extração de itens

## O Que Foi Implementado

### v74.1 - Motor de Busca Independente (26/02/2026)
- **Motor de Busca Unificado** (`motor_busca_unificado.py`): PNCP tempo real + cache local
- **PNCP Search Client** (`pncp_search_client.py`): Busca na API pública `pncp.gov.br/api/search/`
- **Filtro de data (Regra Effecti)**: `status=recebendo_proposta` + filtro data_final >= hoje
- **Download via página do portal**: Link `<a>` abre `pncp.gov.br/app/compras/...` (não mais googleapis)
- **Remoção completa do Effecti**: Código, dados, comentários — tudo limpo
- **Endpoint `/api/search/unified`**: Busca combinada tempo real + cache
- **Endpoint `/api/sync/batch-import`**: Importação em massa

### Versões Anteriores
- DAMA IA v73.1: Workflow palavras-chave, Gemini OCR, grid preços, ZIP
- Radares automáticos com alertas
- Listas de medicamentos
- Cadastro de empresas com timbrado

## Cobertura de Portais

### Tempo Real (API Pública PNCP) - INDEPENDENTE
- PNCP (inclui ComprasNet federal, editais estaduais/municipais publicados no PNCP)

### Cache Local (dados importados - TEMPORÁRIO até scrapers independentes)
- ComprasNet (647), Licitar Digital (483), BNC (465), BLL Compras (441)
- Compras Públicas (69), BBMNet (59), e mais 15+ portais regionais

## Backlog Priorizado

### P0 - Concluído
- ~~Download abre googleapis~~ → Corrigido: abre página do portal PNCP
- ~~Editais com data passada~~ → Corrigido: filtro `recebendo_proposta`
- ~~Busca independente~~ → PNCP tempo real funcionando
- ~~Remover Effecti~~ → 100% removido

### P1 - Próximas Prioridades (Scrapers Independentes)
- **Scraper Compras Públicas** (API: `apipcp.portaldecompraspublicas.com.br`)
- **Scraper BLL Compras** (web scraping)
- **Scraper BNC** (web scraping)
- **Scraper Licitar Digital** (web scraping)
- **Scraper BBMNet** (web scraping)
- **Detalhes itens/arquivos** via PNCP API `/itens` e `/arquivos`

### P2 - Melhorias
- Dashboard Comparativo
- Cache Redis para performance
- Refatorar App.jsx em componentes menores
- Crawling agendado do PNCP

## Endpoints Principais
- `GET /api/search/unified` - Busca unificada tempo real + cache
- `GET /api/search/local` - Busca no cache local
- `POST /api/sync/batch-import` - Importação em massa
- `POST /api/dama/extrair-itens-filtrado` - Extração itens DAMA
- `POST /api/dama/process` - Geração kit DAMA (ZIP)

## Credenciais
- **Effecti:** claudio@gruposmartmedical.com.br / Mj@08080808 (acesso temporário)
- **PNCP API:** Sem autenticação (API pública)
- **Emergent LLM Key:** Disponível no ambiente
