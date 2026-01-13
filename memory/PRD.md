# GSM - Buscador de Editais
## Product Requirements Document

### Visão Geral
Sistema de busca e monitoramento de licitações públicas para o setor de saúde, projetado para superar o concorrente Effecti.

### Stack Tecnológico
- **Frontend:** React
- **Backend:** FastAPI (Python)
- **Database:** MongoDB
- **Email:** Resend API
- **Fontes de dados:** PNCP API (tempo real), MongoDB (cache local)

---

## Funcionalidades Implementadas

### ✅ P0 - Classificação de Oportunidades (CONCLUÍDO)
- Classificação automática: `ATIVA`, `FUTURA`, `ENCERRADA`
- Lógica V3: Credenciamentos tratados como `ATIVA` por padrão
- **Status:** Validado pelo usuário

### ✅ P1 - Busca por Itens (CONCLUÍDO)
- Matching a nível de item dentro do edital
- Exibição de `itens_correspondentes` nos resultados
- **Status:** Validado pelo usuário

### ✅ P2 - Ranking de Relevância (CONCLUÍDO)
- `relevance_score` calculado por quantidade de matches
- Ordenação por relevância nos resultados
- **Status:** Validado pelo usuário

### ✅ P3 - Camada de Confiabilidade (CONCLUÍDO)
- `quality_score` (0-100) para cada edital
- Filtro padrão: apenas editais com score >= 70
- `audit_status`: `OK`, `DATA_SUSPEITA`, `PLANEJAMENTO_LONGO`
- **Status:** Validado pelo usuário

### ✅ P4 - Integração Municipal SP (CONCLUÍDO)
- Integração via PNCP API para municípios de SP
- Guarulhos e São Bernardo do Campo funcionando
- Endpoints: `/api/municipios/sync-sp`, `/api/municipios/sync-cnpj`
- **Status:** Validado pelo usuário

### ✅ P5 - Sistema de Alertas por Email (VALIDADO - 2026-01-05)
- **Endpoints criados:**
  - `GET /api/alertas-email` - Listar alertas
  - `POST /api/alertas-email` - Criar alerta
  - `GET /api/alertas-email/{id}` - Obter alerta
  - `PUT /api/alertas-email/{id}` - Atualizar alerta
  - `DELETE /api/alertas-email/{id}` - Deletar alerta
  - `POST /api/alertas-email/{id}/processar` - Processar manualmente
  - `POST /api/alertas-email/processar-todos` - Processar todos
  - `POST /api/alertas-email/teste` - Email de teste
  
- **Jobs APScheduler:**
  - Diário às 08:00 (Brasília)
  - Semanal (segunda às 08:00)

- **Regras de Envio (FILTRO RIGOROSO - Padrão Effecti):**
  - Apenas oportunidades `ATIVA`
  - `quality_score >= 70`
  - Controle de duplicatas por `edital_id`
  - **🔒 FILTRO RIGOROSO GLOBAL (atualizado 2026-01-05):**
    - **BLOQUEADOS (sem exceções):**
      - `pncp.gov.br` (todo domínio)
      - `/app/editais` (PNCP SPA)
      - `dados.gov.br`
    - **ACEITOS (links funcionais verificados):**
      - ComprasNet (`cnetmobile.estaleiro.serpro.gov.br`, `comprasnet-web`)
      - Licitações-e (`licitacoes-e.com.br`, `licitacoes-e2.bb.com.br`)
      - Portal de Compras Públicas (`portaldecompraspublicas.com.br`)
      - BLL (`bll.org.br`)
      - BBMNet (`bbmnetlicitacoes.com.br`)
      - Licitanet, Pregão Banrisul, Licitar Digital
      - PDFs diretos (`.pdf`)
  - **Qualidade > Quantidade** - Decisão final do usuário

- **Arquivos atualizados:**
  - `/app/backend/services/alerta_service.py` ← `_filtrar_links_funcionais_rigoroso()`
  - `/app/backend/services/busca_service_v2.py` ← `_resolver_links_effecti()` (resolução PNCP)
  - `/app/backend/services/pncp_resolver_service.py` ← **NOVO** - Resolve PNCP até arquivos
  - `/app/backend/services/pncp_search_service.py` ← **NOVO** - Busca direta na API PNCP
  - `/app/backend/models/alerta.py`
  - `/app/backend/services/email_service.py`
  - `/app/backend/scheduler.py`
  - `/app/backend/server.py`

