# GSM - Buscador de Editais - PRD

## Problema Original
Construir o "GSM - Buscador de Editais", aplicação de busca de licitações 100% independente de dados, com buscas ao vivo em portais governamentais oficiais brasileiros.

## Funcionalidades Principais

### 1. Janela ANVISA (DAMA Intelligence v4)
- **Buscar Medicamento v4** com análise semântica de conteúdo:
  - Filtro Semântica Negativa: CBPF, certificações, registros → classificados como ROTINA
  - **JANELA ABERTA v2**: Somente publicações oficiais (DOU/ANVISA/CMED) com prova forte ativam
  - PNCP = Indicador de Mercado (badge laranja, NÃO ativa Janela Aberta)
  - Hierarquia de prova: DOU Desabastecimento > ANVISA Descontinuação > CMED > PNCP Indicador > Notícias > Rotina
  - Refinamento de conteúdo: busca real do DOU para classificar documentos ambíguos
  - 6 fontes simultâneas com priorização dinâmica
- Filtro temporal >=2025, Tag RECENTE 2026+
- Stress test: Ustequinumabe RE 992/2026 → rotina/BAIXO (CBPF)

### 2. Buscador de Editais & Preços
- Links clicáveis em TODAS as fontes
- Exportação Excel, gráficos de tendência

### 3. DAMA Vigência Normativa (P0) + Esclarecimento v2
- Validação de vigência integrada ao "Gerar Esclarecimento"
- Esclarecimento revisado juridicamente (Lei 14.133/2021)
- Seção obrigatória: Solicitação de Cópia do Processo Judicial
- Base legal: Art. 37 CF/88, Lei 12.527/2011 (LAI), Art. 5º Lei 14.133/2021

## Implementado
- **[2026-03-17]** Central de Preços, Excel, Filtro Período, Gráficos
- **[2026-03-18]** DAMA P0 Vigência, Links Fonte clicáveis
- **[2026-03-19]** Buscar Medicamento v1/v2
- **[2026-03-20]** DAMA v3 Inteligência Analítica:
  - Semântica negativa (CBPF/certificações = rotina)
  - Refinamento DOU (fetch conteúdo real)
  - Esclarecimento jurídico revisado + Processo Judicial
  - Campo busca limpa ao re-focar
- **[2026-03-20]** JANELA ABERTA v2 (P0 Fix):
  - PNCP não ativa mais Janela Aberta (agora é "Indicador de Mercado")
  - Janela Aberta requer publicação oficial DOU/ANVISA/CMED com prova forte
  - Badge laranja "INDICADOR PNCP" substitui badge vermelho
  - Testado: 9/9 testes backend + frontend 100%

## Backlog
- **(P1)** Refatorar App.jsx (~3600 linhas)
- **(P2)** DAMA Checklist Automatizado
- **(P2)** Automação Prova Documental (PDF)
- **(P3)** DAMA LMR (IN 428/2026), Radar de Importação
- **(P4)** Radar Farmacêutico, PowerBI ANVISA

## Limitações
- SEI-ANVISA: 403 Forbidden (sistema interno)
- Portal BI ANVISA: Sem filtros dinâmicos
- DOU: Alguns abstracts vazios (full-text no documento)
