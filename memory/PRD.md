# GSM - Buscador de Editais
## Product Requirements Document (PRD)

### Visão Geral
Sistema de busca de licitações públicas para o setor de saúde, focado em medicamentos e equipamentos médicos. Integra múltiplas fontes de dados (PNCP, ComprasNet, BNC) e oferece ferramentas de monitoramento e automação.

### Versão Atual: v30.0 (Reconstituição Integral v10)

---

## ✅ Features Implementadas

### P0 - Busca Principal (CONCLUÍDO)
- [x] Busca em tempo real via API `/api/search/local`
- [x] Integração com PNCP, ComprasNet, BNC
- [x] Cards de resultados com layout de **Alta Densidade**:
  - Header: Portal, UASG, Número da Licitação
  - Órgão em destaque
  - Tabela de Itens (ID, Descrição, Qtd, Total)
  - Datas de Publicação e Abertura
  - Valor Estimado
  - Botão "Baixar Edital"
- [x] Highlight do termo buscado
- [x] 3 filtros independentes: Produto, Município, UF

### P1 - Minhas Listas (CONCLUÍDO)
- [x] CRUD de listas via API `/api/listas`
- [x] Limite de 5 listas por usuário
- [x] Busca rápida ao clicar na lista
- [x] Radares de Atalho na tela de Pesquisa

### P1 - Radares de Email (CONCLUÍDO)
- [x] CRUD de radares via API `/api/radares`
- [x] Configuração de frequência (8h, 12h, 24h)
- [x] Campo de e-mail para notificações
- [x] Termos de busca configuráveis

### P1 - Central de Preços (PARCIAL)
- [x] Interface de busca histórica
- [ ] Integração com API PNCP de preços históricos

### P1 - DAMA IA (PARCIAL)
- [x] Interface com 2 campos de upload (PDF + DOCX)
- [x] Botão "Gerar Kit"
- [ ] Backend de processamento com Gemini 3 Flash

### Lógica de Higiene v30.0 (CONCLUÍDO)
- [x] Selecionar lista/radar limpa campo de busca manual
- [x] Digitar busca manual desmarca lista/radar selecionado

---

## 🔜 Próximas Tarefas

### P1 - Ativar Scheduler de Radares
- Implementar APScheduler para execução periódica
- Enviar emails via Resend quando houver matches

### P1 - DAMA IA Backend
- Implementar OCR de PDF do edital
- Gerar proposta via Gemini 3 Flash
- Injetar texto no template Word ({{TEXTO_DAMA}})
- Criar ZIP com arquivos processados

### P2 - Central de Preços API
- Integrar com endpoint PNCP de preços históricos
- Exibir histórico de 24 meses

---

## Arquitetura

### Frontend (React)
```
/app/frontend/src/
├── App.jsx          # Componente principal v30.0
├── index.js
└── components/ui/   # Shadcn components
```

### Backend (FastAPI)
```
/app/backend/
├── server.py                    # Endpoints API
├── models/
│   ├── licitacao.py
│   └── notificacao.py
└── services/
    ├── busca_service_v2.py      # Busca com alto recall
    ├── pncp_search_service.py   # API PNCP
    ├── email_service.py         # Resend integration
    └── dama_service.py          # Gemini integration (parcial)
```

### Endpoints API
| Endpoint | Método | Descrição |
|----------|--------|-----------|
| `/api/search/local` | GET | Busca editais com filtros |
| `/api/listas` | GET/POST | Listar/Criar listas |
| `/api/listas/{id}` | GET/PUT/DELETE | CRUD lista específica |
| `/api/radares` | GET/POST | Listar/Criar radares |
| `/api/radares/{id}` | GET/PUT/DELETE | CRUD radar específico |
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
| Gemini 3 Flash | 🔧 Parcial | DAMA IA (texto) |

---

## Histórico de Versões

| Versão | Data | Mudanças |
|--------|------|----------|
| v30.0 | 2026-01-15 | Reconstituição integral v10, conexão API real, Tabela de Itens |
| v28.0 | 2026-01-14 | Refatoração de tabs, Lógica de Higiene |
| v27.1 | 2026-01-13 | Tentativa de conexão API (rejeitada) |
| v26.1 | 2026-01-12 | Layout Alta Densidade (rejeitada) |

---

## Testes

### Backend (pytest)
- Arquivo: `/app/tests/test_backend_gsm.py`
- Resultados: 19/19 testes passando
- Cobertura: Health, Listas, Radares, Search, Preços

### Frontend (Playwright)
- Navegação entre abas
- Busca com resultados reais
- Lógica de Higiene
- Card com Tabela de Itens

---

## Credenciais (.env)

### Backend
- `MONGO_URL` - MongoDB local
- `RESEND_API_KEY` - Envio de emails
- `EMERGENT_LLM_KEY` - Gemini/OpenAI

### Frontend
- `REACT_APP_BACKEND_URL` - URL da API

---

*Atualizado em: 2026-01-15*
