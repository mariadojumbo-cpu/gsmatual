# GSM - Buscador de Editais (PRD)

## Problema Original
Sistema de busca de editais de licitação 100% independente. Módulo "Janela ANVISA" monitora fontes oficiais para detectar medicamentos em desabastecimento e correlacionar com oportunidades de licitação.

## Fluxo Principal
1. Sistema coleta dados: ANVISA News, DOU Seção 1, DOU Full Content, CMED Desabastecimento
2. Medicamentos aparecem como cards com nome em DESTAQUE + badge "JANELA ABERTA"
3. "Localizar Editais" → busca pregões → mostra itens filtrados pelo medicamento
4. "Ver Prova Documental" → abre link oficial ANVISA/DOU
5. "Gerar Esclarecimento" → texto técnico com dados da empresa

## Implementado
- [x] Motor de busca independente (PNCP + ComprasNet)
- [x] **Busca completa de itens** - tamanhoPagina=500 retorna TODOS os itens do edital
- [x] **Filtro inteligente de itens** - ao abrir "Ver Itens", os que contêm o termo buscado aparecem PRIMEIRO em destaque verde
- [x] Scraper CMED - 11 medicamentos com desabastecimento confirmado
- [x] Scraper ANVISA + DOU Seção 1 + Full Content Crawler
- [x] Cards com 3 botões: Localizar Editais, Ver Prova Documental, Gerar Esclarecimento
- [x] Modal de Esclarecimento com seleção de empresa + geração Gemini
- [x] Background processing, Índice de Oportunidade
- [x] DAMA IA, Central de Preços, Gestão de 10 empresas

## Fontes de Dados
1. CMED Desabastecimento (gov.br/anvisa/cmed/risco-de-desabastecimento)
2. ANVISA Notícias
3. DOU Seção 1 + Full Content Crawler
4. PNCP API + Compras.gov.br (licitações, itens completos)

## Backlog
### P0
- [ ] Refatorar App.jsx em componentes menores

### P1
- [ ] PDF do esclarecimento com timbrado da empresa
- [ ] Radar de Importação dedicado
- [ ] Descontinuação de Medicamentos ANVISA (MicroStrategy)

### P2
- [ ] Detecção de medicamentos com baixa concorrência
- [ ] Radar Farmacêutico unificado
