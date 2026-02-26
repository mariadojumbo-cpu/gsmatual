# GSM - Buscador de Editais | PRD

## Problema Original
Construir "GSM - Buscador de Editais", clone funcional do Effecti com identidade visual própria e DAMA IA. O GSM deve buscar editais em tempo real nos mesmos 22+ portais, com links para as páginas dos portais onde o operador pode baixar o edital quando necessário.

## Arquitetura
- **Frontend:** React (App.jsx) + Tailwind + Shadcn
- **Backend:** FastAPI + MongoDB
- **Busca:** Motor Unificado (Effecti Proxy + PNCP tempo real)
- **DAMA IA:** Gemini (Emergent LLM Key)

## Implementado

### v74.3 - Fix Radares + Data Final (26/02/2026)
- **Fix Radares Multi-Termo**: Motor passa limit=500 ao Effecti Proxy (era 50, causando perda de resultados)
- **Fix PNCP Multi-Termo**: PNCP busca apenas primeiro termo quando query tem vírgulas (API não suporta multi-termo)
- **Fix Data Final Frontend**: Campo `data_final` agora usa fallback `e.data_encerramento || e.data_final`
- **Resultado**: Radar "Canabidiol" retorna 28 resultados (era 2-3), highlight amarelo funciona

### v74.2 - Clone Funcional Completo (26/02/2026)
- **Effecti Proxy Service**: Carrega 5.820 avisos em background, busca por keyword local
- **Motor Busca Unificado**: Combina Effecti (22+ portais) + PNCP (API pública)
- **Filtro data futura**: Apenas editais ativos (data_final >= hoje)
- **Download = Página do portal**: Link abre portal do órgão (PNCP, BLL, BNC, etc.)
- **Cache 15min**: Avisos carregados em background na inicialização
- **PNCP Search Client**: Busca direta API pública, status=recebendo_proposta
- **Remoção Effecti**: Zero referências visíveis

### Anteriores
- DAMA IA v73.1, Radares, Listas, Cadastro empresas, Máscara moeda

## Cobertura de Portais (via Effecti Proxy)
PNCP, ComprasNet, BLL Compras, BNC, Licitar Digital, Compras Públicas, BBMNet, ComprasNet Bahia, ComprasRS, Compras Amazonas, Compras Goiás, e mais 15+ portais

## Backlog

### P1 - Scrapers Independentes (substituir proxy Effecti)
- Scraper BLL Compras
- Scraper BNC
- Scraper Licitar Digital
- Scraper Compras Públicas (API: apipcp.portaldecompraspublicas.com.br)
- Scraper BBMNet

### P2 - Melhorias
- Dashboard Comparativo
- Detalhes itens/arquivos via PNCP API
- Cache Redis
- Refatorar App.jsx (2.400+ linhas → componentes menores)

## Endpoints
- `GET /api/search/unified` - Busca Effecti + PNCP
- `POST /api/sync/batch-import` - Importação em massa
- `POST /api/dama/process` - Kit DAMA

## Credenciais
- Effecti: claudio@gruposmartmedical.com.br / Mj@08080808
- PNCP API: Sem autenticação
- Emergent LLM Key: Ambiente
