# GSM - Buscador de Editais - PRD v61.0

## Visão Geral
Sistema de busca de licitações públicas com foco em medicamentos e saúde.
Objetivo: Independência total de intermediários através de clonagem de fontes de dados.

## Status: ✅ OPERACIONAL (v61.0)

### Changelog v61.0 (16/01/2026)
- ✅ **Logo Grupo Smart Medical** implementado no header e footer
- ✅ **DAMA IA v61.0** - Motor de Propostas atualizado:
  - Seleção de Moeda (R$ Real ou $ Dólar)
  - Extração de itens do edital para configuração
  - Configurador interativo de itens (checkbox + preço)
- ✅ Versão atualizada em toda a interface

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

## DAMA IA v61.0 - Motor de Propostas

### Fluxo Atualizado
1. **Upload PDF** - Edital oficial
2. **Extrair Itens** - Usa Gemini 2.5 Flash para OCR
3. **Configurar Itens** - Usuário marca quais participar e informa preço
4. **Selecionar Moeda** - R$ Real ou $ Dólar
5. **Selecionar Empresa** - HC ou VIP (templates diferentes)
6. **Upload Template** - .docx com {{TEXTO_DAMA}}
7. **Gerar Kit** - ZIP com proposta e declarações

### Endpoints DAMA
- `POST /api/dama/extrair-itens` - Extrai itens do PDF
- `POST /api/dama/process` - Processa e gera ZIP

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
- `GET /api/search/local?q=canabidiol&limit=500` - Busca local (500+ resultados)

### Sincronização
- `POST /api/clone/effecti` - Clone massivo do Effecti
- `POST /api/motor/sincronizar` - Força sincronização Effecti
- `POST /api/fontes-diretas/sincronizar` - Sincronização direta
- `GET /api/motor/status` - Status do motor

### Configuração
- `PUT /api/companies/{id}` - Empresas
- `PUT /api/radares/{id}` - Radares

### DAMA
- `POST /api/dama/extrair-itens` - Extrai itens do PDF
- `POST /api/dama/process` - Processa e gera ZIP

## Credenciais
- **Effecti:** claudio@gruposmartmedical.com.br / Mj@08080808
- **Resend:** Configurado em .env
- **Emergent LLM:** Configurado em .env

## Arquivos Principais
- `/app/backend/services/motor_sincronizacao_gsm.py` - Motor Effecti
- `/app/backend/services/fontes_diretas_gsm.py` - Fontes diretas
- `/app/backend/services/busca_service_v2.py` - Serviço de busca
- `/app/backend/services/dama_service.py` - DAMA IA
- `/app/backend/scheduler.py` - Jobs agendados
- `/app/frontend/src/App.jsx` - UI principal

## Próximos Passos

### P0 - Download ZIP (verificar)
- Testar download real do ZIP gerado pelo DAMA
- Verificar headers Content-Type e Content-Disposition

### P2 - Melhorias
- Scraping direto de portais (BNC, BLL, etc.)
- Cache Redis
- Dashboard comparativo
