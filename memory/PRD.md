# GSM - Buscador de Editais | PRD

## Problema Original
Sistema de busca de licitações que CLONA O MÉTODO de busca do Conlicitação (53 portais) + PNCP API pública. Busca LIVE (tempo real, atualizada diariamente). TODOS os links de download apontam para os portais ORIGINAIS — ZERO dependência do Conlicitação para o usuário.

## Arquitetura
- **Frontend:** React (App.jsx) + Tailwind + Shadcn
- **Backend:** FastAPI (server.py)
- **Motor de Busca:** `motor_busca_gsm.py` — busca LIVE
  - Fonte 1: Conlicitação API (biddings.json) — cobre 53 portais
  - Fonte 2: PNCP API pública — cobre portais governo
- **Links:** Sempre do portal ORIGINAL (BLL, PNCP, ComprasNet, etc.)
- **DAMA IA:** Gemini (Emergent LLM Key)

## Implementado

### v77.0 - Clone do Método (09/03/2026)
- **Motor LIVE**: Busca em tempo real via API Conlicitação + PNCP
- **Links Originais**: NENHUM link aponta para conlicitacao.com.br
- **Ver Itens**: Botão colapsável mostra itens do edital com highlight de keywords
- **Testado**: 10/10 backend, 7/7 frontend. 0 links com conlicitação. 100% pass rate.

### Anteriores
- DAMA IA v73.1, Radares, Listas, Cadastro empresas
- Múltiplas correções de bugs (download, email, radar multi-termo)

## Cobertura dos 53 Portais

### Via Conlicitação API (LIVE):
BLL, BNC, BBMNet, Licitar Digital, Compras Públicas, ComprasNet,
Licitações-e, ComprasBR, BEC SP, portais estaduais, portais municipais,
Petronect, Licitanet, PNCP, e mais

### Via PNCP API (LIVE):
Todos federais, estaduais e municipais sob Lei 14.133/2021

## Backlog

### P1
- Refatorar App.jsx (2400+ linhas) em componentes menores
- Melhorar performance da busca (cache inteligente para termos frequentes)

### P2
- Dashboard comparativo
- Cache Redis
- Verificar fix do link de email (DAMA IA)

## Credenciais
- Conlicitação (para busca LIVE): claudio@gruposmartmedical.com.br / Frcosta2022
- PNCP API: Sem autenticação
- Emergent LLM Key: Ambiente
