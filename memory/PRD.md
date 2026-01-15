# GSM - Buscador de Editais
## Product Requirements Document (PRD)

### Versão Atual: v52.0 (Engenharia Reversa & Independência)

**Última Atualização:** 15/01/2026

---

## ✅ Features Implementadas

### P0 - Busca Principal (SISTEMA 100% GSM v52.0)
- [x] Busca em tempo real via API `/api/search/local`
- [x] **v52.0:** Schema GSM padronizado no MongoDB:
  - `id_gsm`: hash único do processo
  - `fonte_origem`: PNCP_OFICIAL | SCRAPER_MG | SCRAPER_SP
  - `dados_orgao`: {uasg, cnpj, nome, uf, municipio}
  - `itens_clonados`: array de itens do edital
  - `link_documento`: URL direta do PDF
- [x] Tabela de Itens (6 colunas): Grupo, Item, Descrição Técnica, ME/EPP, QTD, Valor Total
- [x] Metadados obrigatórios: UASG, Portal, Licitação no header do card
- [x] 3 Filtros independentes: Medicamento, Município, UF
- [x] Highlight amarelo nos termos + Badge "CONFIRMADO"
- [x] **BANIMENTO TOTAL "Effecti"** - `id_effecti` → `id_gsm`
- [x] Download seguro com fallback `link_portal`
- [x] Busca por aproximação (Regex: "canabi" → "canabidiol")

### P0 - Scheduler de Radares (v41.0)
- [x] Jobs APScheduler configurados:
  - Radares 8H: às 00:00, 08:00, 16:00
  - Radares 12H: às 08:00, 20:00
  - Radares 24H: às 08:00
- [x] Envio de emails via Resend
- [x] Controle de editais já enviados (evita duplicatas)
- [x] Assunto dinâmico: 🔔 [NOME DO RADAR]: Novo Edital para [TERMO]

### P0 - Central de Preços v43.0 (COMPLETO ✅)
- [x] **Backend** (`precos_service.py`):
  - Integração com `BuscaServiceV2` para busca local
  - Busca em histórico de 24 meses
  - Agregações: Mínimo, Máximo, Média, Mediana
  - Cache MongoDB com validade de 15 dias
  - Endpoint: `GET /api/precos/search?q={termo}&uf={uf}&limite={n}`
  
- [x] **Frontend** (aba "Preços"):
  - Big Numbers: Menor Preço, Preço Médio, Maior Preço
  - Tabela alta densidade: Órgão, UF, Descrição, QTD, Valor Unitário, Data, Fonte
  - Filtro por UF opcional (com CSS corrigido v45.0)
  - Período: últimos 24 meses
  - Fontes: PNCP + Base Local

### P1 - Gestão de Empresas v45.0 (NOVO ✅)
- [x] 10 slots de empresas editáveis (expandido de 4)
- [x] **Empresa 1 pré-cadastrada:** HC IMPORTAÇÕES EXPORTAÇÕES LTDA
  - CNPJ: 31.958.700/0001-17 | IE: 084.050.99-3
  - Endereço: Rua Domingos Dadalto, 127, Galpão 03, Rio Branco, Cariacica - ES
  - Contato: (11) 3164-4607 | WhatsApp: (11) 99989-2696
- [x] Aba "Configurações" com formulário completo de edição
- [x] Campos: Razão Social, CNPJ, IE, Endereço, Email, Telefone, WhatsApp
- [x] Integração com DAMA IA (seletor dinâmico de empresas)

### P1 - Minhas Listas (COMPLETO)
- [x] CRUD via API `/api/listas`
- [x] Limite de 5 listas por usuário
- [x] Radares de Atalho na pesquisa

### P1 - Radares de Email (COMPLETO v46.0 ✅)
- [x] CRUD via API `/api/radares` (GET, POST, PUT, DELETE)
- [x] Configuração de frequência (8h, 12h, 24h)
- [x] Campo de email para notificações
- [x] **v46.0:** Persistência MongoDB funcional
- [x] **v46.0:** Botão "Salvar Radar" funcional na UI

### P1 - Gestão de Empresas v46.0 (COMPLETO ✅)
- [x] 10 slots de empresas editáveis
- [x] API endpoints: `GET /api/empresas`, `POST /api/empresas/salvar`, `DELETE /api/empresas/{id}`
- [x] Persistência MongoDB com upsert
- [x] Aba "Configurações" com formulário completo
- [x] Empresa HC IMPORTAÇÕES pré-cadastrada:
  - CNPJ: 31.958.700/0001-17 | IE: 084.050.99-3
  - Endereço: Rua Domingos Dadalto, 127, Galpão 03, Rio Branco, Cariacica - ES
  - Telefone: (11) 3164-4607 | WhatsApp: (11) 99989-2696

