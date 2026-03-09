# GSM - Buscador de Editais | PRD

## Problema Original
Sistema de busca de licitações 100% INDEPENDENTE. Clona o MÉTODO de busca (não os dados) para acessar portais de licitação diretamente. PDFs baixados DIRETO do governo. ZERO dependência de terceiros (Conlicitação, Effecti, etc.).

## Arquitetura Atual (v78.0)
- **Frontend:** React (App.jsx) + Tailwind + Shadcn
- **Backend:** FastAPI (server.py)
- **Motor de Busca:** `motor_independente.py` — 100% INDEPENDENTE
  - Fonte 1: PNCP API (pncp.gov.br) — Portal Nacional oficial
  - Fonte 2: Compras.gov.br API — dados federais
- **Download PDF:** Direto da API PNCP (sem autenticação)
- **Ver Itens:** Direto da API PNCP (sob demanda)
- **DAMA IA:** Gemini (Emergent LLM Key)

## Implementado

### v78.0 - 100% Independente (09/03/2026)
- Motor usa APENAS APIs públicas do governo (PNCP + Compras.gov.br)
- PDFs baixados DIRETO do PNCP: `pncp-api/v1/orgaos/{cnpj}/compras/{ano}/{seq}/arquivos/1`
- Itens carregados sob demanda via PNCP API: `/editais/itens/{cnpj}/{ano}/{seq}`
- Ver Itens com tabela (#, descrição, quantidade, valor)
- Keyword highlighting em amarelo
- Testado: 8/8 backend, 9/9 features. 0 links conlicitacao. 100% pass rate.

### Anteriores
- v77.0: Tentativa com Conlicitação live (removida)
- v73.1: DAMA IA, Radares, Listas, Cadastro empresas

## Cobertura
Por força de lei (14.133/2021), todos os portais devem publicar no PNCP:
BLL, BNC, BBMNet, ComprasNet, Compras Públicas, Licitanet, Licitações-e, etc.

## Backlog

### P1
- Refatorar App.jsx em componentes menores
- Melhorar descrição dos itens (alguns retornam texto curto)

### P2
- Dashboard comparativo
- Cache para buscas frequentes
- Verificar fix do link de email (DAMA IA)

## Credenciais
- PNCP API: Sem autenticação (pública)
- Compras.gov.br: Sem autenticação (pública)
- Emergent LLM Key: Ambiente
