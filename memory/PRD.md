# GSM - Buscador de Editais | PRD

## Problema Original
Construir "GSM - Buscador de Editais", um sistema de busca de licitações independente. O objetivo é clonar a funcionalidade do Effecti (sistema concorrente) para que o GSM tenha vida própria, buscando diretamente nos portais de licitações.

## Arquitetura
- **Frontend:** React (App.jsx monolítico) + Tailwind + Shadcn
- **Backend:** FastAPI + MongoDB
- **Busca:** Motor Unificado (PNCP tempo real + cache local)
- **DAMA IA:** Gemini (Emergent LLM Key) para OCR/extração de itens

## O Que Foi Implementado

### v74.0 - Motor de Busca Independente (26/02/2026)
- **Motor de Busca Unificado** (`motor_busca_unificado.py`): Combina busca em tempo real no PNCP com cache local
- **PNCP Search Client** (`pncp_search_client.py`): Busca direta na API pública do PNCP por palavra-chave (sem autenticação)
- **Endpoint `/api/search/unified`**: Busca em tempo real + cache, retorna resultados de múltiplas fontes
- **Batch Import** (`/api/sync/batch-import`): Endpoint para importação em massa de dados
- **Remoção completa do Effecti**: Todos arquivos, variáveis, comentários e dados no banco limpos
- **Download via `<a>` direto**: Substituiu `.click()` programático que causava crash `insertBefore`
- **Clone service melhorado**: Captura PDFs dos anexos, todos campos dos itens

### Versões Anteriores (já implementadas)
- DAMA IA v73.1: Workflow com palavras-chave, extração Gemini, grid de preços, geração ZIP
- Busca local com classificação de oportunidades (ATIVA/FUTURA/ENCERRADA)
- Radares automáticos com alertas por email
- Listas de medicamentos
- Cadastro de empresas com timbrado (.docx)
- Máscara de moeda dinâmica
- Multi-keyword DAMA (vírgula-separado)

## Cobertura de Portais

### Tempo Real (API Pública)
- **PNCP** - 11.000+ resultados para termos de saúde (inclui ComprasNet)

### Cache Local (dados importados)
- ComprasNet (647)
- Licitar Digital (483)
- BNC - Bolsa Nacional de Compras (465)
- BLL Compras (441)
- Compras Públicas (69)
- BBMNet (59)
- E mais 15+ portais regionais

## Backlog Priorizado

### P0 - Concluído
- ~~Download PDF quebrado~~ → Resolvido com `<a>` tag
- ~~Remover Effecti~~ → 100% removido
- ~~Busca independente~~ → PNCP tempo real funcionando

### P1 - Próximas Prioridades
- **Scrapers independentes** para BLL, BNC, Licitar Digital, Compras Públicas, BBMNet
  - Portal de Compras Públicas tem API pública em `apipcp.portaldecompraspublicas.com.br`
  - BLL, BNC, BBMNet precisam de web scraping
- **Melhorar detalhes do edital**: Buscar itens e arquivos via PNCP API `/itens` e `/arquivos`
- **Crawling agendado**: Usar PNCP API para alimentar cache local automaticamente

### P2 - Melhorias
- Dashboard Comparativo
- Popular campo `ncm_detectados`
- Cache Redis para performance
- Refatorar App.jsx em componentes menores

### P3 - Futuro
- Scrapers estaduais (CE, ES, SP, RJ, RS, SC, MG)
- Sistema de favoritos/anotações (como Effecti)
- Exportação de resultados

## Endpoints Principais
- `GET /api/search/unified` - Busca unificada (PNCP tempo real + cache)
- `GET /api/search/local` - Busca apenas no cache local
- `POST /api/sync/batch-import` - Importação em massa
- `POST /api/dama/extrair-itens-filtrado` - Extração de itens DAMA
- `POST /api/dama/process` - Geração do kit DAMA (ZIP)

## Credenciais
- **Effecti:** claudio@gruposmartmedical.com.br / Mj@08080808 (acesso temporário)
- **PNCP API:** Sem autenticação (API pública)
- **Emergent LLM Key:** Disponível no ambiente (para Gemini/DAMA)
