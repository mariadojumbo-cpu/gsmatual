"""
Importador de Licitações de São Paulo via CSV do Portal TCE-SP

FONTE: https://www.transparencia.tce.sp.gov.br/conjunto-de-dados
MÉTODO: Download de CSV mensal (arquivos ZIP por mês desde 2018)

Vantagens:
- Sem CAPTCHA ou autenticação (alternativa ao BEC/SP bloqueado)
- Dados de TODOS os municípios paulistas (~645 municípios)
- Histórico desde Janeiro/2018 (7 anos!)
- Atualização esporádica pelo TCE-SP
- Dados granulares por item licitado

Campos do CSV:
- Município: Nome do município
- Entidade: Órgão/entidade licitante
- Código da Licitação: ID único
- Modalidade de licitação: Tipo de licitação
- Objeto: Categoria geral
- Descrição do objeto contratado: Descrição detalhada
- Produto (item): Nome do produto/serviço
- Número do edital: Número do edital
- Data do edital: Data de publicação
- CNPJ do participante candidato: CNPJ do fornecedor
- Nome do participante candidato: Nome do fornecedor
- Resultado da Habilitação: Status da habilitação
- Valor da Proposta: Valor proposto

Criado: Dezembro 2025
"""

from typing import List, Dict, Optional
from datetime import datetime
from io import StringIO, BytesIO
import logging
import zipfile
import requests
import uuid
import csv
import re

logger = logging.getLogger(__name__)