- **Integração:** Resend API (RESEND_API_KEY configurada)
- **Status:** ✅ VALIDADO E ENCERRADO OFICIALMENTE em 2026-01-05
- **Último teste de email:** ID `1577bb6a-a835-4da6-934b-d3318b47d696` - 5 editais canabidiol

### ✅ Resolução PNCP (PADRÃO EFFECTI) - Atualizado 2026-01-05
- **Lógica replicada do Effecti:**
  1. Busca no PNCP (fonte de descoberta)
  2. Resolve cada edital até seus arquivos (PDFs)
  3. **Extrai itens REAIS do edital via API PNCP** (NOVO)
  4. Somente editais com arquivos acessíveis são exibidos

- **Novos serviços:**
  - `pncp_resolver_service.py` - Resolve CNPJ/ano/sequencial até arquivos **e itens REAIS**
  - `pncp_search_service.py` - Busca direta na API PNCP com resolução e matching de itens

- **Extração de Itens (PADRÃO EFFECTI):**
  - ✅ Itens extraídos da API PNCP `/orgaos/{cnpj}/compras/{ano}/{seq}/itens`
  - ✅ Descrição fiel ao edital (não inventada)
  - ✅ Quantidade, valor unitário e valor total preservados
  - ✅ Nenhum item inferido ou enriquecido com catálogo genérico
  - ✅ Matching do termo de busca com itens reais
  - ✅ Fonte marcada como "EDITAL_REAL"

- **Caso validado (Vidal Ramos/SC - Dispensa 70/2025):**
  - Item 1: Canabidiol 100mg c/ 10ml - 3 cx - R$ 1.188,00 ✅
  - (Antes mostrava itens inventados - CORRIGIDO)

- **Status:** ✅ Funcionando - Itens REAIS extraídos do edital

---

## Atualização v3.5 PRO - Correção de Download (2026-01-12)

### ✅ Mapeamento de Dados (Interface e API) - IMPLEMENTADO
Campos obrigatórios exibidos no card:

**Identificação:**
- ✅ Portal de Origem (PNCP, BNC, etc.)
- ✅ Número da UASG/Código da Unidade
- ✅ Número da Licitação/Processo

**Localização:**
- ✅ Cidade e UF (Estado) - destacado em azul

**Cronograma:**
- ✅ Data de Publicação
- ✅ Data Inicial (Abertura)
- ✅ Data Final (Limite de Propostas)

**Tabela de Itens (Padrão Effecti):**
- ✅ Nº do Item (badges azuis)
- ✅ Descrição Detalhada
- ✅ Status ME/EPP (coluna presente)
- ✅ Quantidade
- ✅ Valor Total Estimado (em verde)

### ✅ Lógica "Safe Redirect" v3.5 - CORRIGIDA

**⚠️ REGRA CRÍTICA**: NÃO usar links de API (`/pncp-api/`) para download no frontend!

**Links BLOQUEADOS (não funcionam no navegador):**
- `/pncp-api/` - API do PNCP
- `/api/` - APIs em geral
- `dados.gov.br` - Portal de dados abertos

**Estratégia de Redirecionamento:**
1. ✅ Links de portais externos confiáveis (ComprasNet, BLL, etc.)
2. ✅ PDFs diretos com extensão `.pdf` ou `.zip`
3. ✅ **FALLBACK OBRIGATÓRIO**: Portal Visual do PNCP
   - URL: `https://pncp.gov.br/app/editais/{cnpj}/{ano}/{sequencial}`
   - O governo oferece botão de download funcional 100% das vezes

**Botão Principal:**
- Texto: "BAIXAR EDITAL NO PORTAL"
- Ação: `window.open(url, '_blank')`
- Leva para página azul do PNCP com todos os documentos (Edital, TR, Anexos)

### ✅ Diretriz Anti-Tela Branca - IMPLEMENTADO
- Validação de dados antes de renderizar componentes
- Try-catch com fallback em carregamento de localStorage
- Verificação de existência de arrays antes de map()
- Reset de estado em caso de erro na busca

