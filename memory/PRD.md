# GSM - Buscador de Editais - PRD v63.0

## Visão Geral
Sistema de busca de licitações públicas com foco em medicamentos e saúde.
Objetivo: Independência total de intermediários através de clonagem de fontes de dados.

## Status: ✅ OPERACIONAL (v63.0)

### Changelog v63.0 (16/01/2026)
- ✅ **Fix crash "insertBefore"** - Keys únicas em todos os mapeamentos
- ✅ **Novo fluxo DAMA em 4 passos:**
  1. Selecione a Empresa (com timbrado cadastrado)
  2. Escolha a Moeda (Real ou Dólar)
  3. Suba o PDF do Edital
  4. Configure itens e preços
- ✅ **Cadastro de empresas com timbrado** - Campo de upload .docx na aba Configurações
- ✅ **Indicador de timbrado** - Alerta laranja se empresa não tem template
- ✅ **Fix download ZIP** - Blob com URL.createObjectURL funcional

### Changelog v61.0 (16/01/2026)
- ✅ **Logo Grupo Smart Medical** implementado no header e footer
- ✅ **Seletor de moeda** (R$ Real ou $ Dólar)
- ✅ **Extração de itens** do edital via Gemini 2.5 Flash

## Arquitetura de Sincronização v59.0

### Motor Effecti (a cada 15 min)
Clone da API Effecti que alimenta o banco local com dados de 22 portais.

### Jobs Configurados
1. 🔄 Motor Effecti → MongoDB Local (15 min)
2. 🌐 Fontes Diretas → MongoDB Local (30 min)
3. 🏠 Sync GSM Independente (15 min)

## DAMA IA v63.0 - Motor de Propostas

### Novo Fluxo (Passo a Passo)

**1. Gestão de Empresas (Pré-requisito):**
- Na aba **Configurações**, cadastrar empresas com:
  - Razão Social, CNPJ, IE
  - Endereço, Telefone, WhatsApp, Email
  - **Upload do Papel Timbrado (.docx)** com tag `{{TEXTO_DAMA}}`

**2. Na aba DAMA:**
- Selecionar empresa (que já tem timbrado cadastrado)
- Escolher moeda (R$ ou $)
- Subir PDF do Edital
- Clicar "Extrair Itens do Edital"
- Configurar itens (checkbox + preço unitário)
- Gerar Kit Licitação

### Endpoints DAMA
- `POST /api/dama/extrair-itens` - Extrai itens do PDF
- `POST /api/dama/process` - Processa e gera ZIP

## Schema GSM v57.0

### Card de Resultado
```
┌─────────────────────────────────────────────────────────────┐
│ Portal: [NOME]  │ Licitação: [NUM] │ UASG: [XXX] │ ATIVA   │
├─────────────────────────────────────────────────────────────┤
│ 📍 CIDADE - UF / ÓRGÃO                                      │
│ OBJETO: [DESCRIÇÃO COMPLETA]                                │
├─────────────────────────────────────────────────────────────┤
│ GRUPO │ ITEM │ DESCRIÇÃO TÉCNICA     │ ME/EPP │ QTD │ VALOR │
└─────────────────────────────────────────────────────────────┘
```

## Endpoints Principais

### Busca
- `GET /api/search/local?q=canabidiol&limit=500` - 500+ resultados

### Sincronização
- `POST /api/clone/effecti` - Clone massivo
- `POST /api/motor/sincronizar` - Força sync
- `GET /api/motor/status` - Status

### DAMA
- `POST /api/dama/extrair-itens` - Extrai itens
- `POST /api/dama/process` - Gera ZIP

### Configuração
- `PUT /api/companies/{id}` - Empresas
- `PUT /api/radares/{id}` - Radares

## Credenciais
- **Effecti:** claudio@gruposmartmedical.com.br / Mj@08080808
- **Resend:** Configurado em .env
- **Emergent LLM:** Configurado em .env

## Arquivos Principais
- `/app/backend/services/motor_sincronizacao_gsm.py` - Motor Effecti
- `/app/backend/services/dama_service.py` - DAMA IA
- `/app/frontend/src/App.jsx` - UI principal (v63.0)

## Próximos Passos
1. Testar E2E do DAMA com upload real
2. Persistir timbrado no banco (upload → base64 → MongoDB)
3. Melhorar scrapers diretos para BNC, BLL
