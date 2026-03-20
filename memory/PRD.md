# GSM - Buscador de Editais - PRD

## Problema Original
Construir o "GSM - Buscador de Editais", aplicação de busca de licitações 100% independente de dados, com buscas ao vivo em portais governamentais oficiais brasileiros.

## Funcionalidades Principais

### 1. Janela ANVISA (com Busca Inteligente DAMA v2)
- Monitorar fontes oficiais (ANVISA, DOU, CMED)
- **Buscar Medicamento v2**: Consulta 6 fontes simultâneas com priorização dinâmica:
  - DOU (frases exatas: desabastecimento, dispensa de licitação)
  - CMED Risco de Desabastecimento
  - Base de Alertas GSM
  - Notícias ANVISA
  - PNCP Licitações Desertas/Fracassadas
  - ANVISA Descontinuação
- **Filtro Temporal**: Oculta resultados anteriores a 01/01/2025
- **Tag [RECENTE]**: Documentos 2026 marcados e priorizados
- **JANELA ABERTA**: Detecção automática via PNCP Contratação Direta/Dispensa
- **Prioridade Dinâmica**: Keywords + recência (30-90 dias) + obsolescência (>6 meses)
- Cards com botões: Localizar Editais, Ver Prova Documental, Gerar Esclarecimento

### 2. Buscador de Editais & Preços
- Busca geral de licitações em portais governamentais
- Central de Preços com filtro de período (3-24 meses)
- Links clicáveis em TODAS as fontes (PNCP, Licitar Digital, ComprasNet, BNC, BLL Compras)
- Exportação Excel com logo GSM

### 3. DAMA - Validador de Vigência Normativa (P0)
- Scraping automático de resoluções CMED/ANVISA
- Painel de validação integrado ao modal "Gerar Esclarecimento"
- Bloqueio automático com override checkbox

## O que foi implementado

### Completo
- **[2026-03-17] Central de Preços v44**: filtragem, agrupamento, tendências
- **[2026-03-17] Exportar Excel**: .xlsx com logo GSM
- **[2026-03-17] Filtro de Período + Gráficos de Tendência**
- **[2026-03-18] DAMA P0 - Filtro de Vigência Automático**
- **[2026-03-18] Links clicáveis TODOS os portais de fonte**
- **[2026-03-19] Buscar Medicamento v1**: 5 fontes, cards com badges
- **[2026-03-20] Buscar Medicamento v2 DAMA Intelligence**:
  - Filtro temporal >=2025 (elimina obsoletos)
  - Tag [RECENTE] para 2026+
  - Detecção JANELA ABERTA via PNCP (Contratação Direta, Dispensa Emergencial)
  - DOU busca por frases exatas (desabastecimento, dispensa)
  - Priorização dinâmica por keywords + recência
  - Regra obsolescência 6 meses
  - Somatropina: 32+ resultados, JANELA ABERTA=true
  - Ustequinumabe: 22 resultados, DISPENSA EMERGENCIAL detectada

### Backlog Priorizado
- **(P1)** Refatorar App.jsx (~3600 linhas) em componentes menores
- **(P2)** DAMA Checklist Automatizado
- **(P2)** Automação de Prova Documental (PDF direto)
- **(P3)** DAMA - Integração LMR (IN 428/2026)
- **(P3)** Dashboard "Radar de Importação"
- **(P4)** "Radar Farmacêutico" unificado, PowerBI ANVISA, decisões judiciais

## Key API Endpoints
- `GET /api/anvisa/buscar-medicamento?q=` - Busca inteligente 6 fontes DAMA v2
- `POST /api/anvisa/esclarecimento` - Gera texto com validação DAMA
- `GET /api/precos/search?q=&meses=&uf=` - Central de Preços
- `GET /api/dama/vigencia/stats` - Estatísticas vigência CMED
- `POST /api/dama/vigencia/validar-esclarecimento` - Validar normas-chave

## Limitações Conhecidas
- **SEI-ANVISA**: Retorna 403 - sistema interno não acessível
- **Portal BI ANVISA**: Sem filtros dinâmicos, apenas navegação
- **DOU**: Alguns abstracts vazios (full-text no documento, não no índice)