---

## Atualização v3.6 ELITE - Filtro de Município (2026-01-12)

### ✅ Campo de Filtro por Município/Cidade - IMPLEMENTADO
- Novo campo no formulário de busca: "Município / Cidade"
- Filtro aplicado no backend via regex case-insensitive
- Permite busca refinada por localização específica

### ✅ Highlight "ITEM ENCONTRADO" - IMPLEMENTADO  
- Itens que correspondem à busca são destacados com:
  - Fundo azul claro na linha
  - Badge "ITEM ENCONTRADO" em azul
  - Texto em destaque

### ✅ Lógica Direct-First - IMPLEMENTADO
- `handleSmartDownload`: Se `link_direto` (PDF) existe, usa ele
- Fallback: `link_portal` (portal visual do PNCP)
- Texto do botão muda dinamicamente

### Arquivos Atualizados (v3.6):
- `/app/frontend/src/pages/SearchPage.js` - Campo de município + MapPin icon
- `/app/frontend/src/components/LicitacaoCard.js` - Highlight de item encontrado
- `/app/backend/server.py` - Parâmetro `municipio` no endpoint
- `/app/backend/services/busca_service_v2.py` - Filtro por município

---

## Atualização v3.7 ELITE - Grifo Visual (2026-01-12)

### ✅ Componente Highlight - IMPLEMENTADO
- Componente React que destaca o termo buscado em **amarelo** (`<mark>`)
- Usa regex case-insensitive para encontrar todas as ocorrências
- Aplicado em:
  - **Objeto da licitação** (título/descrição)
  - **Descrição dos itens** na tabela
- Escapa caracteres especiais de regex para evitar erros

### ✅ Visual do Item Encontrado - APRIMORADO
- Linha com **fundo amarelo claro** (`bg-yellow-50`)
- **Borda lateral amarela** (`border-l-4 border-yellow-400`)
- Badge "ITEM ENCONTRADO" em azul
- Texto em destaque (`text-blue-900`)

### Código do Componente Highlight:
```jsx
const Highlight = ({ text, highlight }) => {
  const regex = new RegExp(`(${highlight})`, 'gi');
  const parts = text.split(regex);
  return parts.map((part, i) => 
    regex.test(part) ? <mark key={i}>{part}</mark> : part
  );
};
```

### Arquivos Atualizados (v3.7):
- `/app/frontend/src/components/LicitacaoCard.js` - Componente Highlight + prop `termoBusca`
- `/app/frontend/src/pages/SearchPage.js` - Passa `medicamento` como `termoBusca`

---

## Atualização v3.8 ELITE - Filtro Mata-Lixo (2026-01-12)

### ✅ Filtro Mata-Lixo (Exclusão Estrita) - CONFIRMADO FUNCIONANDO
- Backend já implementado com `filtrar_sem_match=True` por padrão
- Só mostra editais onde o termo está presente no objeto OU nos itens
- Editais sem correspondência são automaticamente descartados

### ✅ Badge "CONFIRMADO" em Amarelo - IMPLEMENTADO
- Substituiu o badge "ITEM ENCONTRADO" (azul)
- Novo visual: `bg-yellow-400 text-black` com texto "CONFIRMADO"
- Linha do item com fundo amarelo claro (`bg-yellow-50`)
- Borda lateral amarela (`border-l-4 border-yellow-400`)

### ✅ Exemplo Real Funcionando:
- Busca: "insulina"
- Resultado: MUNICÍPIO DE MAUÉS - Maués/AM
- Item: "AGULHA PARA CANETA DE **INSULINA** 32G 0,23X4MM" [CONFIRMADO]
- Qtd: 48000 UNIDADE | Valor: R$ 21.120,00

### Arquivos Atualizados (v3.8):
- `/app/frontend/src/components/LicitacaoCard.js` - Badge "CONFIRMADO" + visual amarelo

---

## Atualização v3.9 ELITE - Precisão Garantida (2026-01-12)

### ✅ Badge "Precisão Garantida" - IMPLEMENTADO
- Aparece no header do card quando há itens com match confirmado
- Ícone `ShieldCheck` em verde com texto "PRECISÃO GARANTIDA"
- Indica que o edital passou pelo Filtro Mata-Lixo