class SaoPauloTceCsvImporter:
    """
    Importador de licitações de São Paulo via CSV do Portal TCE-SP
    
    Portal: https://www.transparencia.tce.sp.gov.br/conjunto-de-dados
    Método: Download CSV mensal (ZIP)
    Atualização: Esporádica (última: Jul/2025)
    Cobertura: Todos os municípios do Estado de SP
    """
    
    def __init__(self):
        self.base_url = 'https://www.transparencia.tce.sp.gov.br'
        self.dataset_url = f'{self.base_url}/conjunto-de-dados'
        
        # URLs de download por mês (atualizadas conforme portal)
        # Formato: licitacao-{ano}-{mes}_0.zip
        self.download_base = f'{self.base_url}/sites/default/files/conjunto-dados/licitacoes-contratos'
        
        self.estado = 'SP'
        self.fonte = 'Portal TCE-SP (Transparência Municipal)'
        
        # Headers para requisição
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        # Mapeamento de modalidades
        self.modalidade_map = {
            'pregao eletronico': 'Pregão Eletrônico',
            'pregao presencial': 'Pregão Presencial',
            'concorrencia': 'Concorrência',
            'concorrencia eletronica': 'Concorrência Eletrônica',
            'tomada de precos': 'Tomada de Preços',
            'convite': 'Convite',
            'leilao': 'Leilão',
            'dispensa': 'Dispensa de Licitação',
            'contratacao direta': 'Contratação Direta',
            'inexigibilidade': 'Inexigibilidade',
            'credenciamento': 'Credenciamento',
            'chamamento publico': 'Chamamento Público',
            'rdc': 'RDC',
            'dialogo competitivo': 'Diálogo Competitivo'
        }
        
        # Órgãos de saúde prioritários
        self.orgaos_saude = [
            'SAÚDE', 'SAUDE', 'HOSPITAL', 'UBS', 'UPA', 'SAMU',
            'FARMÁCIA', 'FARMACIA', 'MEDICAMENT', 'FUNDO MUNICIPAL DE SAÚDE',
            'VIGILÂNCIA', 'VIGILANCIA', 'SANITÁRIA', 'SANITARIA',
            'PRONTO SOCORRO', 'PRONTO-SOCORRO', 'AMBULATÓRIO', 'AMBULATORIO',
            'SECRETARIA DE SAÚDE', 'SECRETARIA DE SAUDE', 'SMS'
        ]
        
        # Keywords de saúde para filtrar objetos
        self.keywords_saude = [
            'medicamento', 'fármaco', 'farmac', 'hospitalar', 'saúde', 'saude',
            'médico', 'medico', 'insumo', 'cirurg', 'laborat', 'diagnóstic',
            'vacina', 'seringa', 'agulha', 'luva', 'mascara', 'máscara',
            'material hospitalar', 'equipamento médico', 'ambulância', 'ambulancia'
        ]
    
    def _get_download_url(self, ano: int, mes: int) -> str:
        """Gera URL de download para ano/mês específico"""
        return f'{self.download_base}/licitacao-{ano}-{mes:02d}_0.zip'
    
    def _get_available_months(self, ano: int) -> List[int]:
        """Retorna meses disponíveis para o ano (baseado no que sabemos do portal)"""
        current_year = datetime.now().year
        current_month = datetime.now().month
        
        if ano < 2018:
            return []
        elif ano == 2024:
            # 2024 tem todos os meses disponíveis (atualizado em Jul/2025)
            return list(range(1, 13))
        elif ano == 2023:
            return list(range(1, 13))
        elif ano >= 2025:
            # 2025 ainda não tem dados no portal
            return []
        elif ano >= 2018:
            return list(range(1, 13))
        else:
            return []
    
    async def buscar_licitacoes(
        self,
        termo_busca: str = None,
        ano: int = None,
        mes: int = None,
        apenas_saude: bool = True,
        limit: int = 50
    ) -> List[Dict]:
        """
        Busca licitações de São Paulo via CSV do Portal TCE-SP
        
        Args:
            termo_busca: Termo para filtrar (ex: 'medicamento', 'insulina')
            ano: Ano específico (default: 2024 - último com dados completos)
            mes: Mês específico (default: mês mais recente disponível)
            apenas_saude: Se True, filtra apenas órgãos/objetos de saúde
            limit: Número máximo de resultados
            
        Returns:
            Lista de dicionários com dados das licitações
        """
        resultados = []
        
        # Usar 2024 como padrão (último ano com dados completos no portal)
        if ano is None:
            ano = 2024
        
        if mes is None:
            # Usar mês mais recente disponível
            meses_disponiveis = self._get_available_months(ano)
            if meses_disponiveis:
                mes = meses_disponiveis[-1]
            else:
                # Fallback para dezembro de 2024
                ano = 2024
                mes = 12
        
        try:
            logger.info(f"🔍 [SP-TCE] Iniciando importação CSV: '{termo_busca or 'geral'}' - {mes:02d}/{ano}")
            
            # ETAPA 1: Baixar o ZIP
            download_url = self._get_download_url(ano, mes)
            logger.info(f"  📥 Baixando ZIP de licitações SP ({mes:02d}/{ano})...")
            zip_content = await self._baixar_zip(download_url)
            
            if not zip_content:
                # Tentar mês anterior se falhar
                logger.warning(f"  ⚠️ Mês {mes:02d}/{ano} não disponível, tentando anterior...")
                if mes > 1:
                    mes -= 1
                else:
                    ano -= 1
                    mes = 12
                download_url = self._get_download_url(ano, mes)
                zip_content = await self._baixar_zip(download_url)
                
                if not zip_content:
                    logger.warning("  ⚠️ Falha no download do ZIP")
                    return []
            
            logger.info(f"  ✅ ZIP baixado com sucesso ({len(zip_content)/1024/1024:.1f} MB)")
            
            # ETAPA 2: Extrair CSV do ZIP
            logger.info(f"  📦 Extraindo CSV do ZIP...")
            csv_content = self._extrair_csv_do_zip(zip_content)
            
            if not csv_content:
                logger.warning("  ⚠️ CSV não encontrado no ZIP")
                return []
            
            logger.info(f"  ✅ CSV extraído ({len(csv_content)/1024/1024:.1f} MB)")
            
            # ETAPA 3: Processar CSV
            logger.info(f"  📊 Processando CSV...")
            licitacoes = self._processar_csv(
                csv_content,
                termo_busca=termo_busca,
                apenas_saude=apenas_saude,
                limit=limit
            )
            
            logger.info(f"  ✅ Processadas {len(licitacoes)} licitações")
            
            # ETAPA 4: Converter para formato padrão
            for lic in licitacoes:
                resultado = self._converter_para_formato_padrao(lic)
                if resultado:
                    resultados.append(resultado)
            
            logger.info(f"🎯 [SP-TCE] Total processado: {len(resultados)} licitações válidas")
            
            return resultados
            
        except Exception as e:
            logger.error(f"❌ [SP-TCE] Erro geral na importação: {str(e)}")
            import traceback
            logger.debug(traceback.format_exc())
            return []
    
    async def _baixar_zip(self, url: str) -> Optional[bytes]:
        """
        Baixa o ZIP de licitações do Portal TCE-SP
        
        Returns:
            Conteúdo do ZIP como bytes ou None
        """
        try:
            # Usar verify=False para contornar problema de SSL do portal
            response = requests.get(
                url,
                headers=self.headers,
                verify=False,
                timeout=180,  # 3 minutos para download
                stream=True
            )
            
            if response.status_code == 200:
                return response.content
            elif response.status_code == 404:
                logger.warning(f"  ⚠️ Arquivo não encontrado: {url}")
                return None
            else:
                logger.error(f"  ❌ HTTP {response.status_code} ao baixar ZIP")
                return None
                
        except requests.exceptions.Timeout:
            logger.error("  ❌ Timeout ao baixar ZIP (>3min)")
            return None
        except Exception as e:
            logger.error(f"  ❌ Erro ao baixar ZIP: {str(e)}")
            return None
    
    def _extrair_csv_do_zip(self, zip_content: bytes) -> Optional[str]:
        """
        Extrai o CSV do ZIP
        
        Args:
            zip_content: Conteúdo do ZIP como bytes
            
        Returns:
            Conteúdo do CSV como string ou None
        """
        try:
            with zipfile.ZipFile(BytesIO(zip_content), 'r') as zf:
                file_list = zf.namelist()
                logger.debug(f"    📋 Arquivos no ZIP: {file_list}")
                
                # Encontrar CSV
                csv_file = None
                for name in file_list:
                    if name.lower().endswith('.csv'):
                        csv_file = name
                        break
                
                if not csv_file:
                    logger.error("    ❌ Nenhum CSV encontrado no ZIP")
                    return None
                
                # Extrair e decodificar
                with zf.open(csv_file) as f:
                    content = f.read()
                    
                    # Tentar diferentes encodings
                    for encoding in ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252', 'iso-8859-1']:
                        try:
                            return content.decode(encoding)
                        except UnicodeDecodeError:
                            continue
                    
                    # Fallback
                    return content.decode('utf-8', errors='ignore')
                    
        except zipfile.BadZipFile:
            logger.error("    ❌ Arquivo ZIP corrompido")
            return None
        except Exception as e:
            logger.error(f"    ❌ Erro ao extrair CSV: {str(e)}")
            return None
    
    def _processar_csv(
        self,
        csv_content: str,
        termo_busca: str = None,
        apenas_saude: bool = True,
        limit: int = 50
    ) -> List[Dict]:
        """
        Processa o conteúdo CSV e retorna lista de licitações
        """
        licitacoes = []
        licitacoes_unicas = set()  # Para evitar duplicatas
        
        try:
            # Detectar delimitador
            first_line = csv_content.split('\n')[0]
            delimiter = ';' if first_line.count(';') > first_line.count(',') else ','
            
            # Parse CSV
            reader = csv.DictReader(StringIO(csv_content), delimiter=delimiter)
            
            # Contadores para log
            total_lidas = 0
            filtradas_saude = 0
            filtradas_termo = 0
            duplicadas = 0
            
            for row in reader:
                total_lidas += 1
                
                try:
                    # Limpar campos
                    row = {k.strip().strip('"'): v.strip().strip('"') if v else '' for k, v in row.items() if k}
                    
                    # Extrair campos principais
                    municipio = row.get('Município', row.get('Municipio', ''))
                    entidade = row.get('Entidade', '')
                    codigo_lic = row.get('Código da Licitação', row.get('Codigo da Licitacao', ''))
                    modalidade = row.get('Modalidade de licitação', row.get('Modalidade de licitacao', ''))
                    objeto = row.get('Objeto', '')
                    descricao = row.get('Descrição do objeto contratado', row.get('Descricao do objeto contratado', ''))
                    produto = row.get('Produto (item)', '')
                    numero_edital = row.get('Número do edital', row.get('Numero do edital', ''))
                    data_edital = row.get('Data do edital', '')
                    cnpj_fornecedor = row.get('CNPJ do participante candidato', '')
                    nome_fornecedor = row.get('Nome do participante candidato', '')
                    resultado_hab = row.get('Resultado da Habilitação', row.get('Resultado da Habilitacao', ''))
                    valor_proposta = row.get('Valor da Proposta', '')
                    
                    # Criar chave única para evitar duplicatas
                    chave_unica = f"{municipio}_{codigo_lic}_{numero_edital}"
                    if chave_unica in licitacoes_unicas:
                        duplicadas += 1
                        continue
                    
                    # Filtrar por órgãos/objetos de saúde
                    if apenas_saude:
                        texto_entidade = entidade.upper()
                        texto_objeto = f"{objeto} {descricao} {produto}".upper()
                        
                        is_saude_entidade = any(org in texto_entidade for org in self.orgaos_saude)
                        is_saude_objeto = any(kw.upper() in texto_objeto for kw in self.keywords_saude)
                        
                        if not (is_saude_entidade or is_saude_objeto):
                            filtradas_saude += 1
                            continue
                    
                    # Filtrar por termo de busca
                    if termo_busca:
                        termo_lower = termo_busca.lower()
                        texto_completo = f"{objeto} {descricao} {produto} {entidade}".lower()
                        if termo_lower not in texto_completo:
                            filtradas_termo += 1
                            continue
                    
                    # Adicionar à lista
                    licitacoes_unicas.add(chave_unica)
                    licitacoes.append({
                        'municipio': municipio,
                        'entidade': entidade,
                        'codigo_licitacao': codigo_lic,
                        'modalidade': modalidade,
                        'objeto': objeto,
                        'descricao': descricao[:500] if descricao else '',
                        'produto': produto,
                        'numero_edital': numero_edital,
                        'data_edital': data_edital,
                        'cnpj_fornecedor': cnpj_fornecedor,
                        'nome_fornecedor': nome_fornecedor,
                        'resultado_habilitacao': resultado_hab,
                        'valor_proposta': valor_proposta
                    })
                    
                    if len(licitacoes) >= limit:
                        break
                        
                except Exception as e:
                    logger.debug(f"  ⚠️ Erro ao processar linha: {str(e)}")
                    continue
            
            logger.debug(f"  📊 Estatísticas: Total={total_lidas}, Saúde={filtradas_saude}, Termo={filtradas_termo}, Duplicadas={duplicadas}")
            
            return licitacoes
            
        except Exception as e:
            logger.error(f"  ❌ Erro ao processar CSV: {str(e)}")
            return []
    
    def _converter_para_formato_padrao(self, lic: Dict) -> Optional[Dict]:
        """
        Converte licitação do CSV para formato padrão do sistema
        """
        try:
            # Parse de data
            data_edital = self._parse_date(lic.get('data_edital', ''))
            
            # Normalizar modalidade
            modalidade = self._normalizar_modalidade(lic.get('modalidade', ''))
            
            # Extrair medicamento do objeto
            texto_objeto = f"{lic.get('objeto', '')} {lic.get('descricao', '')} {lic.get('produto', '')}"
            medicamento = self._extrair_medicamento(texto_objeto)
            
            # Número do processo/edital
            numero_processo = lic.get('numero_edital', '') or lic.get('codigo_licitacao', 'N/A')
            
            # Município e órgão
            municipio = lic.get('municipio', 'São Paulo')
            orgao = lic.get('entidade', f'Prefeitura de {municipio}')
            
            # Status baseado no resultado da habilitação
            status = self._normalizar_status(lic.get('resultado_habilitacao', ''))
            
            # Parse de valor
            valor_proposta = self._parse_valor(lic.get('valor_proposta', ''))
            
            return {
                'id': str(uuid.uuid4()),
                
                # CAMPOS MANDATÓRIOS
                'titulo_licitacao': texto_objeto[:200] if texto_objeto.strip() else 'Sem título',
                'medicamento': medicamento,
                'estado': self.estado,
                'estado_uf': self.estado,
                'orgao_licitante': orgao[:200],
                'status': status,
                'status_aquisicao': status,
                'modalidade': modalidade,
                'numero_processo': numero_processo,
                
                # Datas
                'data_referencia': datetime.now(),
                'data_abertura': data_edital,
                'data_inicial': data_edital,
                'data_final': data_edital,
                'data_limite': data_edital,
                
                # Links
                'link_origem': self.dataset_url,
                'link_documento': None,
                
                # Metadados expandidos
                'fonte_nome': self.fonte,
                'fonte_id': f'sp-tce-{lic.get("codigo_licitacao", "").replace("/", "-")}',
                'numero_pregao': numero_processo,
                'uasg': None,
                'esfera': 'Municipal',
                'objeto': texto_objeto[:500],
                
                # Extras
                'municipio': municipio,
                'fornecedor': lic.get('nome_fornecedor', ''),
                'cnpj_fornecedor': lic.get('cnpj_fornecedor', ''),
                'valor_proposta': valor_proposta,
                
                # Itens
                'itens': [],
                
                # Tags
                'tags': self._extrair_tags(texto_objeto),
                'is_mock': False,
                'fonte': 'SP-TCE'
            }
            
        except Exception as e:
            logger.error(f"  ❌ Erro ao converter licitação: {str(e)}")
            return None
    
    def _normalizar_modalidade(self, modalidade: str) -> str:
        """Normaliza a modalidade da licitação"""
        if not modalidade:
            return 'Não informado'
        
        modalidade_lower = modalidade.lower().strip()
        
        # Verificar mapeamento direto
        for key, value in self.modalidade_map.items():
            if key in modalidade_lower:
                return value
        
        # Casos específicos
        if 'dispensa' in modalidade_lower:
            return 'Dispensa de Licitação'
        elif 'inexigibilidade' in modalidade_lower:
            return 'Inexigibilidade'
        elif 'pregão' in modalidade_lower or 'pregao' in modalidade_lower:
            if 'eletrônico' in modalidade_lower or 'eletronico' in modalidade_lower:
                return 'Pregão Eletrônico'
            return 'Pregão Presencial'
        elif 'concorrência' in modalidade_lower or 'concorrencia' in modalidade_lower:
            return 'Concorrência'
        
        return modalidade[:50] if len(modalidade) > 50 else modalidade
    
    def _normalizar_status(self, resultado: str) -> str:
        """Normaliza o status da licitação baseado no resultado da habilitação"""
        if not resultado:
            return 'Em Licitação'
        
        resultado_lower = resultado.lower().strip()
        
        if 'habilitad' in resultado_lower:
            return 'Habilitado'
        elif 'inabilitad' in resultado_lower:
            return 'Inabilitado'
        elif 'vencedor' in resultado_lower or 'adjudica' in resultado_lower:
            return 'Adjudicado'
        elif 'homologad' in resultado_lower:
            return 'Homologado'
        elif 'desclassifica' in resultado_lower:
            return 'Desclassificado'
        elif 'cancelad' in resultado_lower or 'revogad' in resultado_lower:
            return 'Cancelado'
        elif 'desert' in resultado_lower:
            return 'Deserto'
        elif 'fracassad' in resultado_lower:
            return 'Fracassado'
        
        return 'Em Licitação'
    
    def _extrair_medicamento(self, texto: str) -> str:
        """Extrai nome do medicamento do texto"""
        if not texto:
            return 'Não especificado'
        
        texto_lower = texto.lower()
        
        medicamentos = [
            'insulina', 'canabidiol', 'adalimumabe', 'pembrolizumabe', 'infliximabe',
            'metformina', 'omeprazol', 'paracetamol', 'dipirona', 'amoxicilina',
            'azitromicina', 'losartana', 'atenolol', 'ibuprofeno', 'diclofenaco',
            'tramadol', 'morfina', 'clonazepam', 'sertralina', 'fluoxetina',
            'cloroquina', 'hidroxicloroquina', 'ivermectina', 'ritonavir',
            'tocilizumabe', 'dexametasona', 'heparina', 'enoxaparina',
            'anlodipino', 'enalapril', 'captopril', 'hidroclorotiazida'
        ]
        
        for med in medicamentos:
            if med in texto_lower:
                return med.capitalize()
        
        if any(kw in texto_lower for kw in ['medicamento', 'fármaco', 'hospitalar', 'saúde', 'farmacêutico']):
            return 'Medicamento (ver objeto)'
        
        return 'Não especificado'
    
    def _extrair_tags(self, texto: str) -> List[str]:
        """Extrai tags relevantes do texto"""
        if not texto:
            return []
        
        texto_lower = texto.lower()
        tags = []
        
        if any(kw in texto_lower for kw in ['alto custo', 'especializado']):
            tags.append('alto_custo')
        if any(kw in texto_lower for kw in ['hospitalar', 'hospital']):
            tags.append('hospitalar')
        if any(kw in texto_lower for kw in ['urgente', 'emergência']):
            tags.append('urgente')
        if any(kw in texto_lower for kw in ['saúde', 'saude', 'secretaria de saúde']):
            tags.append('saude')
        if any(kw in texto_lower for kw in ['registro de preço', 'ata de registro']):
            tags.append('registro_precos')
        if any(kw in texto_lower for kw in ['medicamento', 'fármaco']):
            tags.append('medicamento')
        
        return tags
    
    def _parse_date(self, texto: str) -> Optional[datetime]:
        """Parse de data em formato brasileiro"""
        if not texto:
            return None
        
        texto_limpo = re.sub(r'[^\d/\-:\s]', '', texto).strip()
        
        formatos = [
            '%d/%m/%Y %H:%M:%S',
            '%d/%m/%Y %H:%M',
            '%d/%m/%Y',
            '%d-%m-%Y %H:%M:%S',
            '%d-%m-%Y',
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d'
        ]
        
        for formato in formatos:
            try:
                return datetime.strptime(texto_limpo[:19], formato)
            except ValueError:
                continue
        
        return None
    
    def _parse_valor(self, texto: str) -> Optional[float]:
        """Parse de valor monetário"""
        if not texto:
            return None
        
        try:
            valor_limpo = re.sub(r'[^\d,.]', '', str(texto).strip())
            
            if ',' in valor_limpo and '.' in valor_limpo:
                valor_limpo = valor_limpo.replace('.', '').replace(',', '.')
            elif ',' in valor_limpo:
                valor_limpo = valor_limpo.replace(',', '.')
            
            return float(valor_limpo)
        except ValueError:
            return None
    
    # Método de compatibilidade
    async def scrape(self, medicamento: str = None) -> List[Dict]:
        """Método de compatibilidade com interface padrão"""
        return await self.buscar_licitacoes(termo_busca=medicamento)
