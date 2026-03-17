# GSM - Buscador de Editais (PRD)

## Problema Original
Sistema de busca de editais de licitação 100% independente de dados de terceiros. O módulo principal é a "Janela ANVISA" que monitora fontes oficiais brasileiras (ANVISA, DOU) para detectar quando a ANVISA autoriza importação de medicamentos por desabastecimento, e imediatamente buscar todos os pregões para aquele medicamento.

## Fluxo Principal do Usuário
1. ANVISA autoriza importação do medicamento X (via Resolução-RE, decisão judicial, etc.)
2. O sistema detecta e mostra o nome do medicamento em destaque
3. Usuário clica "Buscar Licitações" → busca automática por pregões do medicamento X

## Arquitetura
- Frontend: React (App.jsx monolítico ~2900 linhas)
- Backend: FastAPI + MongoDB
- Scraper v5: ANVISA news + DOU Seção 1 (Resolução-RE, decisão judicial, autorização excepcional)
- IA: Gemini 2.5 Flash (Emergent LLM Key) para análise e extração de dados
- Busca: PNCP + Compras.gov.br (motor independente)

## O que foi implementado
- [x] Motor de busca independente (PNCP + ComprasNet)
- [x] Scraper ANVISA v5 (notícias + DOU Seção 1 com queries específicas)
- [x] Análise Gemini para extração de medicamentos (11 campos estruturados)
- [x] Aba "Janela ANVISA" com cards simplificados (v4/v5)
- [x] Nome do medicamento em DESTAQUE (grande, bold, uppercase)
- [x] Botão "Buscar Licitações" em cada card → abre pesquisa automática
- [x] Dados estruturados DOU: Resolução-RE, processo judicial, órgão, quantidade
- [x] Índice de Oportunidade com boosts (janela +20, judicial +15, RE +15)
- [x] Extração de nomes limpos (TIRZEPATIDA, CANABIDIOL, KEFADIM)
- [x] Tags de tipo, risco, fonte e índice em cada card
- [x] APScheduler para coleta automática
- [x] DAMA IA (geração de propostas)
- [x] Central de Preços
- [x] Gestão de empresas e timbrados

## Campos Estruturados (MongoDB: anvisa_alertas)
- medicamento_detectado, principio_ativo
- tipo_alerta: importação excepcional | decisão judicial | desabastecimento | descontinuação | etc.
- situacao, risco, oportunidade
- janela_importacao (boolean), motivo_janela
- numero_re, orgao_destinatario, quantidade_autorizada
- numero_processo_judicial, decisao_judicial (boolean)
- tipo_documento, empresa_importadora
- indice_oportunidade, gatilhos

## Fontes de Dados
1. ANVISA Notícias (gov.br/anvisa/noticias)
2. DOU Seção 1 - Resolução-RE, importação excepcional, decisão judicial
3. PNCP API - licitações públicas
4. Compras.gov.br - pregões eletrônicos

## Backlog (P0/P1/P2)
### P0
- [ ] Refatorar App.jsx em componentes menores

### P1
- [ ] Novas fontes: Painel de Desabastecimento ANVISA (PowerBI), CMED
- [ ] Monitorar processos SEI para status de importação
- [ ] Radar de Importação dedicado (dashboard só com janelas abertas)

### P2
- [ ] Detecção de medicamentos com baixa concorrência (poucos fabricantes)
- [ ] Integrar decisões judiciais de forma mais profunda
- [ ] Radar Farmacêutico unificado (ANVISA + Editais + Judicial)
- [ ] Remover comprasnet_client.py (redundante)