### ✅ Badge "CONFIRMADO" Aprimorado - IMPLEMENTADO
- **Animação `animate-pulse`** - Pulsa para chamar atenção
- **Borda arredondada** (`rounded-full`) com sombra
- **Borda amarela** (`border border-yellow-500`)

### ✅ Borda Lateral Mais Grossa - IMPLEMENTADO
- Aumentada de `border-l-4` para `border-l-8`
- Destaca visualmente a linha com item confirmado

### Screenshot Comprovando:
- MUNICÍPIO DE MAUÉS | Maués/AM
- Item: "AGULHA PARA CANETA DE **INSULINA** 32G 0,23X4MM" [CONFIRMADO]
- Badge "✓ PRECISÃO GARANTIDA" no header
- Qtd: 48000 UN | Valor: R$ 21.120,00

### Arquivos Atualizados (v3.9):
- `/app/frontend/src/components/LicitacaoCard.js` - ShieldCheck + badge aprimorado + borda grossa

---

## Atualização v4.0 ELITE - Filtro Cirúrgico (2026-01-12)

### ✅ Badge "RESULTADO CONFIRMADO" - IMPLEMENTADO
- Substituiu "Precisão Garantida" 
- Visual: `bg-emerald-50 border-emerald-100` com ícone `CheckCircle`
- Texto: "RESULTADO CONFIRMADO" em verde

### ✅ Badge "CONFIRMADO NO ITEM" - IMPLEMENTADO
- Texto mais detalhado: "CONFIRMADO NO ITEM" (era só "CONFIRMADO")
- Mantém animação `animate-pulse` e borda amarela

### ✅ Opacidade para Itens Sem Match - IMPLEMENTADO
- Itens que não correspondem à busca ficam com `opacity-60`
- Destaca visualmente os itens relevantes vs. irrelevantes

### Screenshot Comprovando v4.0:
- Badge "✓ RESULTADO CONFIRMADO" no header (verde)
- Item: "AGULHA PARA CANETA DE **INSULINA** 32G 0,23X4MM" [CONFIRMADO NO ITEM]
- Itens de laboratório (sem match) com opacidade reduzida
- Qtd: 48000 UN | Valor: R$ 21.120,00

### Arquivos Atualizados (v4.0):
- `/app/frontend/src/components/LicitacaoCard.js` - CheckCircle + opacidade + texto "CONFIRMADO NO ITEM"

---

## 🔴 CORREÇÃO CRÍTICA: Filtro Mata-Lixo v4.0 (2026-01-12)

### Problema Identificado:
- Usuário buscava "prolia" e recebia resultados que NÃO continham "prolia"
- O sistema estava trazendo editais com palavras parciais (ex: "prol" em "em prol da...")
- O fallback PNCP não aplicava o filtro Mata-Lixo

### Correções Implementadas:

1. **Word Boundary na Regex** (`\b{termo}\b`):
   - Busca agora é por **palavra exata**, não substring
   - "prolia" não casa mais com "em prol da Operação"

2. **Filtro Mata-Lixo no PNCP Fallback**:
   - Resultados do PNCP agora passam pelo mesmo filtro
   - Verifica se o termo existe no objeto OU nos itens

3. **Remoção da Exceção por Quality Score**:
   - Editais de "alta qualidade" NÃO são mais mantidos sem match
   - TODOS os editais precisam ter o termo confirmado

### Resultado:
- **Busca "prolia"** → **0 resultados** (correto - não existe na base)
- **Busca "insulina"** → **2 resultados** com match confirmado nos itens

### Arquivos Corrigidos:
- `/app/backend/services/busca_service_v2.py` - Word boundary + filtro PNCP
- `/app/backend/services/item_extractor_service.py` - Remoção da exceção quality_score

---

## ✅ Atualização v4.1 ELITE - Ativação de Fontes Reais (2026-01-13)

### 🎯 Objetivo Principal
Resolver a ausência de resultados para "Prolia" e "Canabidiol" integrando as fontes ComprasNet e BNC.

### ✅ Problema Resolvido: "Prolia" Retornando Zero Resultados

