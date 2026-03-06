# GSM - Buscador de Editais | PRD

## Problema Original
Construir "GSM - Buscador de Editais", sistema independente de busca de licitações cobrindo todos os portais do Brasil. Deve funcionar SEM dependência do Effecti.

## Arquitetura
- **Frontend:** React (App.jsx) + Tailwind + Shadcn
- **Backend:** FastAPI + MongoDB
- **Busca Primária:** PNCP API (independente, cobre todos os portais por lei)
- **Busca Suplementar:** Effecti Proxy (temporário, portais privados)
- **DAMA IA:** Gemini (Emergent LLM Key)

## Implementado

### v75.0 - Sistema Independente (06/03/2026)
- **Motor independente**: PNCP como fonte primária, Effecti como suplemento opcional
- **Paginação PNCP**: Busca até 5 páginas (50 resultados) por termo
- **Multi-termo**: Para buscas com vírgulas, faz 3 buscas PNCP paralelas + 1 Effecti
- **Portal nos resultados**: Cada resultado mostra portal de origem (PNCP (UF), BLL, ComprasNet, etc.)
- **Cache não-bloqueante**: Effecti carrega em background, busca funciona imediatamente via PNCP
- **Fix download definitivo**: URLs PNCP convertidas /compras/ → /editais/ em 3 camadas (PNCP client, Effecti proxy, frontend getBidDownloadUrl)
- **Botão Pesquisar em Radares**: Cada radar tem botão "Pesquisar Editais"
- **Fix Radares multi-termo**: PNCP busca primeiro termo, Effecti busca todos
- **Resultado**: 54 resultados para "canabidiol" de 15 portais, 0 links /compras/

### v74.x - Clone Funcional (26/02/2026)
- Effecti Proxy Service, Motor Busca Unificado, Filtro data futura
- Download = Página do portal, Cache 15min, PNCP Search Client
- Remoção de referências Effecti na UI

### Anteriores
- DAMA IA v73.1, Radares, Listas, Cadastro empresas, Máscara moeda

## Cobertura dos 53 Portais

### Cobertos via PNCP (Lei 14.133/2021 - obrigatório):
Federais: gov.br/compras, gov.br/pncp, TransfereGov
Estaduais: SP, MG, RJ, ES, PE, SC, GO, RS, PR, MA, PI, CE, AL, PB, SE, TO, BA, MT, MS, AM, PA, AP, RO, AC, RR, DF
BEC SP, SIGA RJ, PE Integrado, E-Lic SC, ComprasNet GO

### Cobertos via Effecti (suplementar, temporário):
BLL, BNC, BBMNet, Licitar Digital, Compras Públicas, ComprasNet, Licitanet

### Não cobertos ainda (portais privados com CAPTCHA/login):
Licitações-e, ComprasBR, Licitamais Brasil, Conlicitação, Brasil317
Pregão Online Banrisul, Licitações Caixa, Petronect
Compra Aberta, Bolsanet, Pregao.net, BRConectado
SelCorp, M2A Compras, SMAR, Ekronos, VA Sistemas

## Bugs Resolvidos Definitivamente
- **Download /compras/ vs /editais/**: Corrigido em 3 camadas. NUNCA mais usar `/compras/`.
- **Radar multi-termo**: Motor paginado + PNCP primeiro termo.
- **insertBefore crash**: <a> tag substituiu .click() programático.
- **Cache bloqueante**: Effecti retorna vazio enquanto carrega, PNCP responde imediato.

## Backlog

### P1 - Scrapers Independentes (substituir Effecti)
- Scraper BLL Compras (tem CAPTCHA - precisa solução)
- Scraper BNC (sem API pública)
- Scraper Licitar Digital (sem API pública)
- Scraper Compras Públicas (tem API: apipcp.portaldecompraspublicas.com.br)
- Scraper BBMNet (sem API pública)

### P2 - Melhorias
- Dashboard Comparativo
- Cache Redis (substituir cache em memória)
- Refatorar App.jsx (2.400+ linhas → componentes menores)

## Endpoints
- `GET /api/search/unified` - Busca PNCP + Effecti (opcional)
- `POST /api/dama/process` - Kit DAMA
- `GET /api/listas` - Listas do usuário
- `GET /api/radares` - Radares do usuário

## Credenciais
- Effecti: claudio@gruposmartmedical.com.br / Mj@08080808
- PNCP API: Sem autenticação
- Emergent LLM Key: Ambiente