### P1 - DAMA IA v46.0 (PRONTO PARA TESTE E2E)
- [x] **Frontend**:
  - Seleção dinâmica de empresas cadastradas
  - Campo de custo unitário para cálculo de margem
  - Upload de PDF do edital (máximo 15MB)
  - Upload de template Word (.docx)
  - Botão "Gerar Kit Licitação"
  - Tela de sucesso com botão Download + Fechar/Voltar
  
- [x] **Backend** (`dama_service.py`):
  - OCR via Gemini 2.5 Flash (`emergentintegrations`)
  - Extração de dados estruturados (órgão, itens, valores)
  - Cálculo tributário ICMS interestadual
  - Geração de proposta comercial via IA
  - Injeção no template Word (tag `{{TEXTO_DAMA}}`)
  - **v46.0:** Fallback: se não houver tag, adiciona ao final
  - **v46.0:** Busca empresa do banco de dados
  - **v46.0:** Validação de tamanho de arquivo (15MB)
  - Geração de declarações obrigatórias
  - Montagem de ZIP final

---

## 🔜 Próximas Tarefas

### P1 - DAMA IA - Teste E2E (CLIENTE REALIZAR)
- [ ] Upload de PDF real do edital
- [ ] Upload de template Word timbrado com tag `{{TEXTO_DAMA}}`
- [ ] Validar geração do ZIP com proposta preenchida

### P2 - Minhas Listas CRUD
- [ ] Implementar botões "Salvar Lista" no frontend

---

## Arquitetura

### Frontend (React)
```
/app/frontend/src/
├── App.jsx          # Componente principal v42.0
└── index.js
```

### Backend (FastAPI)
```
/app/backend/
├── server.py                    # Endpoints API
├── scheduler.py                 # APScheduler jobs
├── models/
│   ├── licitacao.py
│   └── notificacao.py
└── services/
    ├── busca_service_v2.py      # Busca com alto recall
    ├── pncp_search_service.py   # API PNCP
    ├── email_service.py         # Resend integration
    ├── radar_service.py         # Processamento de Radares v41.0
    └── dama_service.py          # Motor DAMA IA v42.0
```

### Endpoints API
| Endpoint | Método | Descrição |
|----------|--------|-----------|
| `/api/search/local` | GET | Busca editais com filtros |
| `/api/listas` | GET/POST | Listar/Criar listas |
| `/api/listas/{id}` | GET/PUT/DELETE | CRUD lista específica |
| `/api/radares` | GET/POST | Listar/Criar radares |
| `/api/radares/{id}` | GET/PUT/DELETE | CRUD radar específico |
| `/api/radares/{id}/executar` | POST | Executar radar manualmente |
| `/api/precos/search` | GET | Busca preços históricos |
| `/api/dama/process` | POST | Processar edital com IA |

---

## Integrações de Terceiros

| Serviço | Status | Uso |
|---------|--------|-----|
| PNCP API | ✅ Ativo | Fonte principal de editais |
| ComprasNet | ✅ Ativo | Fonte complementar |
| BNC | ✅ Ativo | Fonte complementar |
| Resend | ✅ Configurado | Envio de emails (alertas) |
| Gemini 2.5 Flash | ✅ Implementado | DAMA IA (OCR + Proposta) |

---

## Scheduler Jobs Configurados

| Job | Frequência | Descrição |
|-----|------------|-----------|
| Sincronização PNCP | 15 min | Atualiza editais do PNCP |
| Verificação Alertas | 30 min | Processa alertas locais |
| Matcher v2 | 30 min | Cruza editais com listas |
| Multi-Fonte | 1 hora | Sincroniza outras fontes |
| Limpeza Notificações | 03:00 | Remove notificações antigas |
| Alertas Diários | 08:00 | Envia emails diários |
| Alertas Semanais | Segunda 08:00 | Envia emails semanais |
| **Radares 8H** | 00:00, 08:00, 16:00 | Processa radares 8h |
| **Radares 12H** | 08:00, 20:00 | Processa radares 12h |
| **Radares 24H** | 08:00 | Processa radares diários |

---

## Credenciais (.env)

### Backend
- `MONGO_URL` - MongoDB local
- `RESEND_API_KEY` - Envio de emails
- `EMERGENT_LLM_KEY` - Gemini 2.5 Flash

### Frontend
- `REACT_APP_BACKEND_URL` - URL da API

---

## Feature Freeze (v41.0)

**ATENÇÃO:** As seguintes áreas estão CONGELADAS e não devem ser alteradas:
- ❄️ Aba Pesquisa (layout, filtros, cards, tabela de itens)
- ❄️ Aba Minhas Listas
- ❄️ Aba Radares
- ❄️ Metadados do header (UASG, Portal, Licitação)

---

*Atualizado em: 15/01/2026*