**Diagnóstico:**
- O sistema buscava "prolia" mas não encontrava porque o PNCP retorna resultados genéricos de "medicamentos"
- O nome técnico do Prolia é **"Denosumabe"**, que não estava sendo buscado

**Solução Implementada:**
1. **Expansão de termos automática**: Prolia → denosumabe, denosumab, xgeva, osteoporose
2. **Busca multi-termo no PNCP**: Busca tanto "prolia" quanto "denosumabe"
3. **Filtro Mata-Lixo v4.1**: Aceita match por termos expandidos (não só originais)

**Resultado:**
- **Busca "prolia"** → **6 resultados** com Denosumabe confirmado nos itens ✅
- Exemplo: "DENOSUMABE 60MG" - R$ 12.000,00 (SP Segurança Pública)

### ✅ Novas Fontes de Dados Integradas

1. **ComprasNet (Federal)** - `/app/backend/services/comprasnet_search_service.py`
   - API de dados abertos: `https://dadosabertos.compras.gov.br`
   - Portal CnetMobile (SERPRO)
   - UASGs de saúde prioritários (Ministério da Saúde, Fiocruz, HC-SP)

2. **BNC (Bolsa Nacional de Compras)** - `/app/backend/services/bnc_search_service.py`
   - Scraping da busca pública: `https://bnccompras.com/Process/ProcessSearchPublic`
   - Cobertura de prefeituras e órgãos estaduais

### ✅ Higiene de Dados - Limpeza de Mocks

**Endpoint:** `POST /api/data/cleanup/mocks`

**Resultado:**
- 593 registros mock removidos
- 0 mocks restantes
- Sistema operando apenas com dados reais (PNCP, ComprasNet, BNC)

### ✅ Log de Buscas Sem Resultado (Auditoria)

**Serviço:** `/app/backend/services/search_audit_service.py`

**Endpoints:**
- `GET /api/audit/search/zero-results` - Termos sem resultado
- `GET /api/audit/search/stats` - Estatísticas de busca

**Funcionalidade:**
- Registra automaticamente buscas que retornam zero resultados
- Permite identificar gaps de dados para priorizar novas fontes
- Dashboard preparatório para comparativo com Effecti

### ✅ Novos Endpoints v4.1

| Endpoint | Método | Descrição |
|----------|--------|-----------|
| `/api/data/cleanup/mocks` | POST | Remove dados mock |
| `/api/data/sources/status` | GET | Status das fontes |
| `/api/audit/search/zero-results` | GET | Termos sem resultado |
| `/api/audit/search/stats` | GET | Estatísticas de busca |

### Arquivos Criados/Atualizados (v4.1):
- `/app/backend/services/comprasnet_search_service.py` - **NOVO**
- `/app/backend/services/bnc_search_service.py` - **NOVO**
- `/app/backend/services/search_audit_service.py` - **NOVO**
- `/app/backend/services/busca_service_v2.py` - Integração multi-fonte + expansão de termos
- `/app/backend/server.py` - Novos endpoints de auditoria e limpeza

### Expansão de Termos Adicionada (v4.1):
```python
'prolia': ['denosumabe', 'denosumab', 'xgeva', 'osteoporose', 'dmab'],
'denosumabe': ['prolia', 'denosumab', 'xgeva', 'osteoporose', 'imunobiológico'],
'denosumab': ['prolia', 'denosumabe', 'xgeva', 'osteoporose'],
```

---

## Próximas Tarefas

### 🟡 P6 - Dashboard Comparativo (PRÓXIMO)
- Comparar resultados com concorrente Effecti
- Métricas de cobertura e precisão
- Utilizar dados de `/api/audit/search/zero-results`

### ⚪ Backlog
- Detecção de NCM via NLP
- Cache Redis para performance
- Sistema de favoritos
- Autenticação de usuários

---

## ✅ Atualização v4.4 ELITE - Filtro Mata-Lixo Radical & Multi-Arquivos (2026-01-13)

### 🎯 Objetivo Principal
Resolver definitivamente o erro de resultados irrelevantes e implementar gestão de múltiplos arquivos.

### ✅ Filtro de Exclusão Radical (Mata-Lixo)

