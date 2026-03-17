# GSM - Buscador de Editais (PRD)

## Problema Original
Sistema de busca de editais de licitação 100% independente. Módulo principal: "Janela ANVISA" monitora fontes oficiais para detectar medicamentos em desabastecimento e autorizações de importação, correlacionando com oportunidades de licitação.

## Fluxo Principal
1. Sistema coleta dados de 5 fontes: ANVISA News, DOU Seção 1, DOU Full Content, CMED Desabastecimento
2. Medicamentos aparecem como cards com nome em DESTAQUE + badge "JANELA ABERTA"
3. Usuário clica "Localizar Editais" → busca automática de pregões
4. Usuário clica "Ver Prova Documental" → abre link oficial ANVISA/DOU
5. Usuário clica "Gerar Esclarecimento" → texto técnico com dados da empresa

## Arquitetura
- Frontend: React (App.jsx ~3000 linhas)
- Backend: FastAPI + MongoDB
- Scrapers: ANVISA news + DOU Seção 1 + DOU Full Content + CMED
- IA: Gemini 2.5 Flash (Emergent LLM Key)
- Busca: PNCP + Compras.gov.br

## Implementado
- [x] Motor de busca independente (PNCP + ComprasNet)
- [x] Scraper ANVISA notícias
- [x] Scraper DOU Seção 1 + Full Content Crawler
- [x] **Scraper CMED** - coleta medicamentos com desabastecimento confirmado
  - 11 medicamentos: Amicacina, Aminofilina, Dopamina, Dipirona, Imunoglobulina, Magnésio, Fitomenadiona, Salbutamol, Ocitocina, Heparina Suína, Heparina Bovina
  - Com dose, fase e janela_importacao=true
  - Lógica diária: quem entrou aparece, quem saiu some
- [x] Cards com 3 botões: Localizar Editais, Ver Prova Documental, Gerar Esclarecimento
- [x] Modal de Esclarecimento com seleção de empresa cadastrada
- [x] Geração de texto técnico (Gemini + template fallback)
- [x] Background processing (sem timeout)
- [x] DAMA IA, Central de Preços, Gestão de 10 empresas

## Fontes de Dados
1. ANVISA Notícias
2. DOU Seção 1 (Resolução-RE, decisão judicial)
3. DOU Full Content Crawler
4. **CMED Desabastecimento** (gov.br/anvisa/cmed/risco-de-desabastecimento)
5. PNCP + Compras.gov.br (licitações)

## Backlog
### P0
- [ ] Refatorar App.jsx em componentes menores

### P1
- [ ] PDF do esclarecimento com timbrado da empresa
- [ ] Radar de Importação dedicado (dashboard só janelas abertas)
- [ ] Descontinuação de Medicamentos ANVISA (MicroStrategy dashboard)

### P2
- [ ] Detecção de medicamentos com baixa concorrência
- [ ] Radar Farmacêutico unificado
