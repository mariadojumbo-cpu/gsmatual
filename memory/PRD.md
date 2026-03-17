# GSM - Buscador de Editais (PRD)

## Problema Original
Sistema de busca de editais de licitação 100% independente. Módulo principal: "Janela ANVISA" monitora ANVISA + DOU para detectar autorizações de importação excepcional de medicamentos por desabastecimento, e automatiza a correlação com oportunidades de licitação.

## Fluxo Principal
1. ANVISA publica alerta sobre medicamento (desabastecimento, importação excepcional, decisão judicial)
2. Sistema detecta e exibe nome do medicamento em destaque com link da prova documental
3. Usuário clica "Localizar Editais" → busca automática de pregões
4. Usuário clica "Gerar Esclarecimento" → texto técnico com dados da empresa selecionada
5. Texto inclui link ANVISA como prova documental para anexar ao processo

## Arquitetura
- Frontend: React (App.jsx ~2900 linhas)
- Backend: FastAPI + MongoDB
- Scraper v6: ANVISA news + DOU Seção 1 + Full Content Crawler
- IA: Gemini 2.5 Flash (Emergent LLM Key)
- Busca: PNCP + Compras.gov.br

## Implementado
- [x] Motor de busca independente (PNCP + ComprasNet)
- [x] Scraper ANVISA v6 (notícias + DOU Seção 1 + full content crawler)
- [x] Análise Gemini (11 campos estruturados)
- [x] Cards ANVISA com nome do medicamento em DESTAQUE
- [x] **Botão "Localizar Editais"** → pesquisa automática de pregões
- [x] **Botão "Ver Prova Documental"** → abre link ANVISA/DOU em nova aba
- [x] **Botão "Gerar Esclarecimento"** → modal com:
  - Seleção de empresa cadastrada
  - Geração de texto técnico (Gemini IA ou template)
  - Inclui dados da empresa (razão social, CNPJ, endereço)
  - Inclui link da publicação oficial como prova documental
  - Botão copiar texto
- [x] Dados estruturados: Resolução-RE, processo judicial, órgão, quantidade
- [x] Background processing (sem timeout no scraper)
- [x] Índice de Oportunidade com boosts
- [x] DAMA IA (geração de propostas)
- [x] Central de Preços
- [x] Gestão de 10 empresas com timbrado

## Endpoints API
- GET /api/anvisa/alertas - Lista alertas ordenados por índice
- POST /api/anvisa/atualizar - Inicia coleta em background
- POST /api/anvisa/esclarecimento - Gera texto de esclarecimento
- POST /api/anvisa/cruzar-licitacoes - Cruza medicamentos com licitações
- GET /api/search/unified - Busca de editais
- GET /api/empresas - Lista empresas cadastradas

## Backlog
### P0
- [ ] Refatorar App.jsx em componentes menores

### P1
- [ ] Integrar CMED Desabastecimento (scraper da página gov.br)
- [ ] Radar de Importação dedicado (dashboard só janelas abertas)
- [ ] PDF do esclarecimento (exportar em PDF com timbrado)

### P2
- [ ] Detecção de medicamentos com baixa concorrência
- [ ] Monitorar processos SEI
- [ ] Radar Farmacêutico unificado