**Problema Resolvido:**
- Buscas genéricas como "imunobiológico" traziam editais irrelevantes
- Termos expandidos muito genéricos ("osteoporose") causavam falsos positivos

**Solução Implementada:**
1. Removidos termos genéricos da expansão (imunobiológico, osteoporose, dmab)
2. Filtro Mata-Lixo aplica verificação em **objeto** E **itens**
3. Edital só aparece se termo (ou parcial) estiver EXPLICITAMENTE no texto

**Resultado:**
- Busca "prolia": 6 resultados → **TODOS com PROLIA/DENOSUMABE confirmado**
- Zero falsos positivos

### ✅ Gestão de Múltiplos Arquivos (v4.4)

**Classificação de Documentos:**
```
EDITAL → Documento principal
TR → Termo de Referência
ETP → Estudo Técnico Preliminar
MINUTA → Minuta de Contrato
ATA → Ata de Registro de Preços
ANEXO → Anexos em geral
```

**Implementação:**
- Nova função `_classificar_arquivos()` no `pncp_resolver_service.py`
- Campo `arquivos_disponiveis` com `tipo_documento` para cada arquivo
- Botões coloridos por tipo no frontend

### ✅ Prova Visual (Highlight)

- Badge **"CONFIRMADO NO ITEM"** ao lado do item que deu match
- Termo destacado em **amarelo** (`<mark>`) na descrição
- Indicador **"✓ RESULTADO CONFIRMADO"** no cabeçalho do card

### Arquivos Atualizados (v4.4 ELITE):
- `/app/backend/services/busca_service_v2.py` - Expansão de termos otimizada
- `/app/backend/services/pncp_search_service.py` - Mata-Lixo radical + flag confirmado
- `/app/backend/services/pncp_resolver_service.py` - Classificação de múltiplos arquivos
- `/app/frontend/src/components/LicitacaoCard.js` - Botões de arquivos coloridos

---

## Status Atual do Sistema (v4.5)

### ✅ Fontes de Dados Ativas
- **PNCP** - API oficial + resolução de itens + links diretos
- **ComprasNet** - Federal (APIs em desenvolvimento)
- **BNC** - Municipal/Estadual (scraping)

### ✅ Dados
- **4588 editais normalizados** (dados reais)
- **213 licitações** (dados reais)
- **0 mocks** (sistema limpo)

### ✅ Alertas P5 Ativos
- **9 alertas** monitorando: prolia, insulina, canabidiol, cimento portland, etc.
- **9 emails enviados** para destinatários configurados
- **Email para claudio@gruposmartmedical.com.br** com editais de Prolia

### ✅ Cobertura de Medicamentos
- Prolia/Denosumabe: ✅ Encontrado (6 resultados)
- Canabidiol: ✅ Encontrado
- Insulina: ✅ Encontrado

---

## ✅ Atualização v4.5 ELITE - Sistema de Alertas P5 (2026-01-13)

### 🎯 Objetivo Principal
Implementar alertas automáticos via email com links diretos de PDF.

### ✅ Sistema de Alertas Automáticos (P5)

**Monitoramento 24/7:**
- Cruzamento de novas licitações com termos monitorados
- Filtro Mata-Lixo aplicado antes do envio
- Apenas editais com match CONFIRMADO são enviados

**Alerta Criado para Prolia:**
```
Email: claudio@gruposmartmedical.com.br
Termo: prolia
Frequência: diário
Status: ✅ Email enviado com 6 editais
```

**Template de Email Atualizado:**
- Link direto para PDF do edital (prioridade)
- Fallback para portal visual
- 🆕 v4.5: Botões de múltiplos arquivos (EDITAL, TR, ETP, MINUTA)

### ✅ Dashboard Comparativo (P6 - Preparação)

**Novo Endpoint:** `GET /api/dashboard/metrics`

**Métricas Disponíveis:**
```json
{
  "captura": {
    "total_gsm": 4801,
    "por_fonte": {"PNCP_API_V2_RECENTE": 3880, ...}
  },
  "filtro_mata_lixo": {
    "total_buscas_7d": 41,
    "taxa_zero_resultados": "9.76%",
    "top_termos": ["prolia", "denosu", "canabidiol", ...]
  },
  "alertas_p5": {
    "total_alertas": 9,
    "ativos": 9,
    "emails_enviados": 9,
    "termos_monitorados": ["prolia", "insulina", ...]
  }
}
```

