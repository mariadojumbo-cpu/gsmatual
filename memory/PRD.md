# GSM - Buscador de Editais | PRD

## Problema Original
Sistema independente de busca de licitações cobrindo todos os portais do Brasil. Deve funcionar SEM dependência do Effecti.

## Arquitetura
- **Frontend:** React (App.jsx) + Tailwind + Shadcn
- **Backend:** FastAPI + MongoDB
- **Busca Primária:** PNCP API (independente) + Conlicitação (independente, 145k+ editais)
- **Busca Suplementar:** Effecti Proxy (temporário, será removido)
- **DAMA IA:** Gemini (Emergent LLM Key)

## Implementado

### v75.1 - Conlicitação + Fix Email + Portais (06/03/2026)
- **Conlicitação Proxy**: Login automático → busca via API REST (GET /biddings.json). 2.148 editais para "canabidiol"
- **Motor 3 fontes**: PNCP + Conlicitação + Effecti (opcional) em paralelo
- **Portal nos resultados**: Detecta portal pela URL (BLL, PNCP, Compras Públicas, ComprasNet, portais estaduais)
- **Fix email link None**: Prioriza link_pdf > link_portal > link_edital > fallback PNCP
- **Resultado**: 59 editais de 15+ portais sem depender do Effecti

### v75.0 - Sistema Independente (06/03/2026)
- Motor independente com PNCP como fonte primária
- Paginação PNCP (5 páginas, 50 resultados)
- Cache não-bloqueante (Effecti carrega em background)
- Fix download /compras/ → /editais/ definitivo em 3 camadas
- Botão Pesquisar em Radares

### Anteriores
- DAMA IA v73.1, Radares, Listas, Cadastro empresas

## Cobertura dos 53 Portais

### Cobertos via PNCP (Lei 14.133/2021):
Todos federais, estaduais e municipais

### Cobertos via Conlicitação (145k+ editais):
BLL, BNC, BBMNet, Licitar Digital, Compras Públicas, ComprasNet
Licitações-e, ComprasBR, BEC SP, portais estaduais, portais municipais
Petronect, Licitanet, Conlicitação

### Cobertos via Effecti (suplementar):
BLL, BNC, BBMNet, Licitar Digital, Compras Públicas, ComprasNet, Licitanet

## Bugs Resolvidos Definitivamente
- Download /compras/ → /editais/ (3 camadas)
- Radar multi-termo (limit=500 + PNCP primeiro termo)
- Email link None (prioriza link_pdf > link_portal)
- insertBefore crash (<a> tag)
- Cache bloqueante (retorna vazio enquanto carrega)

## Backlog

### P1 - Remover Effecti completamente
- Conlicitação já cobre os mesmos portais → remover effecti_proxy_service.py
- Testar cobertura completa sem Effecti

### P2 - Melhorias
- "Ver Itens" feature (Conlicitação já retorna itens com highlight)
- Cache Redis
- Refatorar App.jsx
- Dashboard Comparativo

## Credenciais
- Conlicitação: claudio@gruposmartmedical.com.br / Frcosta2022
- Effecti: claudio@gruposmartmedical.com.br / Mj@08080808
- PNCP API: Sem autenticação
- Emergent LLM Key: Ambiente
