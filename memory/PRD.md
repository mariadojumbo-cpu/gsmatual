# GSM - Buscador de Editais - PRD v70.1

## Visão Geral
Sistema de busca de licitações públicas com foco em medicamentos e saúde.
Objetivo: Independência total de intermediários através de clonagem de fontes de dados.

## Status: ✅ OPERACIONAL (v70.1)

### Changelog v70.1 (22/01/2026)
- ✅ **P0 FIX: Botão BAIXAR KIT proeminente:**
  - Botão grande com gradiente verde e animação bounce
  - Link direto `<a href={blob}>` - usuário clica para baixar
  - Texto: "📥 BAIXAR KIT LICITAÇÃO .ZIP"
  - Zero chamadas programáticas (.click())
- ✅ **P1: Máscara de moeda automática:**
  - BRL: 1500 → R$ 1.500,00 (formato pt-BR)
  - USD: 1500 → $ 1,500.00 (formato en-US)
  - Prefixo destacado em fundo roxo
  - Estados separados: damaItemValorRaw (numérico) e damaItemValor (formatado)
- ✅ **Botão "Visualizar Edital Subido":**
  - Aparece após upload do PDF
  - Abre PDF em nova aba
  - Estilo azul claro
- ✅ **Remoção de campos tributários:**
  - Removido damaCusto
  - Sem campos de ICMS/Margem

### Changelog v67.1 (22/01/2026)
- ✅ **P0 FIX: Crash 'insertBefore' CORRIGIDO:**
  - ErrorBoundary wrapper
  - Containers estáticos com `display: block/none`
  - Keys prefixadas em mapeamentos

### Changelog v65.0 (16/01/2026)
- ✅ **NOVO FLUXO DAMA SIMPLIFICADO:**
  - Modal de cadastro de empresas DENTRO da aba DAMA
  - Lista de empresas com indicador de timbrado (✓ verde / ⚠ laranja)
  - Botão "+ Nova Empresa" para cadastro rápido
  - Campos manuais: Nº do Item + Valor Unitário
  - Upload do papel timbrado (.docx) no cadastro da empresa
- ✅ **Fix Download ZIP v65.0** - Técnica robusta com setTimeout e cleanup
- ✅ **Download automático** - ZIP baixa automaticamente após processamento
- ✅ **Modelos oficiais** - modelo_HC.docx e modelo_Vip.docx cadastrados
- ✅ **Backend testado** - ZIP de 161KB gerado corretamente

### Fluxo DAMA v66.0 (4 Passos)

1. **Empresa Proponente**
   - Lista empresas cadastradas
   - Botão "+ Nova Empresa" abre modal de cadastro
   - No modal: Razão Social, CNPJ, IE, Endereço, Telefone, WhatsApp, Email
   - Upload do Papel Timbrado (.docx) com tag `{{TEXTO_DAMA}}`

2. **Moeda da Proposta**
   - R$ Real (BRL) ou $ Dólar (USD)

3. **Item e Valor**
   - Campo para Nº do Item (ex: 1, 2, 15...)
   - Campo para Valor Unitário

4. **PDF(s) do Edital**
   - Upload de um ou múltiplos arquivos PDF
   - Botão "GERAR KIT LICITAÇÃO"

5. **Resultado**
   - Tela de sucesso sem erros
   - Link "Baixar ZIP" clicável diretamente (não mais um botão)
   - Stats: Empresa, Item, Valor, Moeda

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
  - Timbrados salvos em `/app/backend/uploads/timbrados/`

**2. Na aba DAMA:**
- Selecionar empresa (que já tem timbrado cadastrado)
- Escolher moeda (R$ ou $)
- Subir PDF do Edital
- Clicar "Extrair Itens do Edital"
- Configurar itens (checkbox + preço unitário)
- Gerar Kit Licitação

### Endpoints DAMA
- `POST /api/dama/extrair-itens` - Extrai itens do PDF
- `POST /api/dama/process` - Processa e gera ZIP (usa timbrado cadastrado)
- `POST /api/empresas/{id}/timbrado` - Upload de timbrado
- `GET /api/empresas/{id}/timbrado` - Verificar timbrado

## Próximas Tarefas

### P1 - Tabela Interativa de Itens com OCR
- Após upload do PDF, usar OCR para extrair itens do edital
- Exibir tabela com checkbox para selecionar itens
- Permitir input de preço por item selecionado

### P2 - Scrapers Independentes
- Desenvolver scrapers para 22 portais (PNCP, ComprasNet, BLL, BNC, etc.)
- Substituir solução temporária de clonagem de dados

### Backlog
- Dashboard Comparativo (P6)
- Preencher campo `ncm_detectados` nos resultados
- Implementar cache Redis para otimização
- Refatorar App.jsx (2000+ linhas) em componentes menores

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
- `POST /api/empresas/{id}/timbrado` - Upload timbrado
- `GET /api/empresas/{id}/timbrado` - Verificar timbrado

### Configuração
- `GET /api/empresas` - Lista empresas (inclui timbrado_nome)
- `POST /api/empresas/salvar` - Salvar dados da empresa
- `PUT /api/radares/{id}` - Radares

## Credenciais
- **Effecti:** claudio@gruposmartmedical.com.br / Mj@08080808
- **Resend:** Configurado em .env
- **Emergent LLM:** Configurado em .env

## Arquivos Principais
- `/app/backend/services/motor_sincronizacao_gsm.py` - Motor Effecti
- `/app/backend/services/dama_service.py` - DAMA IA
- `/app/backend/uploads/timbrados/` - Timbrados salvos
- `/app/frontend/src/App.jsx` - UI principal (v63.0)
- `/app/tests/test_v63_timbrado.py` - Testes automatizados

## Próximos Passos
1. ✅ ~~Testar E2E do DAMA com upload real~~ (13/13 testes passaram)
2. Construir scrapers independentes para os 22 portais identificados
2. Persistir timbrado no banco (upload → base64 → MongoDB)
3. Melhorar scrapers diretos para BNC, BLL
