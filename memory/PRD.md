# GSM - Buscador de Editais - PRD v59.0

## Visão Geral
Sistema de busca de licitações públicas com foco em medicamentos e saúde. 
Objetivo: Independência total de intermediários através de clonagem de fontes de dados.

## Status: ✅ OPERACIONAL (v59.0)

### Problema Resolvido
- **Antes:** Sistema dependente do Effecti, retornando apenas 24 resultados
- **Depois:** Sistema independente com 2453+ editais, retornando 500+ resultados para canabidiol

## Arquitetura de Sincronização v59.0

### Motor Effecti (a cada 15 min)
Clone da API Effecti que alimenta o banco local com dados de 22 portais:
- ComprasNet Federal
- PNCP
- BNC (Bolsa Nacional de Compras)
- BLL Compras
- Licitar Digital
- Compras Públicas
- E mais 15 portais regionais

### Fontes Diretas (a cada 30 min)
Acesso direto sem intermediário:
- PNCP (pncp.gov.br)
- ComprasNet (compras.dados.gov.br)
- BNC, BLL, Licitar Digital

### Jobs Configurados
1. 🔄 Motor Effecti → MongoDB Local (15 min)
2. 🌐 Fontes Diretas → MongoDB Local (30 min)
3. 🏠 Sync GSM Independente (15 min)
4. 🔔 Verificação de Alertas (30 min)
5. 📧 Alertas Email (diário/semanal)
6. 🛰️ Radares (8h/12h/24h)

## Schema GSM v57.0 (Padrão Effecti)

### Card de Resultado
```
┌─────────────────────────────────────────────────────────────┐
│ Portal: [NOME]  │ Licitação: [NUM] │ UASG: [XXX] │ ATIVA   │
├─────────────────────────────────────────────────────────────┤
│ 📍 CIDADE - UF / ÓRGÃO                                      │
│ OBJETO: [DESCRIÇÃO COMPLETA]                                │
├─────────────────────────────────────────────────────────────┤
│ Data Pub: DD/MM/YYYY  │  Abertura: DD/MM/YYYY  │  ID: xxx   │
├─────────────────────────────────────────────────────────────┤
│ GRUPO │ ITEM │ DESCRIÇÃO TÉCNICA     │ ME/EPP │ QTD │ VALOR │
│   1   │  #1  │ CANABIDIOL 100MG...  │  Não   │ 18  │ R$91k │
└─────────────────────────────────────────────────────────────┘
```

## Endpoints Principais

### Busca
- `GET /api/search/local?q=canabidiol&limit=500` - Busca local

### Sincronização
- `POST /api/clone/effecti` - Clone massivo do Effecti
- `POST /api/motor/sincronizar` - Força sincronização Effecti
- `POST /api/fontes-diretas/sincronizar` - Sincronização direta
- `GET /api/motor/status` - Status do motor

### Configuração
- `PUT /api/companies/{id}` - Empresas
- `PUT /api/radares/{id}` - Radares

## Credenciais
- **Effecti:** claudio@gruposmartmedical.com.br / Mj@08080808
- **Resend:** Configurado em .env
- **Emergent LLM:** Configurado em .env

## Próximos Passos

### P1 - DAMA IA E2E
- Testar geração de documentos .docx
- Templates: HC.docx (c1), Vip proposta.docx (outros)
- Tag: {{TEXTO_DAMA}}

### P2 - Melhorias
- Scraping direto de portais (BNC, BLL, etc.)
- Cache Redis
- Dashboard comparativo

## Arquivos Principais
- `/app/backend/services/motor_sincronizacao_gsm.py` - Motor Effecti
- `/app/backend/services/fontes_diretas_gsm.py` - Fontes diretas
- `/app/backend/services/busca_service_v2.py` - Serviço de busca
- `/app/backend/scheduler.py` - Jobs agendados
- `/app/frontend/src/App.jsx` - UI principal

## Changelog

### v59.0 (15/01/2026)
- ✅ Criado Motor de Sincronização Effecti
- ✅ Criado serviço de Fontes Diretas
- ✅ Removidos filtros agressivos da busca
- ✅ 500+ resultados para canabidiol
- ✅ Jobs automáticos configurados

### v57.0
- Schema GSM com tabela de 6 colunas
- Layout de alta densidade

### v53.0
- Independência total (corte de APIs externas)
- Busca 100% local