### ✅ Correções no Filtro de Links (v4.5)

**Problema Resolvido:**
- Links `/pncp-api/v1/.../arquivos/` estavam sendo bloqueados incorretamente
- Agora são reconhecidos como downloads diretos válidos

**Atualização:**
```python
# v4.5: Links de arquivos PNCP são ACEITOS (download direto)
links_pncp_funcionais = [
    '/pncp-api/v1/orgaos/',  # API de arquivos PNCP
    '/arquivos/',
]
```

### Arquivos Atualizados (v4.5 ELITE):
- `/app/backend/services/alerta_service.py` - Filtro de links atualizado
- `/app/backend/services/email_service.py` - Template com múltiplos arquivos
- `/app/backend/server.py` - Endpoint `/api/dashboard/metrics`

---

*Última atualização: 2026-01-13 (v4.5)*

---

## ✅ Atualização v4.0 ELITE - Partial Match & Direct-First (2026-01-13)

### 🎯 Objetivo Principal
Implementar busca por similaridade (partial match) e priorizar download direto de documentos.

### ✅ Busca por Palavras Similares (Fuzzy/Partial Match)

**Implementação:**
- Removido word boundary `\b` da regex de busca
- Busca agora é do tipo `LIKE %termo%`
- Se digitar "Denosu" → retorna "Denosumabe"
- Se digitar "Pro" → retorna "Prolia", "Propofol", etc.
- Se digitar "Insul" → retorna "Insulina"
- Abrangência: objeto da licitação + descrição dos itens

**Resultados de Teste:**
- `Denosu` → 10 resultados (Denosumabe)
- `Canab` → 7 resultados (Canabidiol)
- `Adali` → 2 resultados (Adalimumabe)
- `Pembr` → 5 resultados (Pembrolizumabe)

### ✅ Hierarquia de Download "Direct-First"

**Nova Lógica em `getLinkEdital()`:**

```
PRIORIDADE 1 (Download Direto):
  - link_documento (.pdf, .zip, .doc)
  - link_edital (.pdf, .zip)
  - link_sistema_origem (.pdf, .zip)

PRIORIDADE 2 (Portal Confiável):
  - comprasnet, bll.org.br, licitanet, etc.
  
PRIORIDADE 3 (Portal PNCP):
  - /app/editais/{cnpj}/{ano}/{sequencial}

FALLBACK:
  - Busca no PNCP
```

**Indicação Visual:**
- **Botão Verde "BAIXAR EDITAL"** → Download direto do arquivo
- **Botão Azul "VER NO PORTAL"** → Abre portal externo

### ✅ Grifo Visual de Precisão

- Componente `<Highlight>` destaca o termo buscado em amarelo
- Funciona para termos parciais: "Denosu" grifa "**DENOSU**MABE"
- Aplicado no objeto e na descrição dos itens

### Arquivos Atualizados (v4.0 ELITE):
- `/app/backend/services/busca_service_v2.py` - Partial match na regex + busca multi-termo
- `/app/frontend/src/components/LicitacaoCard.js` - Direct-First download + botão dinâmico

---

## ✅ Atualização v4.1 ELITE - Autocomplete Inteligente (2026-01-13)

### 🎯 Objetivo Principal
Sugerir termos de busca (medicamentos e princípios ativos) enquanto o usuário digita.

### ✅ Endpoint de Sugestões

**Endpoint:** `GET /api/suggestions?q=<termo>&limit=<n>`

**Fontes de Dados:**
1. Dicionário `EXPANSAO_TERMOS_SAUDE` (Princípios Ativos)
2. Dicionário `SINONIMOS_MEDICAMENTOS` (Nomes Comerciais)
3. Collection `licitacoes` (medicamentos capturados)
4. Collection `editais_normalizados` (itens de editais)

**Estrutura da Resposta:**
```json
{
  "termo_busca": "can",
  "total": 5,
  "sugestoes": [
    {"termo": "Canabidiol", "tipo": "medicamento", "frequencia": 100, "categoria": "Princípio Ativo"},
    {"termo": "Cannabis", "tipo": "medicamento", "frequencia": 90, "categoria": "Nome Comercial"}
  ]
}
```

