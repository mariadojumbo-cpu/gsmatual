# GSM - Buscador de Editais | PRD

## Problema Original
Sistema de busca de licitações 100% INDEPENDENTE. Clona o MÉTODO de busca para acessar portais diretamente. PDFs servidos pelo nosso próprio backend (proxy do PNCP). ZERO dependência de terceiros.

## Arquitetura (v78.1)
- **Frontend:** React (App.jsx) + Tailwind + Shadcn
- **Backend:** FastAPI (server.py)
- **Motor de Busca:** `motor_independente.py`
  - PNCP API (pncp.gov.br) — fonte principal
  - Compras.gov.br API — complementar
- **Download PDF:** Nosso backend baixa do PNCP e serve ao usuário
  - Endpoint: `/api/editais/download/{cnpj}/{ano}/{seq}`
  - Sem aba em branco — download direto na mesma página
- **Ver Itens:** API PNCP sob demanda
- **DAMA IA:** Gemini (Emergent LLM Key)

## Implementado

### v78.1 - Download Proxy (09/03/2026)
- Proxy de download: nosso backend baixa PDF do PNCP e serve ao usuário
- Sem aba em branco — atributo `download` no link
- 3 links reportados pelo usuário: todos baixam com sucesso (277KB, 34KB, 372KB)

### v78.0 - Motor Independente (09/03/2026)
- Motor usa APENAS APIs públicas do governo (PNCP + Compras.gov.br)
- Itens carregados sob demanda via PNCP API
- Ver Itens com tabela e keyword highlighting

## Backlog
### P1
- Refatorar App.jsx em componentes menores
- Limpar arquivos depreciados

### P2
- Dashboard comparativo
- Cache para buscas frequentes
