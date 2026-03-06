# GSM - Buscador de Editais | PRD

## Problema Original
Sistema independente de busca de licitações cobrindo todos os portais do Brasil. Deve funcionar SEM dependência de terceiros (Effecti/Conlicitação).

## Arquitetura
- **Frontend:** React (App.jsx) + Tailwind + Shadcn
- **Backend:** FastAPI + MongoDB
- **Busca Primária:** MongoDB local (editais_clone) + PNCP API pública
- **DAMA IA:** Gemini (Emergent LLM Key)

## Implementado

### v76.0 - Sistema 100% Independente (06/03/2026)
- **Clonagem Conlicitação**: Script clonador_conlicitacao.py importa TODOS os editais para MongoDB local
- **Motor Independente**: motor_busca_unificado.py busca em MongoDB local + PNCP pública - ZERO dependência externa
- **Effecti REMOVIDO**: Proxy completamente eliminado do sistema
- **Ver Itens**: Botão colapsável em cada resultado, exibe itens do edital com destaque de palavras-chave
- **Clone Status API**: GET /api/clone/status retorna total de editais, portais cobertos
- **48 portais cobertos**: PNCP, BLL, BNC, ComprasNet, Compras Públicas, Licitações-e, Licitanet, BBMNet, BEC SP, etc.
- **Testado**: 10/10 backend, 7/7 frontend features. 100% pass rate.

### v75.1 - Conlicitação + Fix Email + Portais (06/03/2026)
- Conlicitação Proxy (agora REMOVIDO, substituído pelo clone)
- Portal nos resultados
- Fix email link None

### Anteriores
- DAMA IA v73.1, Radares, Listas, Cadastro empresas

## Cobertura dos 53 Portais

### Cobertos via MongoDB local (editais clonados - 48+ portais):
PNCP, BLL, BNC, BBMNet, Licitar Digital, Compras Públicas, ComprasNet,
Licitações-e, ComprasBR, BEC SP, portais estaduais, portais municipais,
Petronect, Licitanet, Conlicitação, Licitamais, e mais

### Cobertos via PNCP API pública (tempo real):
Todos federais, estaduais e municipais sob Lei 14.133/2021

## Backlog

### P1 - Melhorias
- Refatorar App.jsx (2400+ linhas) em componentes menores
- Cache Redis para buscas frequentes
- Dashboard Comparativo

### P2 - Expansão
- Scrapers independentes para portais não cobertos
- Verificar fix do link de email (DAMA IA)

### P3 - Limpeza
- Remover arquivos depreciados (effecti_proxy_service.py, conlicitacao_proxy_service.py)
- Remover scripts de teste antigos da raiz

## Credenciais
- Conlicitação (SÓ PARA CLONE): claudio@gruposmartmedical.com.br / Frcosta2022
- PNCP API: Sem autenticação
- Emergent LLM Key: Ambiente