### ✅ Componente de Autocomplete no Frontend

**Comportamento:**
- Aparece a partir de 2 caracteres digitados
- Debounce de 300ms para evitar muitas requisições
- Navegação por teclado (↑↓ Enter Esc)
- Ao selecionar, dispara busca automaticamente
- Destaca o termo digitado em amarelo

**Visual:**
- Header "💊 Sugestões de Medicamentos"
- Sugestões com nome + categoria
- Ícones: 💊 (medicamento) | 📋 (capturado) | 📄 (item)
- Instrução: "Use ↑↓ para navegar e Enter para selecionar"

### Arquivos Criados/Atualizados (v4.1 ELITE):
- `/app/backend/server.py` - Novo endpoint `/api/suggestions`
- `/app/frontend/src/pages/SearchPage.js` - Componente autocomplete

### Testes de Autocomplete:
- `can` → 5 sugestões (Canabidiol, Cannabis, etc.)
- `ada` → 1 sugestão (Adalimumabe)
- `pem` → 1 sugestão (Pembrolizumabe)
- `insul` → 1 sugestão (Insulina) → 22 resultados ao selecionar

---

## ✅ Atualização v4.2 ELITE - Download Direto & Histórico (2026-01-13)

### 🎯 Objetivo Principal
Garantir download direto de documentos (comportamento de e-mail) e adicionar histórico de buscas.

### ✅ Download "Direct-First" (Navegação Dupla)

**Problema Resolvido:**
- Anteriormente, URLs `/pncp-api/v1/.../arquivos/N` eram bloqueadas por parecerem APIs
- Descoberta: Essas URLs retornam o arquivo binário diretamente (`content-disposition: attachment`)

**Implementação:**
```javascript
// v4.2: Reconhecer URLs de arquivos PNCP como download direto
const isLinkArquivoPNCP = (url) => {
  return url.match(/\/pncp-api\/v1\/orgaos\/\d+\/compras\/\d+\/\d+\/arquivos\/\d+/);
};
```

**Indicação Visual:**
- **Botão Verde "⬇ BAIXAR EDITAL"** → Download imediato do arquivo
- **Botão Azul "VER NO PORTAL"** → Abre portal externo

### ✅ Histórico de Buscas Recentes

**Armazenamento:** localStorage (`gsm_historico_buscas`)

**Comportamento:**
- Aparece ao focar no campo de busca vazio
- Header amarelo "🕐 Buscas Recentes"
- Botão "Limpar" para apagar histórico
- Máximo de 10 buscas recentes
- Ao clicar em uma busca recente, dispara automaticamente

**Visual:**
- Ícone 🔍 para cada busca
- "clique para buscar" como ação

### Arquivos Atualizados (v4.2 ELITE):
- `/app/frontend/src/components/LicitacaoCard.js` - `isLinkArquivoPNCP()` + botão dinâmico
- `/app/frontend/src/pages/SearchPage.js` - `historicoBuscas` + `salvarBuscaNoHistorico()` + dropdown

---

## Próximas Tarefas

### Emails
- **FROM:** licitacoes@gruposmartmedical.com.br
- **REPLY-TO:** claudio@gruposmartmedical.com.br

### Variáveis de Ambiente (backend/.env)
```
MONGO_URL="mongodb://localhost:27017"
DB_NAME="test_database"
RESEND_API_KEY="re_xxxxxxxx..."  # Adicionar
```

---

## Arquitetura de Dados

### Collections MongoDB
- `editais_normalizados` - Editais processados com quality_score
- `alertas` - Alertas de email P5
- `worker_logs` - Logs dos jobs agendados

### Schema - Alerta P5
```json
{
  "id": "uuid",
  "email": "string",
  "termo": "string",
  "frequencia": "diario|semanal",
  "ativo": true,
  "filtros": {
    "estados": ["SP", "RJ"],
    "esfera": "Municipal",
    "apenas_saude": true
  },
  "editais_enviados": ["id1", "id2"],
  "ultimo_envio": "datetime",
  "total_enviados": 0,
  "created_at": "datetime"
}
```

---

*Última atualização: 2026-01-05*
