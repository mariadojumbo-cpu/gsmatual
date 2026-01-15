# GSM - Buscador de Editais
## Product Requirements Document (PRD) v27.1

---

## 1. Visão Geral do Produto

**Nome:** GSM - Buscador de Editais  
**Versão:** 27.1 (Reconstituição Integral v10)  
**Última Atualização:** 15/01/2026

O GSM é uma plataforma de busca e monitoramento de editais de licitação focada no setor de saúde brasileiro. Permite que empresas do ramo farmacêutico e hospitalar encontrem oportunidades de negócio em licitações públicas.

---

## 2. Arquitetura do Sistema

### Stack Tecnológico
- **Frontend:** React 18 + Tailwind CSS + Lucide Icons
- **Backend:** FastAPI (Python)
- **Banco de Dados:** MongoDB
- **APIs Externas:** PNCP, ComprasNet, BNC
- **LLM:** Gemini 2.5 Flash (via Emergent LLM Key)
- **Email:** Resend API

### Estrutura de Arquivos
```
/app/
├── frontend/
│   └── src/
│       └── App.jsx          # Componente principal com 5 abas
├── backend/
│   ├── server.py            # API FastAPI
│   ├── services/
│   │   ├── busca_service_v2.py
│   │   ├── dama_service.py   # DAMA IA (Gemini)
│   │   ├── email_service.py  # Resend
│   │   └── pncp_search_service.py
│   └── models/
│       └── alerta.py
└── memory/
    └── PRD.md               # Este arquivo
```

---

## 3. Funcionalidades Implementadas

### ✅ Aba Pesquisa (ALTA DENSIDADE v10)
- **3 Filtros Independentes:** Medicamento, Município, UF
- **Cards de Alta Densidade:**
  - Header: Portal, UASG, Status, Número da Licitação
  - Órgão: Cidade - UF / Nome completo
  - Objeto: Descrição com highlight amarelo no termo buscado
  - Datas: Publicação e Abertura
  - Valor Estimado: Destaque visual
  - Tabela de Itens: #ID, Descrição Técnica, Qtd, Total
  - Botão: Baixar Edital Oficial
- **Busca Full-Text:** PNCP + ComprasNet + BNC + Base Local
- **Expansão de Termos:** Sinônimos de medicamentos (prolia→denosumabe)
- **Filtro Mata-Lixo:** Remove resultados irrelevantes

### ✅ Aba Minhas Listas (Atalhos)
- Até 10 listas customizadas por usuário
- Cada lista: nome + keywords (medicamentos)
- Botão "Pesquisar" executa busca automaticamente
- CRUD completo (criar, editar, deletar)

### ✅ Aba Radares (Alertas por E-mail)
- **Campos:** Nome, E-mail destinatário, Termos, Frequência
- **Frequências:** 8h, 12h, 24h
- CRUD completo via API `/api/radares`
- Scheduler APScheduler para envio automático
- Integração Resend para e-mails

### ✅ Aba Preços (Central de Preços)
- Consulta histórica de preços (24 meses)
- Busca por termo de medicamento
- Fonte: Base local + PNCP

### ✅ Aba DAMA IA
- Upload de PDF (Edital oficial)
- Upload de DOCX (Timbrado com {{TEXTO_DAMA}})
- Processamento via Gemini 2.5 Flash
- Geração de Kit ZIP com análise + proposta
- **Dependência:** EMERGENT_LLM_KEY configurada

### ✅ Aba Configurações
- Gestão de empresas (CNPJ, razão social)
- Configurações de faturamento

---

## 4. APIs Implementadas

### Radares
| Método | Endpoint | Descrição |
|--------|----------|-----------|
| GET | /api/radares | Lista todos os radares |
| POST | /api/radares | Cria novo radar |
| GET | /api/radares/{id} | Obtém radar por ID |
| PUT | /api/radares/{id} | Atualiza radar |
| DELETE | /api/radares/{id} | Deleta radar |
| POST | /api/radares/{id}/executar | Executa radar manualmente |

### Preços
| Método | Endpoint | Descrição |
|--------|----------|-----------|
| GET | /api/precos/search | Busca preços históricos |

### DAMA IA
| Método | Endpoint | Descrição |
|--------|----------|-----------|
| POST | /api/dama/process | Processa PDF+DOCX e gera ZIP |

### Busca
| Método | Endpoint | Descrição |
|--------|----------|-----------|
| GET | /api/search/local | Busca local com filtros |
| GET | /api/listas | Lista minhas listas |
| POST | /api/listas | Cria nova lista |

---

## 5. Integrações Externas

| Serviço | Uso | Status |
|---------|-----|--------|
| PNCP API | Dados de licitações | ✅ Ativo |
| ComprasNet | Dados federais | ✅ Ativo |
| BNC Compras | Dados BNC | ✅ Ativo |
| Resend | E-mail de alertas | ✅ Ativo |
| Gemini 2.5 Flash | DAMA IA | ✅ Ativo |

---

## 6. Variáveis de Ambiente

### Backend (.env)
```
MONGO_URL=mongodb://localhost:27017
DB_NAME=test_database
RESEND_API_KEY=re_xxx
EMERGENT_LLM_KEY=sk-emergent-xxx
```

### Frontend (.env)
```
REACT_APP_BACKEND_URL=https://tender-search-gsm.preview.emergentagent.com
```

---

## 7. Testes

### Testes Automatizados
- Arquivo: `/app/tests/test_backend_gsm.py`
- Total: 19 testes
- Cobertura: Radares CRUD, Preços, Busca, Listas
- Status: ✅ 100% passando

---

## 8. Backlog (Tarefas Futuras)

### P0 - Crítico
- [x] ~~Frontend v25.1 com 5 abas~~
- [x] ~~Backend Radares CRUD~~
- [x] ~~Backend Preços~~
- [x] ~~Backend DAMA IA~~

### P1 - Alta Prioridade
- [ ] Scheduler automático para Radares (8h/12h/24h)
- [ ] Dashboard comparativo de métricas
- [ ] Cache Redis para performance

### P2 - Média Prioridade
- [ ] Preencher campo `ncm_detectados`
- [ ] Autenticação de usuários
- [ ] Multi-tenant (múltiplas empresas)

### P3 - Baixa Prioridade
- [ ] Reativar scraper ComprasNet
- [ ] Scrapers estaduais (MG, PR, GO)

---

## 9. Histórico de Versões

| Versão | Data | Mudanças |
|--------|------|----------|
| v27.1 | 15/01/2026 | Reconstituição Elite: Cards com UASG, Órgão, Tabela de Itens. Código limpo e estável |
| v26.1 | 15/01/2026 | Restauração integral v10: Cards de alta densidade com UASG, Órgão, Tabela de Itens, Highlight amarelo |
| v25.1 | 15/01/2026 | Frontend com 5 abas, Backend Radares/Preços/DAMA IA |
| v24.0 | 14/01/2026 | Especificação inicial das abas |
| v4.6 | 13/01/2026 | Sistema de alertas P5 |
| v4.4 | 12/01/2026 | Filtro Mata-Lixo Radical |
| v10 | Original | Versão estável base |

---

## 10. Contatos

**Desenvolvedor:** Emergent AI Agent  
**Cliente:** Grupo Smart Medical  
**Usuário Principal:** Claudio (claudio@gruposmartmedical.com.br)
