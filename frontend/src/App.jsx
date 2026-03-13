import React, { useState, useEffect, Component } from 'react';
import { 
  Search, ListChecks, Trash2, Plus, Mail, Download, Database, 
  Zap, ShieldCheck, TrendingUp, Activity, Globe, FileDown, Upload, 
  FileArchive, X, Scale, Settings, Building, ChevronRight, MapPin, 
  Hash, Tag, Clock, CheckCircle, RefreshCw, User, PenTool, Radar, 
  BriefcaseBusiness, Star, Eye, Calendar, FileText, Package, DollarSign,
  AlertCircle, Loader2, AlertTriangle, Edit2, Pill, Shield
} from 'lucide-react';
import axios from 'axios';
import { Toaster, toast } from 'sonner';

const API = process.env.REACT_APP_BACKEND_URL + '/api';

// v67.1: ErrorBoundary para capturar erros de DOM
class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    console.error('ErrorBoundary caught:', error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="p-8 bg-red-50 border-2 border-red-200 rounded-xl text-center">
          <AlertTriangle size={48} className="mx-auto text-red-500 mb-4"/>
          <h3 className="text-lg font-bold text-red-700">Ocorreu um erro</h3>
          <p className="text-sm text-red-600 mt-2">{this.state.error?.message || 'Erro desconhecido'}</p>
          <button 
            onClick={() => this.setState({ hasError: false, error: null })}
            className="mt-4 px-6 py-2 bg-red-600 text-white rounded-lg font-bold"
          >
            Tentar Novamente
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}

function AppContent() {
  const [activeTab, setActiveTab] = useState('search'); 
  const [searchTerm, setSearchTerm] = useState('');
  const [searchCity, setSearchCity] = useState('');
  const [selectedUF, setSelectedUF] = useState('');
  const [selectedRadarId, setSelectedRadarId] = useState(null);
  const [damaStep, setDamaStep] = useState('upload');
  const [results, setResults] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [totalResults, setTotalResults] = useState(0);
  
  // v67.1: URL do ZIP para download direto (gerada pelo backend)
  const [damaZipUrl, setDamaZipUrl] = useState(null);

  // Listas e Radares
  const [minhasListas, setMinhasListas] = useState([
    {id: 1, name: 'Paloma', keywords: 'insulina, glicose'},
    {id: 2, name: 'Claudio', keywords: 'prolia, denosumabe'}
  ]);
  const [meusRadares, setMeusRadares] = useState([
    {id: 1, name: 'Radar Comercial SC', email: 'vendas.sc@gsm.com.br', freq: '8h', terms: 'canabidiol'}
  ]);
  const [radaresAtalho, setRadaresAtalho] = useState([
    {id: 'r1', name: 'Paloma', keywords: 'insulina'},
    {id: 'r2', name: 'Claudio', keywords: 'prolia'}
  ]);

  // DAMA IA v73.0 - Fluxo com Extração por Palavra-Chave
  const [editalFiles, setEditalFiles] = useState([]); // Array de PDFs
  const [timbradoFile, setTimbradoFile] = useState(null);
  const [damaEmpresa, setDamaEmpresa] = useState('c1');
  const [damaProcessing, setDamaProcessing] = useState(false);
  const [damaZipBlob, setDamaZipBlob] = useState(null);
  const [damaStats, setDamaStats] = useState(null);
  
  // DAMA v73.0 - Extração por Palavra-Chave
  const [damaItens, setDamaItens] = useState([]); // Itens extraídos pela IA
  const [damaMoeda, setDamaMoeda] = useState('BRL'); // BRL ou USD
  const [damaExtraindo, setDamaExtraindo] = useState(false);
  const [damaItensExtraidos, setDamaItensExtraidos] = useState(false);
  const [damaPasso, setDamaPasso] = useState(1);
  const [damaItemNumero, setDamaItemNumero] = useState(''); // Número do item manual (fallback)
  const [damaItemValor, setDamaItemValor] = useState(''); // Valor formatado
  const [damaItemValorRaw, setDamaItemValorRaw] = useState(''); // Valor numérico puro
  const [showEmpresaModal, setShowEmpresaModal] = useState(false); // Modal de cadastro
  const [showPdfPreview, setShowPdfPreview] = useState(false); // Visualizar PDF
  
  // v73.0: Filtro por Palavra-Chave
  const [damaPalavraChave, setDamaPalavraChave] = useState(''); // Ex: "Canabidiol"
  const [damaItensGrid, setDamaItensGrid] = useState([]); // Grid de itens filtrados pela IA

  // Central de Preços v43.0
  const [precosTermo, setPrecosTermo] = useState('');
  const [precosUF, setPrecosUF] = useState('');
  const [loadingPrecos, setLoadingPrecos] = useState(false);
  const [precosResultados, setPrecosResultados] = useState([]);
  const [precosAgregacoes, setPrecosAgregacoes] = useState(null);
  const [precosTotalResultados, setPrecosTotalResultados] = useState(0);

  // Ver Itens - controle de expansão
  const [expandedItens, setExpandedItens] = useState({});

  // Janela ANVISA - Radar de Desabastecimento
  const [anvisaAlertas, setAnvisaAlertas] = useState([]);
  const [anvisaStats, setAnvisaStats] = useState(null);
  const [anvisaLoading, setAnvisaLoading] = useState(false);
  const [anvisaAtualizando, setAnvisaAtualizando] = useState(false);
  const [anvisaCruzamento, setAnvisaCruzamento] = useState(null);
  const [anvisaCruzando, setAnvisaCruzando] = useState(false);
  const [anvisaExpandido, setAnvisaExpandido] = useState(null); // idx do alerta expandido

  // Empresas v63.0 - 10 Slots Editáveis com Timbrado
  const [companies, setCompanies] = useState([
    { 
      id: 'c1', 
      name: 'HC IMPORTAÇÕES EXPORTAÇÕES LTDA', 
      cnpj: '31.958.700/0001-17',
      ie: '084.050.99-3',
      address: 'Rua Domingos Dadalto, 127, Galpão 03, Rio Branco, Cariacica - ES',
      phone: '(11) 3164-4607',
      whatsapp: '(11) 99989-2696',
      email: 'claudio@gruposmartmedical.com.br',
      timbrado: null, // v63.0: Arquivo .docx do papel timbrado
      timbradoNome: 'HC.docx'
    },
    { id: 'c2', name: 'Smart Medical - Matriz SP', cnpj: '11.111.111/0001-11', ie: '', address: '', phone: '', whatsapp: '', email: '', timbrado: null, timbradoNome: '' },
    { id: 'c3', name: 'Smart Medical - Filial SC', cnpj: '22.222.222/0001-22', ie: '', address: '', phone: '', whatsapp: '', email: '', timbrado: null, timbradoNome: '' },
    { id: 'c4', name: 'GSM Distribuidora Eireli', cnpj: '33.333.333/0001-33', ie: '', address: '', phone: '', whatsapp: '', email: '', timbrado: null, timbradoNome: '' },
    { id: 'c5', name: '', cnpj: '', ie: '', address: '', phone: '', whatsapp: '', email: '', timbrado: null, timbradoNome: '' },
    { id: 'c6', name: '', cnpj: '', ie: '', address: '', phone: '', whatsapp: '', email: '', timbrado: null, timbradoNome: '' },
    { id: 'c7', name: '', cnpj: '', ie: '', address: '', phone: '', whatsapp: '', email: '', timbrado: null, timbradoNome: '' },
    { id: 'c8', name: '', cnpj: '', ie: '', address: '', phone: '', whatsapp: '', email: '', timbrado: null, timbradoNome: '' },
    { id: 'c9', name: '', cnpj: '', ie: '', address: '', phone: '', whatsapp: '', email: '', timbrado: null, timbradoNome: '' },
    { id: 'c10', name: '', cnpj: '', ie: '', address: '', phone: '', whatsapp: '', email: '', timbrado: null, timbradoNome: '' }
  ]);
  
  // Edição de empresa v53.0
  const [editingCompanyId, setEditingCompanyId] = useState(null);
  const [editCompanyForm, setEditCompanyForm] = useState({});

  // Carregar dados iniciais
  useEffect(() => {
    axios.get(`${API}/listas`).then(res => {
      const listas = res.data.listas || [];
      if (listas.length > 0) {
        setMinhasListas(listas.map(l => ({ id: l.id, name: l.nome, keywords: (l.medicamentos || []).join(', ') })));
        setRadaresAtalho(listas.slice(0, 5).map(l => ({ id: l.id, name: l.nome, keywords: (l.medicamentos || []).join(', ') })));
      }
    }).catch(() => {});
    
    axios.get(`${API}/radares`).then(res => {
      const radares = res.data.radares || [];
      if (radares.length > 0) {
        setMeusRadares(radares.map(r => ({ id: r.id, name: r.nome, email: r.email, freq: r.frequencia, terms: r.termos })));
      }
    }).catch(() => {});
    
    // Carregar empresas do backend (v63.0 - inclui timbrado)
    axios.get(`${API}/empresas`).then(res => {
      const empresasDB = res.data.empresas || [];
      if (empresasDB.length > 0) {
        // v63.0: Mapear com dados do timbrado
        const merged = empresasDB.map(emp => ({
          ...emp,
          timbrado: null, // Arquivo em memória (não vem do backend)
          timbradoNome: emp.timbrado_nome || '' // Nome do arquivo cadastrado
        }));
        
        // Completar com slots vazios até 10
        for (let i = empresasDB.length; i < 10; i++) {
          merged.push({ 
            id: `c${i+1}`, 
            name: '', 
            cnpj: '', 
            ie: '', 
            address: '', 
            phone: '', 
            whatsapp: '', 
            email: '',
            timbrado: null,
            timbradoNome: ''
          });
        }
        setCompanies(merged.slice(0, 10));
      }
    }).catch(() => {});
  }, []);

  // Busca conectada à API real
  const executarBusca = async (termo, cidade, uf) => {
    if (!termo && !cidade) return;
    setIsLoading(true);
    try {
      const params = new URLSearchParams();
      if (termo) params.append('q', termo);
      if (cidade) params.append('municipio', cidade);
      if (uf) params.append('estados', uf);
      params.append('limit', '50');
      
      const res = await axios.get(`${API}/search/unified?${params.toString()}`);
      const resultados = res.data.resultados || [];
      setTotalResults(res.data.total || resultados.length);
      
      // Mapear para formato GSM/tender-finder-10
      setResults(resultados.map(e => ({
        id: e.id || e.id_gsm || e.hash_dedup || e.id_externo || `${Date.now()}-${Math.random()}`,
        // Metadados do Header
        portal: (e.portal_captura || e.fonte || 'PNCP').replace(/AGREGADOR\//g, ''),
        uasg: e.uasg || e.dados_orgao?.cnpj || e.cnpj_orgao || e.codigo_uasg || 'N/A',
        licitacao_num: e.numero_processo || e.numero_licitacao || e.numero_compra || 'N/A',
        modalidade: e.modalidade || 'Pregão Eletrônico',
        // Órgão e Local (Hierarquia: CIDADE - UF / ÓRGÃO)
        orgao: e.orgao || e.nome_orgao || 'Órgão não informado',
        cidade: e.municipio || e.cidade || '',
        uf: e.uf || e.estado || '',
        // Objeto
        objeto: e.objeto || e.descricao || e.medicamento || 'Objeto não informado',
        // Datas
        data_publicacao: e.data_publicacao ? new Date(e.data_publicacao).toLocaleDateString('pt-BR') : '-',
        data_abertura: e.data_abertura ? new Date(e.data_abertura).toLocaleString('pt-BR') : '-',
        data_final: (e.data_encerramento || e.data_final) ? new Date(e.data_encerramento || e.data_final).toLocaleString('pt-BR') : '-',
        // Valores
        valor_total: (e.valor_total || e.valor_total_estimado) ? `R$ ${Number(e.valor_total || e.valor_total_estimado).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}` : 'A definir',
        valor_estimado: e.valor_estimado ? `R$ ${Number(e.valor_estimado).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}` : null,
        // Link - PÁGINA DO PORTAL (como o Effecti faz)
        // O botão "Baixar Edital" abre a página do portal do órgão
        link_portal: e.link_portal || e.link_origem || e.link_edital || e.link_documento || e.url || '#',
        link_documento: e.link_documento || e.link_edital || null,
        link_origem: e.link_origem || e.link_portal || e.url || '#',
        // PDF direto (quando disponível via Google Cloud Storage)
        link_pdf: e.link_pdf || null,
        // Status
        status: e.status_oportunidade || e.status || 'ATIVA',
        situacao: e.situacao || '',
        id_gsm: e.id_externo || e.id_gsm || e.hash_dedup || '-',
        id_externo: e.id_externo || '',
        perfil_busca: termo || 'Busca Direta',
        fonte_origem: e.fonte_origem || '',
        // Anexos do edital
        anexos: e.anexos || [],
        // Metadados PNCP para buscar itens/arquivos sob demanda
        pncp_cnpj: e._pncp_cnpj || '',
        pncp_ano: e._pncp_ano || '',
        pncp_seq: e._pncp_seq || '',
        // ITENS DO EDITAL
        itens_texto: typeof e.itens === 'string' && e.itens.length > 5 ? e.itens : null,
        itens: Array.isArray(e.itens_correspondentes) && e.itens_correspondentes.length > 0
          ? e.itens_correspondentes.map((it, idx) => ({
              grupo: it.grupo || '1',
              numero: it.numero_item || String(idx + 1),
              descricao: it.descricao || it.nome || 'Item',
              exclusivo_mpe: it.exclusivo_mpe ? 'Sim' : 'Não',
              quantidade: it.quantidade || it.qtd || '-',
              unidade: it.unidade || 'UN',
              valor_unitario: it.valor_unitario ? `R$ ${Number(it.valor_unitario).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}` : '-',
              valor_total: it.valor_total ? `R$ ${Number(it.valor_total).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}` : '-'
            }))
          : []
      })));
    } catch (err) {
      console.error('Erro na busca:', err);
      setResults([]);
    } finally { 
      setIsLoading(false); 
    }
  };

  // REGRA DE HIGIENE: Selecionar Radar/Lista atualiza busca
  const handleSelectRadar = (id, keywords) => {
    setSelectedRadarId(id);
    setSearchCity('');
    setSelectedUF('');
    if (keywords) {
      // v65.1: Atualizar searchTerm ANTES de executar busca para highlight correto
      setSearchTerm(keywords);
      executarBusca(keywords, '', '');
    } else {
      setSearchTerm('');
    }
  };

  // REGRA DE HIGIENE: Digitar manual desmarca radar/lista
  const handleManualTyping = (val) => {
    setSearchTerm(val);
    if (val !== '') setSelectedRadarId(null);
  };

  // v74.1: Link para PÁGINA DO PORTAL (como o Effecti faz)
  // O botão abre a página do portal onde o edital está publicado
  // O usuário baixa o PDF diretamente do portal do órgão
  const getBidDownloadUrl = (bid) => {
    // Download via nosso proxy (baixa do PNCP e serve direto)
    if (bid.link_pdf && bid.link_pdf.startsWith('/api/')) return `${API}${bid.link_pdf.replace('/api', '')}`;
    if (bid.link_pdf && bid.link_pdf.startsWith('http')) return bid.link_pdf;
    let url = bid.link_portal || bid.link_edital || bid.link_origem || bid.link_documento || '#';
    if (url.includes('pncp.gov.br/app/compras/')) {
      url = url.replace('/app/compras/', '/app/editais/');
    }
    return url;
  };

  // ==================== GESTÃO DE EMPRESAS v53.0 ====================
  const startEditCompany = (company) => {
    setEditingCompanyId(company.id);
    setEditCompanyForm({ ...company });
  };
  
  const cancelEditCompany = () => {
    setEditingCompanyId(null);
    setEditCompanyForm({});
  };
  
  // v65.1: Salvar empresa com upload/exclusão de timbrado
  const saveCompany = async () => {
    const companyToSave = { ...editCompanyForm };
    const timbradoFile = companyToSave.timbrado;
    const timbradoRemovido = companyToSave.timbradoRemovido;
    
    // Atualizar localmente primeiro
    setCompanies(prev => prev.map(c => 
      c.id === editingCompanyId ? { 
        ...companyToSave,
        timbradoNome: timbradoRemovido ? '' : (timbradoFile?.name || companyToSave.timbradoNome)
      } : c
    ));
    
    try {
      // 1. Salvar dados da empresa
      const empresaData = {
        id: companyToSave.id,
        name: companyToSave.name || '',
        cnpj: companyToSave.cnpj || '',
        ie: companyToSave.ie || '',
        address: companyToSave.address || '',
        phone: companyToSave.phone || '',
        whatsapp: companyToSave.whatsapp || '',
        email: companyToSave.email || ''
      };
      
      await axios.post(`${API}/empresas/salvar`, empresaData);
      console.log('✅ Dados da empresa salvos');
      
      // 2. v65.1: Se timbrado foi removido, deletar do servidor
      if (timbradoRemovido) {
        try {
          await axios.delete(`${API}/empresas/${companyToSave.id}/timbrado`);
          console.log('✅ Timbrado excluído com sucesso');
          
          // Atualizar estado local
          setCompanies(prev => prev.map(c => 
            c.id === editingCompanyId 
              ? { ...c, timbrado: null, timbradoNome: '' }
              : c
          ));
        } catch (e) {
          console.error('Erro ao excluir timbrado:', e);
        }
      }
      // 3. Se tem arquivo de timbrado novo, fazer upload
      else if (timbradoFile instanceof File) {
        const formData = new FormData();
        formData.append('timbrado', timbradoFile);
        
        await axios.post(`${API}/empresas/${companyToSave.id}/timbrado`, formData, {
          headers: { 'Content-Type': 'multipart/form-data' }
        });
        
        console.log('✅ Timbrado salvo com sucesso');
        
        // Atualizar estado local com nome do timbrado
        setCompanies(prev => prev.map(c => 
          c.id === editingCompanyId 
            ? { ...c, timbradoNome: timbradoFile.name }
            : c
        ));
      }
      
      alert('✅ Empresa salva com sucesso!');
      
    } catch (err) {
      console.error('Erro ao salvar empresa:', err);
      alert('⚠️ Erro ao salvar no servidor. Dados mantidos localmente.');
    }
    
    setEditingCompanyId(null);
    setEditCompanyForm({});
  };

  // ==================== DAMA IA v65.5 ====================
  
  // Extrair itens do edital PDF (usa primeiro arquivo se múltiplos)
  const extrairItensEdital = async () => {
    if (!editalFiles || editalFiles.length === 0) {
      alert('Selecione pelo menos um PDF do edital');
      return;
    }
    
    setDamaExtraindo(true);
    
    try {
      const formData = new FormData();
      // v65.5: Usar o primeiro arquivo para extração
      formData.append('edital', editalFiles[0]);
      
      const response = await axios.post(`${API}/dama/extrair-itens`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 120000
      });
      
      const itensExtraidos = response.data.itens || [];
      
      // Adicionar campos de configuração a cada item
      const itensConfigurados = itensExtraidos.map((item, idx) => ({
        ...item,
        id: idx + 1,
        participar: true, // Checkbox: participar ou não
        preco_unitario: item.valor_referencia || 0,
        preco_editado: false
      }));
      
      setDamaItens(itensConfigurados);
      setDamaItensExtraidos(true);
      setDamaStats(response.data.stats || null);
      
    } catch (error) {
      console.error('Erro ao extrair itens:', error);
      alert('Erro ao extrair itens: ' + (error.response?.data?.detail || error.message));
    } finally {
      setDamaExtraindo(false);
    }
  };
  
  // Atualizar participação em item
  const toggleItemParticipacao = (itemId) => {
    setDamaItens(prev => prev.map(item => 
      item.id === itemId ? {...item, participar: !item.participar} : item
    ));
  };
  
  // Atualizar preço de um item
  const atualizarPrecoItem = (itemId, preco) => {
    setDamaItens(prev => prev.map(item => 
      item.id === itemId ? {...item, preco_unitario: parseFloat(preco) || 0, preco_editado: true} : item
    ));
  };
  
  // Processar DAMA - v65.5: Usa múltiplos PDFs e timbrado cadastrado
  // Função legada - mantida para compatibilidade
  const processarDAMA = async () => {
    const empresaSelecionada = companies.find(c => c.id === damaEmpresa);
    
    if (!editalFiles || editalFiles.length === 0) {
      alert('Selecione pelo menos um PDF do edital');
      return;
    }
    
    const temTimbradoEmMemoria = empresaSelecionada?.timbrado instanceof File;
    const temTimbradoCadastrado = empresaSelecionada?.timbradoNome && empresaSelecionada.timbradoNome.length > 0;
    
    if (!temTimbradoEmMemoria && !temTimbradoCadastrado) {
      alert('A empresa selecionada não tem papel timbrado cadastrado. Vá em Configurações para cadastrar.');
      return;
    }
    
    setDamaProcessing(true);
    
    try {
      const formData = new FormData();
      
      editalFiles.forEach((file) => {
        formData.append('edital', file);
      });
      
      if (temTimbradoEmMemoria) {
        formData.append('timbrado', empresaSelecionada.timbrado);
      }
      
      formData.append('empresa_id', damaEmpresa);
      formData.append('custo_unitario', '0'); // v70.1: Removido campo de custo
      formData.append('moeda', damaMoeda);
      
      if (damaItens.length > 0) {
        const itensParaEnviar = damaItens
          .filter(item => item.participar)
          .map(item => ({
            item: item.item,
            descricao: item.descricao,
            quantidade: item.quantidade,
            preco_unitario: item.preco_unitario,
            unidade: item.unidade
          }));
        formData.append('itens_config', JSON.stringify(itensParaEnviar));
      }
      
      const response = await axios.post(`${API}/dama/process`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        responseType: 'blob',
        timeout: 180000
      });
      
      console.log('📦 [v66.0] Resposta DAMA:', { size: response.data.size, type: response.data.type });
      
      if (response.data.size > 0) {
        const zipBlob = response.data;
        const itensParticipando = damaItens.filter(i => i.participar).length;
        const nomesPdfs = editalFiles.map(f => f.name).join(', ');
        const nomeArquivo = `kit_licitacao_${Date.now()}.zip`;
        
        const blob = new Blob([zipBlob], { type: 'application/zip' });
        const blobUrl = window.URL.createObjectURL(blob);
        
        setDamaZipBlob(blobUrl);
        setDamaStats({
          orgao: 'Processado com sucesso',
          numero_processo: nomesPdfs,
          itens_processados: itensParticipando > 0 ? itensParticipando : '-',
          empresa: empresaSelecionada?.name || 'Empresa não encontrada',
          moeda: damaMoeda === 'BRL' ? 'R$ Real' : '$ Dólar',
          zipFilename: nomeArquivo
        });
        setDamaStep('success');
        setDamaProcessing(false);
        
        console.log('✅ [v66.0] Kit pronto para download');
      } else {
        throw new Error('ZIP vazio retornado pelo servidor');
      }
      
    } catch (error) {
      console.error('Erro no DAMA:', error);
      alert('Erro ao processar DAMA: ' + (error.response?.data?.detail || error.message));
      setDamaProcessing(false);
    }
  };
  
  // v66.0: Processamento DAMA sem download automático (evita crash insertBefore)
  // v73.0: Processar DAMA - Suporta grid de itens OU entrada manual
  const processarDAMASimplificado = async () => {
    const empresaSelecionada = companies.find(c => c.id === damaEmpresa);
    
    if (!editalFiles || editalFiles.length === 0) {
      alert('Selecione pelo menos um PDF do edital');
      return;
    }
    
    // v73.0: Validação condicional - grid OU entrada manual
    if (damaItensGrid.length === 0) {
      // Usando entrada manual
      if (!damaItemNumero || !damaItemValorRaw) {
        alert('Informe o número do item e o valor');
        return;
      }
    } else {
      // Usando grid de itens extraídos
      const itensSelecionados = damaItensGrid.filter(i => i.selecionado && i.valorRaw);
      if (itensSelecionados.length === 0) {
        alert('Selecione pelo menos um item e preencha o valor');
        return;
      }
    }
    
    const temTimbradoEmMemoria = empresaSelecionada?.timbrado instanceof File;
    const temTimbradoCadastrado = empresaSelecionada?.timbradoNome && empresaSelecionada.timbradoNome.length > 0;
    
    if (!temTimbradoEmMemoria && !temTimbradoCadastrado) {
      alert('A empresa selecionada não tem papel timbrado cadastrado. Clique em editar para adicionar.');
      return;
    }
    
    setDamaProcessing(true);
    
    try {
      const formData = new FormData();
      
      // Anexar múltiplos PDFs
      editalFiles.forEach((file) => {
        formData.append('edital', file);
      });
      
      if (temTimbradoEmMemoria) {
        formData.append('timbrado', empresaSelecionada.timbrado);
      }
      
      formData.append('empresa_id', damaEmpresa);
      formData.append('custo_unitario', '0');
      formData.append('moeda', damaMoeda);
      
      // v73.0: Usar itens do grid (extração por palavra-chave) ou item manual
      let itemConfig;
      let itensInfo;
      
      if (damaItensGrid.length > 0) {
        // Usar itens extraídos do grid
        itemConfig = damaItensGrid
          .filter(item => item.selecionado && item.valorRaw)
          .map(item => ({
            item: item.numero,
            descricao: item.descricao,
            quantidade: item.quantidade || 1,
            preco_unitario: parseFloat(item.valorRaw) || 0,
            unidade: item.unidade || 'UN',
            participar: true
          }));
        itensInfo = itemConfig.map(i => `Item ${i.item}`).join(', ');
      } else {
        // Fallback: item manual
        const valorNumerico = parseFloat(damaItemValorRaw) || 0;
        itemConfig = [{
          item: damaItemNumero,
          descricao: `Item ${damaItemNumero}`,
          quantidade: 1,
          preco_unitario: valorNumerico,
          unidade: 'UN',
          participar: true
        }];
        itensInfo = `Item ${damaItemNumero}`;
      }
      
      formData.append('itens_config', JSON.stringify(itemConfig));
      if (damaPalavraChave) {
        formData.append('palavra_chave', damaPalavraChave);
      }
      
      console.log('🚀 [v73.0] Enviando DAMA:', {
        empresa: empresaSelecionada?.name,
        itens: itemConfig.length,
        palavraChave: damaPalavraChave,
        moeda: damaMoeda,
        arquivos: editalFiles.length
      });
      
      const response = await axios.post(`${API}/dama/process`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        responseType: 'blob',
        timeout: 180000
      });
      
      console.log('📦 [v73.0] Resposta DAMA:', { size: response.data.size, type: response.data.type });
      
      const zipFilename = `kit_licitacao_${damaPalavraChave || 'proposta'}_${Date.now()}.zip`;
      
      if (response.data.size > 0) {
        const blob = new Blob([response.data], { type: 'application/zip' });
        const blobUrl = window.URL.createObjectURL(blob);
        
        console.log('📦 [v73.0] Blob criado:', { size: blob.size, url: blobUrl });
        
        const nomesPdfs = editalFiles.map(f => f.name).join(', ');
        const valorTotal = itemConfig.reduce((sum, i) => sum + (i.preco_unitario * i.quantidade), 0);
        const valorExibicao = formatarMoeda(valorTotal, damaMoeda);
        
        const stats = {
          orgao: 'Processado com sucesso',
          numero_processo: nomesPdfs,
          itens_processados: itensInfo,
          empresa: empresaSelecionada?.name || 'Empresa não encontrada',
          valor_total: `${damaMoeda === 'BRL' ? 'R$' : '$'} ${valorExibicao}`,
          moeda: damaMoeda === 'BRL' ? 'R$ Real' : '$ Dólar',
          zipFilename: zipFilename,
          arquivos: editalFiles.length,
          palavraChave: damaPalavraChave || '-'
        };
        
        // v73.0: Apenas atualiza estados - SEM download automático
        setDamaZipBlob(blobUrl);
        setDamaStats(stats);
        setDamaStep('success');
        setDamaProcessing(false);
        
      } else {
        throw new Error('ZIP vazio retornado pelo servidor');
      }
      
    } catch (error) {
      console.error('Erro no DAMA:', error);
      alert('Erro ao processar DAMA: ' + (error.response?.data?.detail || error.message));
      setDamaProcessing(false);
    }
  };
  
  // v73.0: Função removida - download agora é feito via link direto na UI
  const downloadDAMAZip = () => {
    console.log('🔽 [v73.0] downloadDAMAZip - usando link direto');
  };
  
  // Função auxiliar para upload de timbrado da empresa
  const handleUploadTimbrado = (empresaId, file) => {
    if (!file) return;
    
    setCompanies(prev => prev.map(c => 
      c.id === empresaId 
        ? { ...c, timbrado: file, timbradoNome: file.name }
        : c
    ));
  };
  
  // v70.1: Formatação de moeda com máscara automática
  const formatarMoeda = (valor, moeda) => {
    if (!valor && valor !== 0) return '';
    const numero = parseFloat(valor);
    if (isNaN(numero)) return '';
    
    if (moeda === 'BRL') {
      return numero.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    } else {
      return numero.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    }
  };
  
  // v73.0: Handler para input de valor SEM formatação automática (permite edição fluida)
  const handleValorChange = (e, itemId = null) => {
    let value = e.target.value;
    
    // Permitir campo vazio
    if (value === '' || value === null || value === undefined) {
      if (itemId) {
        // Atualizar item no grid
        setDamaItensGrid(prev => prev.map(item => 
          item.id === itemId ? { ...item, valor: '', valorRaw: '' } : item
        ));
      } else {
        setDamaItemValorRaw('');
        setDamaItemValor('');
      }
      return;
    }
    
    // Aceitar apenas números, vírgula e ponto
    value = value.replace(/[^\d.,]/g, '');
    
    // Converter para número
    let numValue;
    if (damaMoeda === 'BRL') {
      numValue = value.replace(/\./g, '').replace(',', '.');
    } else {
      numValue = value.replace(/,/g, '');
    }
    
    const numero = parseFloat(numValue);
    
    if (itemId) {
      // Atualizar item no grid
      setDamaItensGrid(prev => prev.map(item => 
        item.id === itemId 
          ? { ...item, valor: value, valorRaw: !isNaN(numero) ? numero.toString() : '' } 
          : item
      ));
    } else {
      // Campo único
      if (!isNaN(numero)) {
        setDamaItemValorRaw(numero.toString());
        setDamaItemValor(value); // v73.0: Não formata automaticamente, deixa o usuário digitar livremente
      } else {
        setDamaItemValorRaw('');
        setDamaItemValor(value);
      }
    }
  };
  
  // v73.0: Extrair itens do edital por palavra-chave usando Gemini
  const extrairItensPorPalavraChave = async () => {
    if (!damaPalavraChave.trim()) {
      alert('Digite uma palavra-chave para filtrar (Ex: Canabidiol)');
      return;
    }
    
    if (editalFiles.length === 0) {
      alert('Faça upload do PDF do edital primeiro');
      return;
    }
    
    setDamaExtraindo(true);
    
    try {
      const formData = new FormData();
      editalFiles.forEach(file => formData.append('edital', file));
      formData.append('palavra_chave', damaPalavraChave);
      
      const response = await axios.post(`${API}/dama/extrair-itens-filtrado`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 120000
      });
      
      console.log('📋 [v73.1] Itens extraídos:', response.data);
      
      if (response.data.itens && response.data.itens.length > 0) {
        // Mapear itens para o grid com IDs únicos
        const itensComId = response.data.itens.map((item, idx) => ({
          id: `item-${Date.now()}-${idx}`,
          numero: item.numero || item.item || (idx + 1).toString(),
          descricao: item.descricao || '',
          quantidade: item.quantidade || 1,
          unidade: item.unidade || 'UN',
          valor: '',
          valorRaw: '',
          selecionado: true
        }));
        
        setDamaItensGrid(itensComId);
        setDamaItensExtraidos(true);
        
        // Mostrar termos buscados
        const termos = damaPalavraChave.split(',').map(t => t.trim()).filter(t => t);
        alert(`✅ ${itensComId.length} item(ns) encontrado(s) com: ${termos.join(', ')}`);
      } else {
        const termos = damaPalavraChave.split(',').map(t => t.trim()).filter(t => t);
        alert(`Nenhum item encontrado com os termos: ${termos.join(', ')}. Tente outros termos.`);
      }
      
    } catch (error) {
      console.error('Erro ao extrair itens:', error);
      alert('Erro ao extrair itens: ' + (error.response?.data?.detail || error.message));
    } finally {
      setDamaExtraindo(false);
    }
  };
  
  // v70.1: Visualizar PDF do edital
  const visualizarEdital = () => {
    if (editalFiles.length > 0) {
      const file = editalFiles[0];
      const url = URL.createObjectURL(file);
      window.open(url, '_blank');
    }
  };
  
  // Reset DAMA para nova proposta v73.0
  const resetDAMA = () => {
    setDamaStep('upload');
    setDamaPasso(1);
    setEditalFiles([]);
    setTimbradoFile(null);
    // Limpar blob URL anterior
    if (damaZipBlob && damaZipBlob.startsWith('blob:')) {
      window.URL.revokeObjectURL(damaZipBlob);
    }
    setDamaZipBlob(null);
    setDamaStats(null);
    setDamaItemNumero('');
    setDamaItemValor('');
    setDamaItemValorRaw('');
    setDamaItens([]);
    setDamaItensExtraidos(false);
    setDamaMoeda('BRL');
    setShowPdfPreview(false);
    // v73.0: Reset dos novos estados
    setDamaPalavraChave('');
    setDamaItensGrid([]);
  };

  // ==================== CENTRAL DE PREÇOS v43.0 ====================
  
  // Buscar preços históricos
  const buscarPrecos = async () => {
    if (!precosTermo.trim()) {
      alert('Digite um termo para pesquisar');
      return;
    }
    
    setLoadingPrecos(true);
    setPrecosResultados([]);
    setPrecosAgregacoes(null);
    
    try {
      const params = new URLSearchParams();
      params.append('q', precosTermo);
      if (precosUF) params.append('uf', precosUF);
      params.append('limite', '100');
      params.append('use_cache', 'true');
      
      const response = await axios.get(`${API}/precos/search?${params.toString()}`);
      
      const data = response.data;
      
      // Atualizar estados
      setPrecosResultados(data.resultados || []);
      setPrecosAgregacoes(data.agregacoes || null);
      setPrecosTotalResultados(data.total || 0);
      
    } catch (error) {
      console.error('Erro ao buscar preços:', error);
      alert('Erro ao buscar preços: ' + (error.response?.data?.detail || error.message));
    } finally {
      setLoadingPrecos(false);
    }
  };

  // ==================== JANELA ANVISA ====================
  const carregarAnvisa = async () => {
    setAnvisaLoading(true);
    try {
      const res = await axios.get(`${API}/anvisa/alertas`);
      setAnvisaAlertas(res.data.alertas || []);
      setAnvisaStats(res.data.estatisticas || null);
    } catch (err) {
      console.error('Erro ao carregar ANVISA:', err);
    } finally {
      setAnvisaLoading(false);
    }
  };

  const atualizarAnvisa = async () => {
    setAnvisaAtualizando(true);
    try {
      await axios.post(`${API}/anvisa/atualizar`);
      await carregarAnvisa();
      toast.success('ANVISA atualizada com sucesso!');
    } catch (err) {
      console.error('Erro ao atualizar ANVISA:', err);
      toast.error('Erro ao atualizar ANVISA');
    } finally {
      setAnvisaAtualizando(false);
    }
  };

  const cruzarLicitacoes = async () => {
    setAnvisaCruzando(true);
    try {
      const res = await axios.post(`${API}/anvisa/cruzar-licitacoes`);
      setAnvisaCruzamento(res.data);
      const total = res.data.resumo?.medicamentos_com_licitacao || 0;
      if (total > 0) {
        toast.success(`${total} medicamento(s) com licitações encontradas!`);
      } else {
        toast.info('Nenhuma licitação encontrada para os medicamentos em alerta');
      }
    } catch (err) {
      console.error('Erro ao cruzar licitações:', err);
      toast.error('Erro ao buscar licitações');
    } finally {
      setAnvisaCruzando(false);
    }
  };

  // Highlight com <mark> amarelo (v65.3 - Match parcial correto)
  const highlightText = (text, highlight) => {
    if (!text) return '';
    if (!highlight || !highlight.trim()) return text;
    
    try {
      const textStr = String(text);
      
      // v65.3: Dividir por vírgula para suportar múltiplos termos
      // Filtrar termos com pelo menos 3 caracteres para evitar matches falsos
      const termos = highlight.split(',')
        .map(t => t.trim().toLowerCase())
        .filter(t => t.length >= 3);
      
      if (termos.length === 0) return text;
      
      // v65.3: Criar regex mais simples - só destacar a parte que contém o termo
      const escapedTermos = termos.map(t => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
      const regex = new RegExp(`(${escapedTermos.join('|')})`, 'gi');
      
      // Dividir o texto
      const parts = textStr.split(regex);
      
      // Se não encontrou nada, retornar texto original
      if (parts.length === 1) return text;
      
      return (
        <span>
          {parts.map((part, i) => {
            if (!part) return null;
            
            // Verificar se esta parte É um dos termos buscados (match exato parcial)
            const partLower = part.toLowerCase();
            const isMatch = termos.some(termo => partLower === termo);
            
            if (isMatch) {
              return <mark key={`hl-${i}`} className="bg-yellow-300 px-1 font-bold">{part}</mark>;
            }
            return <span key={`txt-${i}`}>{part}</span>;
          })}
        </span>
      );
    } catch (e) { 
      console.error('Erro no highlight:', e);
      return text; 
    }
  };

  return (
    <div className="min-h-screen bg-[#F1F5F9] font-sans text-slate-900 flex flex-col">
      <Toaster position="top-right" richColors />
      
      {/* ========== HEADER PRINCIPAL ========== */}
      <header className="bg-[#0F172A] text-white p-6 sticky top-0 z-50 shadow-2xl border-b-4 border-blue-600">
        <div className="max-w-7xl mx-auto flex justify-between items-center">
          <div className="flex items-center gap-8">
            <div className="rounded-2xl shadow-xl overflow-hidden" style={{minWidth: '200px'}}>
              <img 
                src="https://customer-assets.emergentagent.com/job_edital-seeker/artifacts/m5l6jiyo_LOGO-2-2048x828.png" 
                alt="Grupo Smart Medical" 
                className="h-16 w-auto object-contain"
                style={{display: 'block'}}
              />
            </div>
            <div className="hidden lg:block">
              <p className="text-xs text-emerald-400 font-bold uppercase tracking-widest flex items-center gap-2">
                <ShieldCheck size={16}/> v73.1 - Sistema Proprietário GSM Intelligence
              </p>
            </div>
          </div>
          
          {/* Navegação com 5 abas */}
          <nav className="flex bg-slate-800 p-1.5 rounded-2xl border border-slate-700">
            <button onClick={() => setActiveTab('search')} className={`px-5 py-3 rounded-xl text-xs font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'search' ? 'bg-blue-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`}>
              <Search size={20}/> Pesquisa
            </button>
            <button onClick={() => setActiveTab('lists')} className={`px-5 py-3 rounded-xl text-xs font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'lists' ? 'bg-indigo-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`}>
              <ListChecks size={20}/> Minhas Listas
            </button>
            <button onClick={() => setActiveTab('radar')} className={`px-5 py-3 rounded-xl text-xs font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'radar' ? 'bg-emerald-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`}>
              <Radar size={20}/> Radares
            </button>
            <button onClick={() => setActiveTab('precos')} className={`px-5 py-3 rounded-xl text-xs font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'precos' ? 'bg-amber-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`}>
              <TrendingUp size={20}/> Preços
            </button>
            <button onClick={() => { setActiveTab('anvisa'); if (anvisaAlertas.length === 0) carregarAnvisa(); }} data-testid="tab-anvisa" className={`px-5 py-3 rounded-xl text-xs font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'anvisa' ? 'bg-red-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`}>
              <Pill size={20}/> Janela ANVISA
            </button>
            <button onClick={() => setActiveTab('dama')} className={`px-5 py-3 rounded-xl text-xs font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'dama' ? 'bg-purple-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`}>
              <Zap size={20}/> DAMA IA
            </button>
            <button onClick={() => setActiveTab('settings')} className={`px-4 py-3 transition-all ${activeTab === 'settings' ? 'text-white bg-slate-700 rounded-xl' : 'text-slate-400 hover:text-white'}`}>
              <Settings size={24}/>
            </button>
          </nav>
        </div>
      </header>

      <main className="max-w-7xl mx-auto p-6 md:p-10 w-full flex-grow">
        
        {/* v67.1: Containers estáticos com IDs para evitar insertBefore */}
        <div id="tab-container-search" style={{ display: activeTab === 'search' ? 'block' : 'none' }}>
          <div className="space-y-8">
            
            {/* PAINEL DE FILTROS - 3 CAMPOS INDEPENDENTES (GSM STYLE) */}
            <div className="bg-white p-8 rounded-3xl shadow-xl border border-slate-200">
              <div className="grid grid-cols-1 md:grid-cols-12 gap-4">
                
                {/* Filtro 1: Medicamento/Produto */}
                <div className="md:col-span-5 relative">
                  <label className="block text-xs font-black text-slate-500 uppercase tracking-wider mb-2 ml-2">
                    <Package size={14} className="inline mr-1"/> Medicamento / Produto / NCM
                  </label>
                  <div className="relative">
                    <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400" size={20} />
                    <input 
                      type="text" 
                      placeholder="Ex: Insulina, Canabidiol, Prolia..." 
                      className="w-full pl-12 pr-4 py-4 bg-slate-50 border-2 border-slate-200 rounded-xl font-semibold text-lg focus:border-blue-500 focus:ring-2 focus:ring-blue-200 outline-none transition-all" 
                      value={searchTerm} 
                      onChange={(e) => handleManualTyping(e.target.value)} 
                      onFocus={() => setSearchTerm('')}
                      data-testid="search-input"
                    />
                  </div>
                </div>
                
                {/* Filtro 2: Município/Cidade */}
                <div className="md:col-span-3 relative">
                  <label className="block text-xs font-black text-slate-500 uppercase tracking-wider mb-2 ml-2">
                    <MapPin size={14} className="inline mr-1"/> Município / Cidade
                  </label>
                  <div className="relative">
                    <MapPin className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400" size={20} />
                    <input 
                      type="text" 
                      placeholder="Ex: São Paulo, Barretos..." 
                      className="w-full pl-12 pr-4 py-4 bg-slate-50 border-2 border-slate-200 rounded-xl font-semibold text-lg focus:border-blue-500 outline-none transition-all" 
                      value={searchCity} 
                      onChange={(e) => setSearchCity(e.target.value)} 
                    />
                  </div>
                </div>
                
                {/* Filtro 3: Estado/UF - v53.0 CSS FIX */}
                <div className="md:col-span-2">
                  <label className="block text-xs font-black text-slate-500 uppercase tracking-wider mb-2 ml-2">
                    <Globe size={14} className="inline mr-1"/> UF
                  </label>
                  <select 
                    className="w-full py-4 px-3 bg-slate-50 border-2 border-slate-200 rounded-xl font-semibold text-base focus:border-blue-500 outline-none transition-all cursor-pointer truncate" 
                    value={selectedUF} 
                    onChange={(e) => setSelectedUF(e.target.value)}
                    style={{ minWidth: '120px' }}
                  >
                    <option value="">🇧🇷 Todos</option>
                    <option value="AC">AC</option><option value="AL">AL</option><option value="AP">AP</option>
                    <option value="AM">AM</option><option value="BA">BA</option><option value="CE">CE</option>
                    <option value="DF">DF</option><option value="ES">ES</option><option value="GO">GO</option>
                    <option value="MA">MA</option><option value="MT">MT</option><option value="MS">MS</option>
                    <option value="MG">MG</option><option value="PA">PA</option><option value="PB">PB</option>
                    <option value="PR">PR</option><option value="PE">PE</option><option value="PI">PI</option>
                    <option value="RJ">RJ</option><option value="RN">RN</option><option value="RS">RS</option>
                    <option value="RO">RO</option><option value="RR">RR</option><option value="SC">SC</option>
                    <option value="SP">SP</option><option value="SE">SE</option><option value="TO">TO</option>
                  </select>
                </div>
                
                {/* Botão Buscar */}
                <div className="md:col-span-2 flex items-end">
                  <button 
                    onClick={() => executarBusca(searchTerm, searchCity, selectedUF)} 
                    disabled={isLoading}
                    className="w-full bg-blue-600 text-white py-4 rounded-xl font-black uppercase text-sm shadow-lg hover:bg-blue-700 transition-all active:scale-95 disabled:opacity-50 flex items-center justify-center gap-2"
                  >
                    {isLoading ? <Loader2 className="animate-spin" size={20}/> : <Search size={20}/>}
                    {isLoading ? 'Buscando...' : 'Pesquisar'}
                  </button>
                </div>
              </div>
            </div>

            {/* RADARES DE ATALHO */}
            <div className="flex flex-wrap gap-3 px-2">
              <p className="text-xs font-black text-slate-400 uppercase tracking-widest w-full mb-1 flex items-center gap-2">
                <Radar size={16}/> Radares de Atalho / Perfis de Busca:
              </p>
              {radaresAtalho.map(r => (
                <button 
                  key={r.id} 
                  onClick={() => handleSelectRadar(r.id, r.keywords)} 
                  className={`px-5 py-2 rounded-full border-2 text-xs font-black uppercase tracking-wider transition-all ${selectedRadarId === r.id ? 'bg-blue-600 text-white border-blue-500 shadow-lg' : 'bg-white text-slate-500 border-slate-200 hover:border-blue-300 hover:text-blue-600'}`}
                >
                  {r.name}
                </button>
              ))}
            </div>

            {/* CONTADOR DE RESULTADOS */}
            {results.length > 0 && (
              <div className="flex items-center justify-between px-2">
                <p className="text-sm font-bold text-slate-600">
                  <CheckCircle size={16} className="inline mr-2 text-emerald-500"/>
                  <span className="text-2xl font-black text-slate-800">{totalResults}</span> editais encontrados
                </p>
                <p className="text-xs text-slate-400">
                  Perfil: <span className="font-bold text-blue-600">{searchTerm || 'Todos'}</span>
                </p>
              </div>
            )}

            {/* RESULTADOS - LAYOUT GSM COM ALTA DENSIDADE */}
            <div className="space-y-6">
              {isLoading ? (
                <div className="py-20 text-center">
                  <Loader2 className="animate-spin mx-auto text-blue-500 mb-4" size={48}/>
                  <p className="text-slate-400 font-bold uppercase tracking-wider">Buscando editais em todas as fontes...</p>
                  <p className="text-xs text-slate-300 mt-2">PNCP • ComprasNet • BNC • Portais Estaduais</p>
                </div>
              ) : results.length > 0 ? (
                results.map(bid => (
                  <div key={bid.id} className="bg-white rounded-2xl shadow-lg border border-slate-200 overflow-hidden hover:shadow-xl transition-all">
                    
                    {/* HEADER DO CARD - METADADOS CRÍTICOS (UASG, PORTAL, LICITAÇÃO) */}
                    <div className="bg-slate-100 px-6 py-4 border-b border-slate-200">
                      <div className="flex flex-wrap justify-between items-center gap-4">
                        <div className="flex flex-wrap gap-6 text-xs font-bold text-slate-600">
                          <span className="flex items-center gap-2">
                            <Database size={16} className="text-blue-600"/>
                            <span className="text-slate-400">Portal:</span> {bid.portal}
                          </span>
                          <span className="flex items-center gap-2">
                            <Hash size={16} className="text-indigo-600"/>
                            <span className="text-slate-400">Licitação:</span> {bid.licitacao_num}
                          </span>
                          <span className="flex items-center gap-2 bg-blue-100 px-3 py-1 rounded-full">
                            <Building size={16} className="text-blue-700"/>
                            <span className="text-blue-700 font-black">UASG: {bid.uasg}</span>
                          </span>
                          <span className="flex items-center gap-2">
                            <Tag size={16} className="text-emerald-600"/>
                            <span className="text-slate-400">Modalidade:</span> {bid.modalidade}
                          </span>
                        </div>
                        <div className="flex items-center gap-3">
                          <span className={`px-3 py-1 rounded-full text-xs font-black uppercase ${bid.status === 'ATIVA' ? 'bg-emerald-100 text-emerald-700' : 'bg-amber-100 text-amber-700'}`}>
                            {bid.status}
                          </span>
                          <button className="p-2 text-slate-400 hover:text-yellow-500 transition-all">
                            <Star size={20}/>
                          </button>
                        </div>
                      </div>
                    </div>
                    
                    {/* CORPO DO CARD */}
                    <div className="p-6">
                      
                      {/* HIERARQUIA: CIDADE - UF / ÓRGÃO */}
                      <div className="mb-4">
                        <h2 className="text-sm font-black text-blue-600 uppercase tracking-wide flex items-center gap-2">
                          <MapPin size={16}/>
                          {bid.cidade} - {bid.uf} / {bid.orgao}
                        </h2>
                      </div>
                      
                      {/* OBJETO COM HIGHLIGHT */}
                      <h3 className="text-xl font-black text-slate-800 leading-tight mb-6">
                        {highlightText(bid.objeto, searchTerm)}
                      </h3>
                      
                      {/* DATAS E VALORES */}
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
                        <div className="bg-slate-50 p-4 rounded-xl">
                          <p className="text-xs font-bold text-slate-400 uppercase mb-1 flex items-center gap-1">
                            <Calendar size={12}/> Data Publicação
                          </p>
                          <p className="text-sm font-black text-slate-700">{bid.data_publicacao}</p>
                        </div>
                        <div className="bg-red-50 p-4 rounded-xl border border-red-100">
                          <p className="text-xs font-bold text-red-400 uppercase mb-1 flex items-center gap-1">
                            <Clock size={12}/> Prazo Limite
                          </p>
                          <p className="text-sm font-black text-red-600">{bid.data_final !== '-' ? bid.data_final : bid.data_abertura}</p>
                        </div>
                        <div className="bg-slate-50 p-4 rounded-xl">
                          <p className="text-xs font-bold text-slate-400 uppercase mb-1">ID GSM</p>
                          <p className="text-sm font-bold text-slate-600">{bid.id_gsm}</p>
                        </div>
                        <div className="bg-blue-50 p-4 rounded-xl border border-blue-100">
                          <p className="text-xs font-bold text-blue-400 uppercase mb-1 flex items-center gap-1">
                            <DollarSign size={12}/> Valor Estimado
                          </p>
                          <p className="text-lg font-black text-blue-700">{bid.valor_total}</p>
                        </div>
                      </div>
                      
                      {/* VER ITENS - Botão colapsável (carrega do PNCP sob demanda) */}
                      <div className="mb-6">
                        <button
                          data-testid={`ver-itens-btn-${bid.id}`}
                          onClick={async () => {
                            const newState = !expandedItens[bid.id];
                            setExpandedItens(prev => ({...prev, [bid.id]: newState ? 'loading' : false}));
                            if (newState && bid.pncp_cnpj && bid.pncp_ano && bid.pncp_seq && bid.itens.length === 0 && !bid.itens_texto) {
                              try {
                                const res = await axios.get(`${API}/editais/itens/${bid.pncp_cnpj}/${bid.pncp_ano}/${bid.pncp_seq}`);
                                const itensApi = (res.data.itens || []).map((it, idx) => ({
                                  numero: it.numero || String(idx + 1),
                                  descricao: it.descricao || '',
                                  quantidade: it.quantidade || '-',
                                  unidade: it.unidade || 'UN',
                                  valor_total: it.valor_total ? `R$ ${Number(it.valor_total).toLocaleString('pt-BR', {minimumFractionDigits: 2})}` : '-'
                                }));
                                // Atualizar o bid no state
                                setResults(prev => prev.map(b => b.id === bid.id ? {...b, itens: itensApi} : b));
                              } catch (err) { /* fallback */ }
                            }
                            setExpandedItens(prev => ({...prev, [bid.id]: newState}));
                          }}
                          className="flex items-center gap-2 px-4 py-2 bg-indigo-50 text-indigo-700 rounded-lg font-bold text-sm hover:bg-indigo-100 transition-all border border-indigo-200"
                        >
                          <Package size={16}/>
                          {expandedItens[bid.id] ? 'Ocultar Itens' : 'Ver Itens'}
                          <ChevronRight size={14} className={`transition-transform ${expandedItens[bid.id] ? 'rotate-90' : ''}`}/>
                        </button>
                        
                        {expandedItens[bid.id] && (
                          <div className="mt-3 border border-slate-200 rounded-xl overflow-hidden">
                            {expandedItens[bid.id] === 'loading' ? (
                              <div className="p-6 text-center text-slate-400">Carregando itens do PNCP...</div>
                            ) : bid.itens.length > 0 ? (
                              <table className="w-full text-sm">
                                <thead className="bg-slate-100">
                                  <tr className="text-xs font-black text-slate-500 uppercase tracking-wider">
                                    <th className="px-4 py-3 text-left">Item</th>
                                    <th className="px-4 py-3 text-left">Descricao</th>
                                    <th className="px-4 py-3 text-right">Qtd</th>
                                    <th className="px-4 py-3 text-right">Valor</th>
                                  </tr>
                                </thead>
                                <tbody className="divide-y divide-slate-100">
                                  {bid.itens.map((item, idx) => (
                                    <tr key={`${bid.id}-item-${idx}`} className="hover:bg-slate-50">
                                      <td className="px-4 py-3 text-blue-600 font-black">#{item.numero}</td>
                                      <td className="px-4 py-3 font-semibold text-slate-700">{highlightText(item.descricao, searchTerm)}</td>
                                      <td className="px-4 py-3 text-right font-bold">{item.quantidade} {item.unidade}</td>
                                      <td className="px-4 py-3 text-right font-black">{item.valor_total}</td>
                                    </tr>
                                  ))}
                                </tbody>
                              </table>
                            ) : bid.itens_texto ? (
                              <div className="p-4 bg-slate-50 max-h-64 overflow-y-auto">
                                <p className="text-xs font-bold text-slate-400 uppercase mb-2">Itens do Edital:</p>
                                <div className="text-sm text-slate-700 leading-relaxed whitespace-pre-line">
                                  {highlightText(bid.itens_texto, searchTerm)}
                                </div>
                              </div>
                            ) : (
                              <div className="p-4 text-center text-slate-400 text-sm">Nenhum item encontrado para este edital</div>
                            )}
                          </div>
                        )}
                      </div>
                      
                      {/* BOTÃO DOWNLOAD v74.0 - Link Direto (sem .click() programático) */}
                      {getBidDownloadUrl(bid) !== '#' ? (
                        <button
                          data-testid={`download-edital-${bid.id}`}
                          onClick={async (e) => {
                            const btn = e.currentTarget;
                            if (btn.dataset.loading === 'true') return;
                            btn.dataset.loading = 'true';
                            const origHTML = btn.innerHTML;
                            btn.innerHTML = '<svg class="animate-spin h-5 w-5 mr-2" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" fill="none"/><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg> BAIXANDO EDITAL...';
                            btn.style.opacity = '0.7';
                            btn.style.pointerEvents = 'none';
                            try {
                              const link = document.createElement('a');
                              link.href = getBidDownloadUrl(bid);
                              link.download = '';
                              document.body.appendChild(link);
                              link.click();
                              document.body.removeChild(link);
                              await new Promise(r => setTimeout(r, 3000));
                              btn.innerHTML = '<svg class="h-5 w-5 mr-2" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3"><path d="M5 13l4 4L19 7"/></svg> DOWNLOAD INICIADO!';
                              btn.style.opacity = '1';
                              btn.className = btn.className.replace('bg-emerald-600', 'bg-green-500');
                              await new Promise(r => setTimeout(r, 2000));
                            } catch(err) {}
                            btn.innerHTML = origHTML;
                            btn.style.opacity = '1';
                            btn.style.pointerEvents = 'auto';
                            btn.className = btn.className.replace('bg-green-500', 'bg-emerald-600');
                            btn.dataset.loading = 'false';
                          }}
                          className="w-full flex items-center justify-center gap-3 bg-emerald-600 text-white py-4 rounded-xl font-black text-sm hover:bg-emerald-700 transition-all shadow-lg active:scale-95 cursor-pointer border-0"
                        >
                          <Download size={20}/> 
                          BAIXAR EDITAL OFICIAL (PDF/ZIP)
                        </button>
                      ) : (
                        <div className="w-full flex items-center justify-center gap-3 bg-slate-400 text-white py-4 rounded-xl font-black text-sm cursor-not-allowed">
                          <Download size={20}/> 
                          EDITAL INDISPONÍVEL
                        </div>
                      )}
                    </div>
                  </div>
                ))
              ) : (
                <div className="py-20 text-center text-slate-300 border-2 border-dashed border-slate-200 rounded-3xl">
                  <Search size={48} className="mx-auto mb-4 opacity-50"/>
                  <p className="font-black uppercase tracking-wider text-sm">Digite um termo e clique em Pesquisar</p>
                  <p className="text-xs mt-2">Use os filtros: Medicamento, Município ou Estado</p>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* ========== ABA MINHAS LISTAS v53.0 - EDITÁVEL ========== */}
        <div id="tab-container-lists" style={{ display: activeTab === 'lists' ? 'block' : 'none' }}>
          <div className="space-y-8">
            <div className="flex justify-between items-center">
              <h2 className="text-3xl font-black text-slate-800 uppercase tracking-tight">Minhas Listas / Atalhos</h2>
              <button 
                onClick={() => {
                  const novaLista = {
                    id: `l${Date.now()}`,
                    nome: 'Nova Lista',
                    medicamentos: []
                  };
                  axios.post(`${API}/listas`, novaLista).then(res => {
                    setMinhasListas(prev => [...prev, { id: novaLista.id, name: novaLista.nome, keywords: '' }]);
                  }).catch(err => alert('Erro ao criar lista'));
                }}
                className="bg-indigo-600 text-white px-8 py-4 rounded-xl font-black text-sm uppercase flex items-center gap-2 shadow-lg hover:bg-indigo-700"
              >
                <Plus size={20}/> Nova Lista
              </button>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {minhasListas.map(list => (
                <div key={`lista-${list.id}`} className="bg-white p-8 rounded-2xl shadow-lg border border-slate-200 relative overflow-hidden group" data-testid={`lista-${list.id}`}>
                  <div className="absolute top-0 left-0 w-2 h-full bg-indigo-500 group-hover:w-3 transition-all"></div>
                  <div className="pl-4 space-y-4">
                    <input 
                      className="text-2xl font-black text-slate-800 uppercase bg-transparent outline-none w-full focus:bg-slate-50 px-2 py-1 rounded"
                      defaultValue={list.name}
                      onChange={(e) => {
                        const idx = minhasListas.findIndex(l => l.id === list.id);
                        if (idx >= 0) {
                          const updated = [...minhasListas];
                          updated[idx] = { ...updated[idx], name: e.target.value };
                          setMinhasListas(updated);
                        }
                      }}
                    />
                    <textarea 
                      className="w-full p-3 bg-slate-50 border border-slate-200 rounded-xl font-medium text-slate-600 outline-none focus:border-indigo-400 resize-none"
                      rows="2"
                      defaultValue={list.keywords}
                      placeholder="Termos separados por vírgula: insulina, glicose, canabidiol"
                      onChange={(e) => {
                        const idx = minhasListas.findIndex(l => l.id === list.id);
                        if (idx >= 0) {
                          const updated = [...minhasListas];
                          updated[idx] = { ...updated[idx], keywords: e.target.value };
                          setMinhasListas(updated);
                        }
                      }}
                    />
                    <div className="flex gap-3">
                      <button 
                        onClick={() => {
                          const listaData = minhasListas.find(l => l.id === list.id);
                          if (!listaData) return;
                          axios.put(`${API}/listas/${list.id}`, {
                            nome: listaData.name,
                            medicamentos: listaData.keywords.split(',').map(t => t.trim()).filter(t => t)
                          }).then(() => {
                            alert('✅ Lista salva com sucesso!');
                          }).catch(err => {
                            console.error(err);
                            alert('❌ Erro ao salvar lista');
                          });
                        }}
                        className="flex-1 bg-slate-800 text-white py-3 rounded-xl font-bold text-sm uppercase hover:bg-indigo-600 transition-all flex items-center justify-center gap-2"
                      >
                        <CheckCircle size={16}/> Salvar
                      </button>
                      <button 
                        onClick={() => { handleSelectRadar(list.id, list.keywords); setActiveTab('search'); }} 
                        className="flex-1 bg-indigo-600 text-white py-3 rounded-xl font-bold text-sm uppercase hover:bg-indigo-700 transition-all flex items-center justify-center gap-2"
                      >
                        <Search size={16}/> Pesquisar
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* ========== ABA RADARES ========== */}
        <div id="tab-container-radar" style={{ display: activeTab === 'radar' ? 'block' : 'none' }}>
          <div className="space-y-8">
            <div className="flex justify-between items-center">
              <h2 className="text-3xl font-black text-slate-800 uppercase tracking-tight">Gestão de Radares (E-mail)</h2>
              <button className="bg-emerald-600 text-white px-8 py-4 rounded-xl font-black text-sm uppercase flex items-center gap-2 shadow-lg hover:bg-emerald-700" onClick={() => {
                const novoRadar = {
                  id: `r${Date.now()}`,
                  nome: 'Novo Radar',
                  termos: '',
                  email: '',
                  frequencia: '24h'
                };
                axios.post(`${API}/radares`, novoRadar).then(res => {
                  setMeusRadares(prev => [...prev, { id: novoRadar.id, name: novoRadar.nome, terms: novoRadar.termos, email: novoRadar.email, freq: novoRadar.frequencia }]);
                }).catch(err => alert('Erro ao criar radar'));
              }}>
                <Plus size={20}/> Novo Radar
              </button>
            </div>
            <div className="space-y-6">
              {meusRadares.map(radar => (
                <div key={`radar-${radar.id}`} className="bg-white p-8 rounded-2xl shadow-lg border border-slate-200 relative overflow-hidden" data-testid={`radar-${radar.id}`}>
                  <div className="absolute top-0 left-0 w-2 h-full bg-emerald-500"></div>
                  <div className="pl-4 grid md:grid-cols-2 gap-8">
                    <div className="space-y-4">
                      <input 
                        className="text-2xl font-black text-slate-800 outline-none w-full bg-transparent" 
                        defaultValue={radar.name}
                        data-radar-id={radar.id}
                        data-field="nome"
                        onChange={(e) => {
                          const idx = meusRadares.findIndex(r => r.id === radar.id);
                          if (idx >= 0) {
                            const updated = [...meusRadares];
                            updated[idx] = { ...updated[idx], name: e.target.value };
                            setMeusRadares(updated);
                          }
                        }}
                      />
                      <textarea 
                        className="w-full p-4 bg-slate-50 border-2 border-slate-100 rounded-xl h-32 font-medium outline-none focus:border-emerald-400" 
                        defaultValue={radar.terms} 
                        placeholder="Termos de busca..."
                        onChange={(e) => {
                          const idx = meusRadares.findIndex(r => r.id === radar.id);
                          if (idx >= 0) {
                            const updated = [...meusRadares];
                            updated[idx] = { ...updated[idx], terms: e.target.value };
                            setMeusRadares(updated);
                          }
                        }}
                      />
                    </div>
                    <div className="space-y-4">
                      <div className="bg-blue-50 p-4 rounded-xl border border-blue-100">
                        <label className="text-xs font-black text-blue-500 uppercase mb-2 block flex items-center gap-2">
                          <Mail size={14}/> E-mail para Notificações
                        </label>
                        <input 
                          className="w-full bg-transparent font-bold text-blue-800 outline-none text-lg" 
                          defaultValue={radar.email}
                          onChange={(e) => {
                            const idx = meusRadares.findIndex(r => r.id === radar.id);
                            if (idx >= 0) {
                              const updated = [...meusRadares];
                              updated[idx] = { ...updated[idx], email: e.target.value };
                              setMeusRadares(updated);
                            }
                          }}
                        />
                      </div>
                      <div className="bg-slate-50 p-4 rounded-xl border border-slate-100 flex justify-between items-center">
                        <span className="flex items-center gap-2 text-sm font-bold text-slate-500">
                          <Clock size={16} className="text-emerald-500"/> Frequência:
                        </span>
                        <select 
                          className="bg-transparent font-black text-emerald-700 outline-none" 
                          defaultValue={radar.freq}
                          onChange={(e) => {
                            const idx = meusRadares.findIndex(r => r.id === radar.id);
                            if (idx >= 0) {
                              const updated = [...meusRadares];
                              updated[idx] = { ...updated[idx], freq: e.target.value };
                              setMeusRadares(updated);
                            }
                          }}
                        >
                          <option value="8h">8 em 8 horas</option>
                          <option value="12h">12 em 12 horas</option>
                          <option value="24h">Diário (24h)</option>
                        </select>
                      </div>
                      <button 
                        className="w-full bg-slate-900 text-white py-4 rounded-xl font-black uppercase text-sm hover:bg-emerald-600 transition-all"
                        onClick={() => {
                          const radarData = meusRadares.find(r => r.id === radar.id);
                          if (!radarData) return;
                          axios.put(`${API}/radares/${radar.id}`, {
                            nome: radarData.name,
                            termos: radarData.terms,
                            email: radarData.email,
                            frequencia: radarData.freq
                          }).then(() => {
                            alert('✅ Radar salvo com sucesso!');
                          }).catch(err => {
                            console.error(err);
                            alert('❌ Erro ao salvar radar');
                          });
                        }}
                      >
                        Salvar Radar
                      </button>
                      <button 
                        data-testid={`radar-pesquisar-${radar.id}`}
                        className="w-full bg-indigo-600 text-white py-4 rounded-xl font-black uppercase text-sm hover:bg-indigo-700 transition-all flex items-center justify-center gap-2"
                        onClick={() => {
                          if (radar.terms) {
                            handleSelectRadar(radar.id, radar.terms);
                            setActiveTab('search');
                          } else {
                            alert('Cadastre os termos de busca antes de pesquisar');
                          }
                        }}
                      >
                        <Search size={16}/> Pesquisar Editais
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* ========== ABA DAMA IA v65.0 - FLUXO SIMPLIFICADO ========== */}
        <div id="tab-container-dama" style={{ display: activeTab === 'dama' ? 'block' : 'none' }}>
          <div className="space-y-8">
            
            {/* Modal de Cadastro de Empresas */}
            {showEmpresaModal && (
              <div className="fixed inset-0 bg-black/70 z-50 flex items-center justify-center p-4">
                <div className="bg-white rounded-3xl shadow-2xl w-full max-w-2xl max-h-[90vh] overflow-auto">
                  <div className="p-8 space-y-6">
                    <div className="flex justify-between items-center">
                      <h2 className="text-2xl font-black text-slate-800 uppercase flex items-center gap-3">
                        <Building size={28} className="text-purple-600"/> 
                        {editingCompanyId ? 'Editar Empresa' : 'Cadastrar Empresa'}
                      </h2>
                      <button onClick={() => { setShowEmpresaModal(false); setEditingCompanyId(null); setEditCompanyForm({}); }} className="text-slate-400 hover:text-slate-600">
                        <X size={28}/>
                      </button>
                    </div>
                    
                    <div className="grid grid-cols-2 gap-4">
                      <div className="col-span-2">
                        <label className="text-xs font-bold text-slate-500 uppercase">Razão Social *</label>
                        <input 
                          type="text" 
                          value={editCompanyForm.name || ''} 
                          onChange={(e) => setEditCompanyForm({...editCompanyForm, name: e.target.value})}
                          className="w-full py-3 px-4 border-2 rounded-xl focus:border-purple-500 outline-none"
                          placeholder="Nome da empresa"
                        />
                      </div>
                      <div>
                        <label className="text-xs font-bold text-slate-500 uppercase">CNPJ *</label>
                        <input 
                          type="text" 
                          value={editCompanyForm.cnpj || ''} 
                          onChange={(e) => setEditCompanyForm({...editCompanyForm, cnpj: e.target.value})}
                          className="w-full py-3 px-4 border-2 rounded-xl focus:border-purple-500 outline-none"
                          placeholder="00.000.000/0000-00"
                        />
                      </div>
                      <div>
                        <label className="text-xs font-bold text-slate-500 uppercase">Inscrição Estadual</label>
                        <input 
                          type="text" 
                          value={editCompanyForm.ie || ''} 
                          onChange={(e) => setEditCompanyForm({...editCompanyForm, ie: e.target.value})}
                          className="w-full py-3 px-4 border-2 rounded-xl focus:border-purple-500 outline-none"
                          placeholder="Inscrição Estadual"
                        />
                      </div>
                      <div className="col-span-2">
                        <label className="text-xs font-bold text-slate-500 uppercase">Endereço Completo</label>
                        <input 
                          type="text" 
                          value={editCompanyForm.address || ''} 
                          onChange={(e) => setEditCompanyForm({...editCompanyForm, address: e.target.value})}
                          className="w-full py-3 px-4 border-2 rounded-xl focus:border-purple-500 outline-none"
                          placeholder="Rua, número, bairro, cidade - UF"
                        />
                      </div>
                      <div>
                        <label className="text-xs font-bold text-slate-500 uppercase">Telefone</label>
                        <input 
                          type="text" 
                          value={editCompanyForm.phone || ''} 
                          onChange={(e) => setEditCompanyForm({...editCompanyForm, phone: e.target.value})}
                          className="w-full py-3 px-4 border-2 rounded-xl focus:border-purple-500 outline-none"
                          placeholder="(00) 0000-0000"
                        />
                      </div>
                      <div>
                        <label className="text-xs font-bold text-slate-500 uppercase">WhatsApp</label>
                        <input 
                          type="text" 
                          value={editCompanyForm.whatsapp || ''} 
                          onChange={(e) => setEditCompanyForm({...editCompanyForm, whatsapp: e.target.value})}
                          className="w-full py-3 px-4 border-2 rounded-xl focus:border-purple-500 outline-none"
                          placeholder="(00) 00000-0000"
                        />
                      </div>
                      <div className="col-span-2">
                        <label className="text-xs font-bold text-slate-500 uppercase">E-mail</label>
                        <input 
                          type="email" 
                          value={editCompanyForm.email || ''} 
                          onChange={(e) => setEditCompanyForm({...editCompanyForm, email: e.target.value})}
                          className="w-full py-3 px-4 border-2 rounded-xl focus:border-purple-500 outline-none"
                          placeholder="contato@empresa.com.br"
                        />
                      </div>
                      
                      {/* Upload do Papel Timbrado */}
                      <div className="col-span-2 bg-purple-50 p-6 rounded-2xl border-2 border-purple-200">
                        <label className="text-sm font-black text-purple-700 uppercase flex items-center gap-2 mb-3">
                          <FileText size={18}/> Papel Timbrado Oficial (.docx) *
                        </label>
                        <p className="text-xs text-purple-600 mb-4">
                          O arquivo deve conter a tag <code className="bg-purple-200 px-2 py-1 rounded">{'{{TEXTO_DAMA}}'}</code> onde a proposta será inserida.
                        </p>
                        
                        {/* Se tem timbrado, mostrar com opção de excluir */}
                        {(editCompanyForm.timbrado || editCompanyForm.timbradoNome) ? (
                          <div className="bg-white p-4 rounded-xl border-2 border-emerald-300 flex items-center justify-between">
                            <div className="flex items-center gap-3">
                              <CheckCircle size={24} className="text-emerald-600"/>
                              <div>
                                <p className="font-bold text-emerald-700">
                                  {editCompanyForm.timbrado?.name || editCompanyForm.timbradoNome}
                                </p>
                                <p className="text-xs text-slate-500">Timbrado cadastrado</p>
                              </div>
                            </div>
                            <button
                              type="button"
                              onClick={() => {
                                setEditCompanyForm({...editCompanyForm, timbrado: null, timbradoNome: '', timbradoRemovido: true});
                              }}
                              className="bg-red-100 text-red-600 px-4 py-2 rounded-lg font-bold text-sm hover:bg-red-200 flex items-center gap-2"
                            >
                              <Trash2 size={16}/> Excluir
                            </button>
                          </div>
                        ) : (
                          <label className="border-2 border-dashed border-purple-300 bg-white p-6 rounded-xl text-center cursor-pointer hover:bg-purple-100 transition-all block">
                            <input 
                              type="file" 
                              accept=".docx" 
                              className="hidden" 
                              onChange={(e) => setEditCompanyForm({...editCompanyForm, timbrado: e.target.files?.[0], timbradoNome: e.target.files?.[0]?.name, timbradoRemovido: false})}
                            />
                            <Upload size={32} className="mx-auto text-purple-400 mb-2"/>
                            <p className="text-slate-500">Clique para selecionar o .docx</p>
                          </label>
                        )}
                      </div>
                    </div>
                    
                    <div className="flex gap-4 pt-4">
                      <button 
                        onClick={async () => {
                          await saveCompany();
                          setShowEmpresaModal(false);
                        }}
                        disabled={!editCompanyForm.name || !editCompanyForm.cnpj}
                        className="flex-1 bg-purple-600 text-white py-4 rounded-xl font-black uppercase hover:bg-purple-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                      >
                        <CheckCircle size={20}/> Salvar Empresa
                      </button>
                      <button 
                        onClick={() => { setShowEmpresaModal(false); setEditingCompanyId(null); setEditCompanyForm({}); }}
                        className="px-8 bg-slate-200 text-slate-600 py-4 rounded-xl font-bold uppercase hover:bg-slate-300"
                      >
                        Cancelar
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            )}
            
            {damaStep === 'upload' && (
              <div className="grid lg:grid-cols-2 gap-8">
                <div className="bg-white p-10 rounded-3xl shadow-xl border border-slate-200 space-y-6">
                  <h2 className="text-2xl font-black text-slate-800 uppercase flex items-center gap-3">
                    <Zap size={28} className="text-purple-600"/> DAMA IA v73.1 - Motor de Propostas
                  </h2>
                  
                  {/* PASSO 1: Gerenciar Empresas */}
                  <div className="space-y-3">
                    <div className="flex justify-between items-center">
                      <label className="text-sm font-black text-slate-500 uppercase flex items-center gap-2">
                        <Building size={16}/> 1. Empresa Proponente
                      </label>
                      <button 
                        onClick={() => { 
                          setShowEmpresaModal(true); 
                          setEditingCompanyId(null);
                          setEditCompanyForm({ id: `c${Date.now()}` });
                        }}
                        className="text-xs bg-purple-100 text-purple-700 px-3 py-2 rounded-lg font-bold hover:bg-purple-200 flex items-center gap-1"
                      >
                        <Plus size={14}/> Nova Empresa
                      </button>
                    </div>
                    
                    {/* Lista de empresas cadastradas */}
                    <div className="space-y-2 max-h-48 overflow-auto">
                      {companies.filter(c => c.name).length === 0 ? (
                        <div className="bg-orange-50 p-4 rounded-xl text-orange-700 text-sm">
                          <AlertTriangle size={16} className="inline mr-2"/>
                          Nenhuma empresa cadastrada. Clique em &quot;Nova Empresa&quot; para começar.
                        </div>
                      ) : (
                        companies.filter(c => c.name).map(c => (
                          <div 
                            key={`emp-list-${c.id}`}
                            className={`p-4 rounded-xl border-2 cursor-pointer transition-all ${damaEmpresa === c.id ? 'border-purple-500 bg-purple-50' : 'border-slate-200 hover:border-slate-300'}`}
                            onClick={() => setDamaEmpresa(c.id)}
                          >
                            <div className="flex justify-between items-start">
                              <div className="flex-grow">
                                <div className="flex items-center gap-2">
                                  <input 
                                    type="radio" 
                                    name="empresa" 
                                    checked={damaEmpresa === c.id}
                                    onChange={() => setDamaEmpresa(c.id)}
                                    className="accent-purple-600"
                                  />
                                  <p className="font-bold text-slate-800">{c.name}</p>
                                </div>
                                <p className="text-xs text-slate-500 ml-5">{c.cnpj}</p>
                                {c.timbradoNome ? (
                                  <p className="text-xs text-emerald-600 ml-5 flex items-center gap-1 mt-1">
                                    <CheckCircle size={12}/> Timbrado: {c.timbradoNome}
                                  </p>
                                ) : (
                                  <p className="text-xs text-orange-500 ml-5 flex items-center gap-1 mt-1">
                                    <AlertTriangle size={12}/> Sem timbrado
                                  </p>
                                )}
                              </div>
                              <button 
                                onClick={(e) => { 
                                  e.stopPropagation();
                                  setEditingCompanyId(c.id);
                                  setEditCompanyForm({ ...c });
                                  setShowEmpresaModal(true);
                                }}
                                className="text-slate-400 hover:text-purple-600 p-2"
                              >
                                <Edit2 size={16}/>
                              </button>
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                  
                  {/* PASSO 2: Moeda */}
                  <div className="space-y-3">
                    <label className="text-sm font-black text-slate-500 uppercase flex items-center gap-2">
                      <DollarSign size={16}/> 2. Moeda da Proposta
                    </label>
                    <select 
                      value={damaMoeda}
                      onChange={(e) => setDamaMoeda(e.target.value)}
                      className="w-full py-4 px-4 bg-slate-50 border-2 border-slate-200 rounded-xl font-semibold text-base focus:border-purple-500 outline-none"
                    >
                      <option value="BRL">🇧🇷 R$ Real (BRL)</option>
                      <option value="USD">🇺🇸 $ Dólar (USD)</option>
                    </select>
                  </div>
                  
                  {/* PASSO 3: Upload PDF do Edital */}
                  <div className="space-y-3">
                    <label className="text-sm font-black text-slate-500 uppercase flex items-center gap-2">
                      <FileArchive size={16}/> 3. PDF(s) do Edital Oficial
                    </label>
                    <label className="border-3 border-dashed border-indigo-200 bg-indigo-50/50 p-6 rounded-2xl text-center cursor-pointer hover:bg-indigo-100 transition-all block">
                      <input 
                        type="file" 
                        accept=".pdf" 
                        multiple
                        className="hidden" 
                        onChange={(e) => {
                          const files = Array.from(e.target.files || []);
                          setEditalFiles(prev => [...prev, ...files]);
                        }} 
                      />
                      <Upload size={32} className="mx-auto text-indigo-400 mb-2"/>
                      <p className="font-bold text-slate-600">
                        {editalFiles.length > 0 
                          ? `${editalFiles.length} arquivo(s) selecionado(s)` 
                          : 'Clique para selecionar PDF(s)'}
                      </p>
                    </label>
                    
                    {/* Lista de arquivos + Visualizar */}
                    {editalFiles.length > 0 && (
                      <div className="space-y-3">
                        <div className="space-y-2 max-h-24 overflow-auto">
                          {editalFiles.map((file, idx) => (
                            <div key={`pdf-${idx}-${file.name}-${file.size}`} className="flex items-center justify-between bg-white p-2 rounded-lg border">
                              <span className="text-sm text-slate-700 truncate flex-1">{file.name}</span>
                              <button 
                                type="button"
                                onClick={() => setEditalFiles(prev => prev.filter((_, i) => i !== idx))}
                                className="text-red-500 hover:text-red-700 ml-2"
                              >
                                <X size={16}/>
                              </button>
                            </div>
                          ))}
                        </div>
                        <button
                          type="button"
                          onClick={visualizarEdital}
                          className="w-full bg-blue-100 text-blue-700 py-3 rounded-xl font-bold text-sm uppercase flex items-center justify-center gap-2 hover:bg-blue-200"
                        >
                          <Eye size={18}/> Visualizar Edital Subido
                        </button>
                      </div>
                    )}
                  </div>
                  
                  {/* PASSO 4: Palavra-Chave para Extração */}
                  <div className="space-y-3">
                    <label className="text-sm font-black text-slate-500 uppercase flex items-center gap-2">
                      <Search size={16}/> 4. Palavra(s)-Chave para Filtrar Itens
                    </label>
                    <p className="text-xs text-slate-400">Separe múltiplos termos por vírgula. A IA vai buscar itens que contenham qualquer um dos termos.</p>
                    <div className="flex gap-2">
                      <input 
                        type="text"
                        value={damaPalavraChave}
                        onChange={(e) => setDamaPalavraChave(e.target.value)}
                        className="flex-grow py-4 px-4 bg-slate-50 border-2 border-slate-200 rounded-xl font-bold text-lg focus:border-purple-500 outline-none"
                        placeholder="Ex: Canabidiol, Insulina, Prolia"
                      />
                      <button
                        type="button"
                        onClick={extrairItensPorPalavraChave}
                        disabled={!editalFiles.length || !damaPalavraChave.trim() || damaExtraindo}
                        className="bg-indigo-600 text-white px-6 py-4 rounded-xl font-bold uppercase flex items-center gap-2 hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed"
                      >
                        {damaExtraindo ? (
                          <><Loader2 className="animate-spin" size={20}/> Extraindo...</>
                        ) : (
                          <><Radar size={20}/> Extrair Itens</>
                        )}
                      </button>
                    </div>
                  </div>
                  
                  {/* GRID DE ITENS EXTRAÍDOS */}
                  {damaItensGrid.length > 0 && (
                    <div className="space-y-3">
                      <label className="text-sm font-black text-emerald-600 uppercase flex items-center gap-2">
                        <CheckCircle size={16}/> {damaItensGrid.length} Itens Encontrados - Preencha os valores
                      </label>
                      <div className="border-2 border-emerald-200 rounded-xl overflow-hidden">
                        <table className="w-full text-sm">
                          <thead className="bg-emerald-50">
                            <tr>
                              <th className="px-3 py-2 text-left font-bold text-slate-600">✓</th>
                              <th className="px-3 py-2 text-left font-bold text-slate-600"># Item</th>
                              <th className="px-3 py-2 text-left font-bold text-slate-600">Descrição</th>
                              <th className="px-3 py-2 text-left font-bold text-slate-600">Valor ({damaMoeda === 'BRL' ? 'R$' : '$'})</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-slate-100">
                            {damaItensGrid.map((item) => (
                              <tr key={item.id} className={`hover:bg-slate-50 ${item.selecionado && item.valorRaw ? 'bg-emerald-50' : ''}`}>
                                <td className="px-3 py-2">
                                  <input 
                                    type="checkbox"
                                    checked={item.selecionado}
                                    onChange={(e) => setDamaItensGrid(prev => 
                                      prev.map(i => i.id === item.id ? {...i, selecionado: e.target.checked} : i)
                                    )}
                                    className="accent-emerald-600 w-5 h-5"
                                  />
                                </td>
                                <td className="px-3 py-2 font-bold text-slate-800">{item.numero}</td>
                                <td className="px-3 py-2 text-slate-600 max-w-xs truncate" title={item.descricao}>{item.descricao}</td>
                                <td className="px-3 py-2">
                                  <div className="flex items-center gap-1">
                                    <span className="text-xs font-bold text-purple-600">{damaMoeda === 'BRL' ? 'R$' : '$'}</span>
                                    <input 
                                      type="text"
                                      value={item.valor}
                                      onChange={(e) => handleValorChange(e, item.id)}
                                      className={`w-28 py-2 px-3 border-2 rounded-lg font-bold outline-none ${item.valorRaw ? 'bg-emerald-50 border-emerald-300' : 'bg-slate-50 border-slate-200'} focus:border-emerald-500`}
                                      placeholder={damaMoeda === 'BRL' ? '100,00' : '100.00'}
                                    />
                                  </div>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                      <p className="text-xs text-slate-500 text-center">
                        💡 Preencha o valor dos itens que deseja participar e clique em GERAR KIT
                      </p>
                    </div>
                  )}
                  
                  {/* FALLBACK: Item Manual (quando não usa extração) */}
                  {damaItensGrid.length === 0 && (
                    <div className="space-y-3 bg-slate-50 p-4 rounded-xl">
                      <label className="text-sm font-black text-slate-500 uppercase flex items-center gap-2">
                        <Hash size={16}/> Ou Digite Manualmente
                      </label>
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <label className="text-xs text-slate-400 font-bold">Nº do Item</label>
                          <input 
                            type="text"
                            value={damaItemNumero}
                            onChange={(e) => setDamaItemNumero(e.target.value)}
                            className="w-full py-3 px-4 bg-white border-2 border-slate-200 rounded-xl font-bold focus:border-purple-500 outline-none"
                            placeholder="Ex: 1, 2, 15..."
                          />
                        </div>
                        <div>
                          <label className="text-xs text-slate-400 font-bold">Valor Unitário</label>
                          <div className="relative">
                            <span className="absolute left-3 top-1/2 -translate-y-1/2 font-black text-purple-600 bg-purple-100 px-2 py-1 rounded text-sm">
                              {damaMoeda === 'BRL' ? 'R$' : '$'}
                            </span>
                            <input 
                              type="text"
                              value={damaItemValor}
                              onChange={(e) => handleValorChange(e)}
                              className="w-full py-3 pl-14 pr-4 bg-white border-2 border-slate-200 rounded-xl font-bold focus:border-purple-500 outline-none"
                              placeholder={damaMoeda === 'BRL' ? '100,00' : '100.00'}
                            />
                          </div>
                        </div>
                      </div>
                    </div>
                  )}
                  
                  {/* Botão Gerar Kit v73.0 */}
                  <button 
                    onClick={() => {
                      console.log('🔍 [DEBUG] Estado ao clicar GERAR:', {
                        editalFiles: editalFiles.length,
                        empresa: damaEmpresa,
                        timbrado: companies.find(c => c.id === damaEmpresa)?.timbradoNome,
                        gridLength: damaItensGrid.length,
                        itensProntos: damaItensGrid.filter(i => i.selecionado && i.valorRaw).length,
                        gridItens: damaItensGrid.map(i => ({ id: i.id, sel: i.selecionado, valor: i.valor, valorRaw: i.valorRaw })),
                        itemManual: { numero: damaItemNumero, valorRaw: damaItemValorRaw }
                      });
                      processarDAMASimplificado();
                    }} 
                    disabled={
                      editalFiles.length === 0 || 
                      !companies.find(c => c.id === damaEmpresa)?.timbradoNome || 
                      damaProcessing ||
                      (damaItensGrid.length === 0 && (!damaItemNumero || !damaItemValorRaw)) ||
                      (damaItensGrid.length > 0 && damaItensGrid.filter(i => i.selecionado && i.valorRaw).length === 0)
                    }
                    className="w-full bg-gradient-to-r from-purple-600 to-indigo-600 text-white py-5 rounded-2xl font-black uppercase text-lg shadow-xl hover:from-purple-700 hover:to-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-3"
                  >
                    {damaProcessing ? (
                      <><Loader2 className="animate-spin" size={24}/> GERANDO PROPOSTA...</>
                    ) : (
                      <><Zap size={24}/> GERAR KIT LICITAÇÃO</>
                    )}
                  </button>
                  
                  {/* v73.0: Status info */}
                  {damaItensGrid.length > 0 && (
                    <div className={`text-sm text-center p-2 rounded-lg ${damaItensGrid.filter(i => i.selecionado && i.valorRaw).length > 0 ? 'bg-emerald-100 text-emerald-700' : 'bg-orange-100 text-orange-700'}`}>
                      {damaItensGrid.filter(i => i.selecionado && i.valorRaw).length > 0 
                        ? `✅ ${damaItensGrid.filter(i => i.selecionado && i.valorRaw).length} item(ns) pronto(s) para gerar`
                        : '⚠️ Preencha o valor de pelo menos um item selecionado'
                      }
                    </div>
                  )}
                  
                  {/* Alerta se falta algo */}
                  {(!companies.find(c => c.id === damaEmpresa)?.timbradoNome) && companies.filter(c => c.name).length > 0 && (
                    <p className="text-sm text-orange-600 text-center">
                      ⚠️ A empresa selecionada não tem timbrado. Clique em editar para adicionar.
                    </p>
                  )}
                  
                  {damaProcessing && (
                    <div className="text-center text-sm text-slate-500">
                      <p>Etapas: Análise IA → Geração de Proposta → Injeção no Timbrado → ZIP</p>
                      <p className="text-purple-600 font-bold mt-1">Aguarde, isto pode levar até 2 minutos...</p>
                    </div>
                  )}
                </div>
                
                {/* Painel Direito - Instruções v73.0 */}
                <div className="bg-gradient-to-br from-slate-800 to-slate-900 p-8 rounded-3xl shadow-xl text-white space-y-6">
                  <h3 className="text-sm font-black text-purple-400 uppercase tracking-widest mb-4">Motor de Inteligência v73.1</h3>
                  <div className="space-y-4">
                    <div className="flex items-start gap-3">
                      <div className="w-8 h-8 bg-purple-600 rounded-full flex items-center justify-center text-sm font-black">1</div>
                      <div>
                        <p className="font-bold">Cadastre suas empresas</p>
                        <p className="text-sm text-slate-400">Com papel timbrado (.docx) contendo {'{{TEXTO_DAMA}}'}</p>
                      </div>
                    </div>
                    <div className="flex items-start gap-3">
                      <div className="w-8 h-8 bg-purple-600 rounded-full flex items-center justify-center text-sm font-black">2</div>
                      <div>
                        <p className="font-bold">Suba o PDF do edital</p>
                        <p className="text-sm text-slate-400">Use o botão &quot;Visualizar&quot; para conferir</p>
                      </div>
                    </div>
                    <div className="flex items-start gap-3">
                      <div className="w-8 h-8 bg-indigo-600 rounded-full flex items-center justify-center text-sm font-black">3</div>
                      <div>
                        <p className="font-bold text-indigo-300">Digite a Palavra-Chave</p>
                        <p className="text-sm text-slate-400">Ex: &quot;Canabidiol&quot; - A IA filtra os itens</p>
                      </div>
                    </div>
                    <div className="flex items-start gap-3">
                      <div className="w-8 h-8 bg-purple-600 rounded-full flex items-center justify-center text-sm font-black">4</div>
                      <div>
                        <p className="font-bold">Preencha os valores</p>
                        <p className="text-sm text-slate-400">No grid de itens encontrados pela IA</p>
                      </div>
                    </div>
                    <div className="flex items-start gap-3">
                      <div className="w-8 h-8 bg-emerald-600 rounded-full flex items-center justify-center text-sm font-black">✓</div>
                      <div>
                        <p className="font-bold text-emerald-400">Kit completo gerado!</p>
                        <p className="text-sm text-slate-400">Proposta + declarações injetadas no timbrado</p>
                      </div>
                    </div>
                  </div>
                  
                  {/* Stats */}
                  <div className="mt-8 pt-6 border-t border-slate-700">
                    <p className="text-xs text-slate-500 uppercase font-bold mb-3">Documentos Gerados</p>
                    <div className="grid grid-cols-2 gap-4 text-center">
                      <div className="bg-slate-700/50 p-3 rounded-xl">
                        <p className="text-2xl font-black text-purple-400">1</p>
                        <p className="text-xs text-slate-400">Proposta Comercial</p>
                      </div>
                      <div className="bg-slate-700/50 p-3 rounded-xl">
                        <p className="text-2xl font-black text-emerald-400">3</p>
                        <p className="text-xs text-slate-400">Declarações</p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            )}
            
            {damaStep === 'success' && (
              <div id="dama-success-screen" className="bg-white p-16 rounded-3xl shadow-xl border-4 border-emerald-200 text-center space-y-8">
                <div className="text-emerald-500">
                  <CheckCircle size={100} className="mx-auto"/>
                </div>
                <h3 className="text-4xl font-black text-slate-800 uppercase">Kit Licitação Pronto!</h3>
                
                {damaStats && (
                  <div className="bg-slate-50 p-6 rounded-2xl text-left max-w-md mx-auto">
                    <p className="text-sm text-slate-600"><strong>Arquivo(s):</strong> {damaStats.numero_processo}</p>
                    <p className="text-sm text-slate-600"><strong>Itens:</strong> {damaStats.itens_processados}</p>
                    <p className="text-sm text-slate-600"><strong>Empresa:</strong> {damaStats.empresa}</p>
                    {damaStats.valor_total && (
                      <p className="text-sm text-slate-600"><strong>Valor Total:</strong> {damaStats.valor_total}</p>
                    )}
                    <p className="text-sm text-slate-600"><strong>Moeda:</strong> {damaStats.moeda}</p>
                    {damaStats.palavraChave && damaStats.palavraChave !== '-' && (
                      <p className="text-sm text-slate-600"><strong>Filtro:</strong> {damaStats.palavraChave}</p>
                    )}
                  </div>
                )}
                
                {/* v73.1: DOWNLOAD SIMPLIFICADO - Link puro sem animações */}
                <div className="space-y-6">
                  {damaZipBlob && (
                    <a 
                      href={damaZipBlob}
                      download={damaStats?.zipFilename || 'kit_licitacao.zip'}
                      data-testid="download-zip-btn"
                      className="inline-block bg-emerald-600 text-white px-16 py-6 rounded-2xl font-black text-xl uppercase shadow-xl hover:bg-emerald-700"
                    >
                      📥 BAIXAR KIT .ZIP
                    </a>
                  )}
                  
                  {!damaZipBlob && (
                    <div className="bg-red-100 text-red-700 px-8 py-4 rounded-xl font-bold">
                      ZIP não disponível. Tente gerar novamente.
                    </div>
                  )}
                  
                  <p className="text-sm text-slate-500">
                    Clique no botão verde para baixar o kit completo
                  </p>
                  
                  <button 
                    type="button"
                    onClick={resetDAMA} 
                    data-testid="nova-proposta-btn"
                    className="bg-slate-200 text-slate-600 px-12 py-4 rounded-xl font-bold uppercase hover:bg-slate-300"
                  >
                    Nova Proposta
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* ========== ABA PREÇOS ========== */}
        <div id="tab-container-precos" style={{ display: activeTab === 'precos' ? 'block' : 'none' }}>
          <div className="space-y-8">
            {/* Header */}
            <div className="text-center mb-8">
              <h2 className="text-4xl font-black text-slate-800 uppercase tracking-tight">Central de Preços v43.0</h2>
              <p className="text-slate-500 text-lg font-medium uppercase tracking-wider">Inteligência de Mercado - Últimos 24 meses</p>
            </div>
            
            {/* Barra de Pesquisa */}
            <div className="bg-white p-6 rounded-3xl shadow-xl border border-slate-200">
              <div className="flex gap-4">
                <div className="flex-grow relative">
                  <TrendingUp className="absolute left-4 top-1/2 -translate-y-1/2 text-emerald-500" size={24} />
                  <input 
                    type="text" 
                    placeholder="Pesquisar preço histórico de medicamento..." 
                    className="w-full pl-14 pr-4 py-5 bg-slate-50 border-2 border-slate-200 rounded-xl text-lg font-semibold outline-none focus:border-emerald-500" 
                    value={precosTermo}
                    onChange={(e) => setPrecosTermo(e.target.value)}
                    onKeyPress={(e) => e.key === 'Enter' && buscarPrecos()}
                  />
                </div>
                <select 
                  className="py-4 px-3 bg-slate-50 border-2 border-slate-200 rounded-xl font-semibold text-base focus:border-emerald-500 outline-none cursor-pointer"
                  style={{ minWidth: '110px' }}
                  value={precosUF}
                  onChange={(e) => setPrecosUF(e.target.value)}
                >
                  <option value="">🇧🇷 Todos</option>
                  <option value="SP">SP</option>
                  <option value="RJ">RJ</option>
                  <option value="MG">MG</option>
                  <option value="ES">ES</option>
                  <option value="SC">SC</option>
                  <option value="PR">PR</option>
                  <option value="RS">RS</option>
                  <option value="BA">BA</option>
                  <option value="CE">CE</option>
                  <option value="GO">GO</option>
                  <option value="DF">DF</option>
                </select>
                <button 
                  onClick={buscarPrecos}
                  disabled={loadingPrecos || !precosTermo.trim()}
                  className="bg-emerald-600 text-white px-10 rounded-xl font-black uppercase text-sm shadow-lg hover:bg-emerald-700 disabled:opacity-50 flex items-center gap-2"
                >
                  {loadingPrecos ? <Loader2 className="animate-spin" size={20}/> : <Search size={20}/>}
                  Pesquisar
                </button>
              </div>
            </div>
            
            {/* Big Numbers - Agregações */}
            {precosAgregacoes && (
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="bg-emerald-50 p-8 rounded-3xl border-2 border-emerald-200 text-center">
                  <p className="text-sm font-black text-emerald-500 uppercase tracking-wider mb-2">Menor Preço</p>
                  <p className="text-4xl font-black text-emerald-700">
                    R$ {precosAgregacoes.minimo?.toLocaleString('pt-BR', { minimumFractionDigits: 2 }) || '0,00'}
                  </p>
                </div>
                <div className="bg-blue-50 p-8 rounded-3xl border-2 border-blue-200 text-center">
                  <p className="text-sm font-black text-blue-500 uppercase tracking-wider mb-2">Preço Médio</p>
                  <p className="text-4xl font-black text-blue-700">
                    R$ {precosAgregacoes.medio?.toLocaleString('pt-BR', { minimumFractionDigits: 2 }) || '0,00'}
                  </p>
                </div>
                <div className="bg-red-50 p-8 rounded-3xl border-2 border-red-200 text-center">
                  <p className="text-sm font-black text-red-500 uppercase tracking-wider mb-2">Maior Preço</p>
                  <p className="text-4xl font-black text-red-700">
                    R$ {precosAgregacoes.maximo?.toLocaleString('pt-BR', { minimumFractionDigits: 2 }) || '0,00'}
                  </p>
                </div>
              </div>
            )}
            
            {/* Info de Resultados */}
            {precosResultados.length > 0 && (
              <div className="flex items-center justify-between px-2">
                <p className="text-sm font-bold text-slate-600">
                  <CheckCircle size={16} className="inline mr-2 text-emerald-500"/>
                  <span className="text-2xl font-black text-slate-800">{precosTotalResultados}</span> registros encontrados para &ldquo;{precosTermo}&rdquo;
                </p>
                <p className="text-xs text-slate-400">
                  Período: últimos 24 meses | Fontes: PNCP + Base Local
                </p>
              </div>
            )}
            
            {/* Loading */}
            {loadingPrecos && (
              <div className="py-20 text-center">
                <Loader2 className="animate-spin mx-auto text-emerald-500 mb-4" size={48}/>
                <p className="text-slate-400 font-bold uppercase tracking-wider">Buscando preços históricos...</p>
                <p className="text-xs text-slate-300 mt-2">Consultando PNCP e base local</p>
              </div>
            )}
            
            {/* Tabela de Resultados - Alta Densidade */}
            {!loadingPrecos && precosResultados.length > 0 && (
              <div className="bg-white rounded-2xl shadow-lg border border-slate-200 overflow-hidden">
                <table className="w-full text-sm">
                  <thead className="bg-slate-100">
                    <tr className="text-xs font-black text-slate-500 uppercase tracking-wider">
                      <th className="px-4 py-4 text-left">Órgão Comprador</th>
                      <th className="px-4 py-4 text-left">UF</th>
                      <th className="px-4 py-4 text-left">Descrição</th>
                      <th className="px-4 py-4 text-right">Qtd</th>
                      <th className="px-4 py-4 text-right">Valor Unitário</th>
                      <th className="px-4 py-4 text-left">Data</th>
                      <th className="px-4 py-4 text-left">Fonte</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {precosResultados.map((item, idx) => (
                      <tr key={`preco-${idx}-${item.numero_processo}`} className="hover:bg-slate-50 transition-colors">
                        <td className="px-4 py-4 font-semibold text-slate-700 max-w-[200px] truncate" title={item.orgao}>{item.orgao}</td>
                        <td className="px-4 py-4 text-slate-500">{item.uf || '-'}</td>
                        <td className="px-4 py-4 max-w-[250px] truncate" title={item.descricao}>{item.descricao}</td>
                        <td className="px-4 py-4 text-right font-bold text-slate-600">{item.quantidade} {item.unidade}</td>
                        <td className="px-4 py-4 text-right font-black text-emerald-600">
                          R$ {item.valor_unitario?.toLocaleString('pt-BR', { minimumFractionDigits: 2 }) || '0,00'}
                        </td>
                        <td className="px-4 py-4 text-slate-500 text-xs">{item.data_homologacao?.substring(0, 10) || '-'}</td>
                        <td className="px-4 py-4">
                          <span className={`px-2 py-1 rounded-full text-xs font-bold ${item.fonte === 'PNCP' ? 'bg-blue-100 text-blue-700' : 'bg-slate-100 text-slate-600'}`}>
                            {item.fonte}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            
            {/* Empty State */}
            {!loadingPrecos && precosResultados.length === 0 && !precosAgregacoes && (
              <div className="py-20 text-center text-slate-300 border-2 border-dashed border-slate-200 rounded-3xl">
                <TrendingUp size={48} className="mx-auto mb-4 opacity-50"/>
                <p className="font-black uppercase tracking-wider text-sm">Digite um medicamento e clique em Pesquisar</p>
                <p className="text-xs mt-2">Ex: Insulina, Canabidiol, Prolia, Denosumabe</p>
              </div>
            )}
          </div>
        </div>

        {/* ========== ABA JANELA ANVISA - RADAR DE IMPORTAÇÃO v3 ========== */}
        <div id="tab-container-anvisa" data-testid="anvisa-dashboard" style={{ display: activeTab === 'anvisa' ? 'block' : 'none' }}>
          <div className="space-y-6">
            <div className="text-center mb-4">
              <h2 className="text-3xl font-black text-slate-800 uppercase tracking-tight flex items-center justify-center gap-3">
                <Shield size={32} className="text-red-500"/> JANELA ANVISA
              </h2>
              <p className="text-slate-500 text-sm font-medium uppercase tracking-wider mt-1">
                Radar de Desabastecimento e Importação Excepcional | Fontes: ANVISA + DOU + Votos Diretoria
              </p>
            </div>

            {/* Stats Cards */}
            {anvisaStats && (
              <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-3">
                <div className="bg-white p-3 rounded-xl shadow border border-slate-200 text-center">
                  <p className="text-2xl font-black text-slate-800">{anvisaStats.total_alertas}</p>
                  <p className="text-[10px] font-bold text-slate-400 uppercase">Total</p>
                </div>
                <div className="bg-gradient-to-br from-red-500 to-red-600 p-3 rounded-xl shadow text-center text-white">
                  <p className="text-2xl font-black">{anvisaStats.janelas_abertas || 0}</p>
                  <p className="text-[10px] font-bold uppercase opacity-90">Janelas Abertas</p>
                </div>
                <div className="bg-red-50 p-3 rounded-xl shadow border border-red-200 text-center">
                  <p className="text-2xl font-black text-red-600">{anvisaStats.risco_alto}</p>
                  <p className="text-[10px] font-bold text-red-400 uppercase">Risco Alto</p>
                </div>
                <div className="bg-blue-50 p-3 rounded-xl shadow border border-blue-200 text-center">
                  <p className="text-2xl font-black text-blue-600">{anvisaStats.oportunidades_importacao}</p>
                  <p className="text-[10px] font-bold text-blue-400 uppercase">Importação</p>
                </div>
                <div className="bg-emerald-50 p-3 rounded-xl shadow border border-emerald-200 text-center">
                  <p className="text-2xl font-black text-emerald-600">{anvisaStats.oportunidades_licitacao}</p>
                  <p className="text-[10px] font-bold text-emerald-400 uppercase">Licitação</p>
                </div>
                <div className="bg-amber-50 p-3 rounded-xl shadow border border-amber-200 text-center">
                  <p className="text-2xl font-black text-amber-600">{anvisaStats.risco_medio}</p>
                  <p className="text-[10px] font-bold text-amber-400 uppercase">Risco Médio</p>
                </div>
                <div className="bg-purple-50 p-3 rounded-xl shadow border border-purple-200 text-center">
                  <p className="text-2xl font-black text-purple-600">{anvisaStats.oportunidade_alta || 0}</p>
                  <p className="text-[10px] font-bold text-purple-400 uppercase">Índice 70%+</p>
                </div>
              </div>
            )}

            {/* Botões de ação */}
            <div className="flex justify-end gap-3">
              <button data-testid="anvisa-cruzar-btn" onClick={cruzarLicitacoes}
                disabled={anvisaCruzando || anvisaAlertas.length === 0}
                className="flex items-center gap-2 px-5 py-2.5 bg-emerald-600 text-white rounded-xl font-bold text-sm hover:bg-emerald-700 transition-all disabled:opacity-50">
                {anvisaCruzando ? <Loader2 size={16} className="animate-spin"/> : <Zap size={16}/>}
                {anvisaCruzando ? 'Cruzando...' : 'Cruzar Licitações'}
              </button>
              <button data-testid="anvisa-atualizar-btn" onClick={atualizarAnvisa}
                disabled={anvisaAtualizando}
                className="flex items-center gap-2 px-5 py-2.5 bg-red-600 text-white rounded-xl font-bold text-sm hover:bg-red-700 transition-all disabled:opacity-50">
                {anvisaAtualizando ? <Loader2 size={16} className="animate-spin"/> : <RefreshCw size={16}/>}
                {anvisaAtualizando ? 'Coletando ANVISA + DOU...' : 'Atualizar Fontes'}
              </button>
            </div>

            {/* ===== JANELAS DE IMPORTAÇÃO ABERTAS ===== */}
            {(() => {
              const janelas = anvisaAlertas.filter(a => a.janela_importacao);
              if (janelas.length === 0) return null;
              return (
                <div data-testid="janelas-importacao" className="bg-gradient-to-r from-red-50 via-orange-50 to-amber-50 rounded-2xl shadow-xl border-2 border-red-300 p-5">
                  <h3 className="text-base font-black text-red-800 uppercase tracking-tight flex items-center gap-2 mb-4">
                    <AlertTriangle size={20} className="text-red-600"/> JANELAS DE IMPORTAÇÃO ABERTAS
                    <span className="ml-2 px-3 py-1 bg-red-600 text-white rounded-full text-xs font-black animate-pulse">
                      {janelas.length} medicamento(s)
                    </span>
                  </h3>
                  <div className="grid gap-3">
                    {janelas.map((j, ji) => {
                      const cruzData = anvisaCruzamento?.cruzamento?.[j.medicamento_detectado || j.medicamento];
                      return (
                        <div key={ji} data-testid={`janela-${ji}`} className="bg-white rounded-xl p-4 border-l-4 border-red-500 shadow-sm">
                          <div className="flex items-start justify-between gap-4">
                            <div className="flex-1">
                              <div className="flex items-center gap-2 flex-wrap">
                                <p className="font-black text-slate-800 text-base">{j.medicamento_detectado || j.medicamento}</p>
                                <span className="px-2 py-0.5 bg-red-500 text-white rounded text-[10px] font-black">JANELA ABERTA</span>
                                {j.indice_oportunidade >= 70 && (
                                  <span className="px-2 py-0.5 bg-orange-500 text-white rounded text-[10px] font-black">HOT {j.indice_oportunidade}%</span>
                                )}
                              </div>
                              {j.principio_ativo && j.principio_ativo !== (j.medicamento_detectado || j.medicamento) && (
                                <p className="text-xs text-blue-600 font-semibold mt-0.5">Princípio Ativo: {j.principio_ativo}</p>
                              )}
                              <p className="text-xs text-slate-600 mt-1">{j.situacao}</p>
                              {j.motivo_janela && (
                                <p className="text-xs text-red-700 font-semibold mt-1 bg-red-50 px-2 py-1 rounded border border-red-100">
                                  {j.motivo_janela}
                                </p>
                              )}
                              <div className="flex flex-wrap gap-1.5 mt-2">
                                <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                  j.tipo_alerta === 'importação excepcional' ? 'bg-blue-100 text-blue-700' :
                                  j.tipo_alerta === 'desabastecimento' ? 'bg-red-100 text-red-700' :
                                  'bg-amber-100 text-amber-700'
                                }`}>{j.tipo_alerta}</span>
                                <span className="px-2 py-0.5 bg-slate-100 text-slate-600 rounded text-[10px] font-bold">{j.fonte}</span>
                                {(j.gatilhos || []).map((g, gi) => (
                                  <span key={gi} className="px-2 py-0.5 bg-purple-50 text-purple-600 rounded text-[10px] font-bold border border-purple-200">
                                    {g.label}
                                  </span>
                                ))}
                              </div>
                            </div>
                            <div className="flex flex-col gap-1.5 items-end flex-shrink-0">
                              <button data-testid={`janela-buscar-${ji}`}
                                onClick={() => { setSearchTerm(j.medicamento_detectado || j.medicamento); setActiveTab('search'); executarBusca(j.medicamento_detectado || j.medicamento, '', ''); }}
                                className="px-3 py-1.5 bg-indigo-600 text-white rounded-lg text-xs font-bold hover:bg-indigo-700 transition-all">
                                <Search size={12} className="inline mr-1"/> Buscar Licitações
                              </button>
                              <button data-testid={`janela-monitorar-${ji}`}
                                onClick={() => {
                                  const med = j.medicamento_detectado || j.medicamento;
                                  const existingList = minhasListas[0];
                                  if (existingList) {
                                    const kw = existingList.keywords || '';
                                    if (kw.toLowerCase().includes(med.toLowerCase())) { toast.info(`"${med}" já monitorado`); return; }
                                    const up = [...minhasListas]; up[0] = { ...up[0], keywords: kw ? `${kw}, ${med}` : med }; setMinhasListas(up);
                                    toast.success(`"${med}" adicionado ao monitor`);
                                  } else {
                                    setMinhasListas(prev => [...prev, { id: Date.now(), name: 'Monitor ANVISA', keywords: med }]);
                                    toast.success(`Monitor criado com "${med}"`);
                                  }
                                }}
                                className="px-3 py-1.5 bg-emerald-600 text-white rounded-lg text-xs font-bold hover:bg-emerald-700 transition-all">
                                <Plus size={12} className="inline mr-1"/> Monitorar
                              </button>
                              {j.link && (
                                <a href={j.link} target="_blank" rel="noopener noreferrer"
                                  className="px-3 py-1.5 bg-slate-100 text-slate-600 rounded-lg text-xs font-bold hover:bg-slate-200 transition-all inline-flex items-center">
                                  <Globe size={12} className="mr-1"/> Fonte
                                </a>
                              )}
                            </div>
                          </div>
                          {/* Licitações encontradas para este medicamento */}
                          {cruzData && cruzData.licitacoes_encontradas > 0 && (
                            <div className="mt-3 pt-3 border-t border-slate-100">
                              <p className="text-xs font-black text-emerald-700 mb-2">
                                {cruzData.licitacoes_encontradas} LICITAÇÃO(ÕES) ENCONTRADA(S):
                              </p>
                              <div className="space-y-1.5">
                                {cruzData.licitacoes.slice(0, 3).map((lic, li) => (
                                  <div key={li} className="flex items-center justify-between bg-emerald-50 rounded-lg p-2 border border-emerald-100">
                                    <div className="flex-1 min-w-0">
                                      <p className="text-xs font-bold text-slate-700 truncate">{lic.objeto || lic.titulo || 'Sem título'}</p>
                                      <p className="text-[10px] text-slate-400">
                                        {lic.orgao} {lic.uf && `| ${lic.uf}`} {lic.modalidade && `| ${lic.modalidade}`} {lic.valor_estimado && `| R$ ${Number(lic.valor_estimado).toLocaleString('pt-BR')}`}
                                      </p>
                                    </div>
                                    {(lic.cnpj && lic.ano && lic.sequencial) && (
                                      <button onClick={() => window.open(`${API}/editais/download/${lic.cnpj}/${lic.ano}/${lic.sequencial}`, '_blank')}
                                        className="ml-2 px-2 py-1 bg-blue-600 text-white rounded text-[10px] font-bold hover:bg-blue-700">
                                        <Download size={10} className="inline mr-0.5"/> PDF
                                      </button>
                                    )}
                                  </div>
                                ))}
                              </div>
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              );
            })()}

            {/* ===== OPORTUNIDADES COM LICITAÇÕES ===== */}
            {anvisaCruzamento && anvisaCruzamento.resumo?.medicamentos_com_licitacao > 0 && (
              <div data-testid="anvisa-oportunidades" className="bg-gradient-to-r from-emerald-50 to-blue-50 rounded-2xl shadow-xl border-2 border-emerald-200 p-5">
                <h3 className="text-base font-black text-emerald-800 uppercase tracking-tight flex items-center gap-2 mb-3">
                  <Zap size={18} className="text-emerald-600"/> CRUZAMENTO: MEDICAMENTOS COM LICITAÇÕES ATIVAS
                  <span className="ml-2 px-2 py-0.5 bg-emerald-600 text-white rounded-full text-xs font-black">
                    {anvisaCruzamento.resumo.total_licitacoes_encontradas} licitações
                  </span>
                </h3>
                <div className="grid gap-2">
                  {Object.values(anvisaCruzamento.cruzamento)
                    .filter(c => c.licitacoes_encontradas > 0)
                    .sort((a, b) => (b.indice_oportunidade || 0) - (a.indice_oportunidade || 0))
                    .map((cruz, ci) => (
                    <div key={ci} data-testid={`oportunidade-${ci}`} className="bg-white rounded-lg p-3 border border-emerald-200 shadow-sm">
                      <div className="flex items-center justify-between">
                        <div>
                          <span className="font-black text-slate-800 text-sm">{cruz.medicamento_detectado}</span>
                          {cruz.principio_ativo && cruz.principio_ativo !== cruz.medicamento_detectado && (
                            <span className="text-xs text-blue-600 font-semibold ml-2">({cruz.principio_ativo})</span>
                          )}
                        </div>
                        <div className="flex items-center gap-2">
                          <span className={`text-sm font-black ${(cruz.indice_oportunidade||0) >= 70 ? 'text-red-600' : (cruz.indice_oportunidade||0) >= 40 ? 'text-amber-600' : 'text-slate-400'}`}>
                            {cruz.indice_oportunidade || 0}%
                          </span>
                          <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                            cruz.oportunidade === 'Importação' ? 'bg-blue-100 text-blue-700' : 'bg-emerald-100 text-emerald-700'
                          }`}>{cruz.oportunidade}</span>
                          <span className="px-2 py-0.5 bg-emerald-600 text-white rounded-full text-[10px] font-black">{cruz.licitacoes_encontradas} lic.</span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* ===== TABELA COMPLETA DE ALERTAS ===== */}
            {anvisaLoading ? (
              <div className="text-center py-16">
                <Loader2 size={40} className="animate-spin text-red-500 mx-auto mb-4"/>
                <p className="text-slate-500 font-bold">Coletando dados ANVISA + DOU + Votos...</p>
              </div>
            ) : anvisaAlertas.length > 0 ? (
              <div className="bg-white rounded-2xl shadow-xl border border-slate-200 overflow-x-auto">
                <div className="px-4 py-3 border-b border-slate-100 flex items-center justify-between">
                  <h3 className="font-black text-slate-700 uppercase text-xs tracking-wider flex items-center gap-2">
                    <AlertTriangle size={14} className="text-red-500"/> Todos os Alertas — Medicamentos em Risco
                  </h3>
                  <p className="text-[10px] text-slate-400">{anvisaAlertas.length} alertas | Ordenado por Índice</p>
                </div>
                <table className="w-full text-sm" data-testid="anvisa-tabela">
                  <thead className="bg-slate-800 text-white">
                    <tr className="text-[10px] font-black uppercase tracking-wider">
                      <th className="px-3 py-3 text-left">Medicamento</th>
                      <th className="px-3 py-3 text-left">Princípio Ativo</th>
                      <th className="px-3 py-3 text-center">Tipo Alerta</th>
                      <th className="px-3 py-3 text-left">Situação</th>
                      <th className="px-3 py-3 text-center">Fonte</th>
                      <th className="px-3 py-3 text-center">Risco</th>
                      <th className="px-3 py-3 text-center">Oportunidade</th>
                      <th className="px-3 py-3 text-center">Janela</th>
                      <th className="px-3 py-3 text-center">Índice</th>
                      <th className="px-3 py-3 text-center">Lic.</th>
                      <th className="px-3 py-3 text-center">Ação</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {anvisaAlertas.map((alerta, idx) => {
                      const med = alerta.medicamento_detectado || alerta.medicamento;
                      const pa = alerta.principio_ativo || med;
                      const cruzData = anvisaCruzamento?.cruzamento?.[med];
                      const temLic = cruzData && cruzData.licitacoes_encontradas > 0;
                      const expandido = anvisaExpandido === idx;
                      const indice = alerta.indice_oportunidade || 0;
                      const janela = alerta.janela_importacao;
                      return (
                        <React.Fragment key={idx}>
                          <tr data-testid={`anvisa-alerta-${idx}`} className={`hover:bg-slate-50 transition-colors ${expandido ? 'bg-blue-50' : ''} ${janela ? 'bg-red-50/30' : ''}`}>
                            <td className="px-3 py-2.5">
                              <p className="font-black text-slate-800 text-xs">{med}</p>
                              {alerta.link && <a href={alerta.link} target="_blank" rel="noopener noreferrer" className="text-[10px] text-blue-500 hover:underline">fonte</a>}
                            </td>
                            <td className="px-3 py-2.5">
                              <p className="font-semibold text-blue-700 text-xs">{pa !== med ? pa : '—'}</p>
                            </td>
                            <td className="px-3 py-2.5 text-center">
                              <span className={`px-2 py-0.5 rounded text-[9px] font-bold uppercase whitespace-nowrap ${
                                alerta.tipo_alerta === 'importação excepcional' ? 'bg-blue-500 text-white' :
                                alerta.tipo_alerta === 'desabastecimento' ? 'bg-red-100 text-red-700' :
                                alerta.tipo_alerta === 'interrupção fabricação' ? 'bg-red-100 text-red-700' :
                                alerta.tipo_alerta === 'descontinuação' ? 'bg-orange-100 text-orange-700' :
                                alerta.tipo_alerta === 'recolhimento' ? 'bg-amber-100 text-amber-700' :
                                alerta.tipo_alerta === 'proibição' ? 'bg-red-100 text-red-700' :
                                'bg-slate-100 text-slate-600'
                              }`}>{alerta.tipo_alerta}</span>
                            </td>
                            <td className="px-3 py-2.5">
                              <p className="text-[11px] text-slate-600">{alerta.situacao}</p>
                            </td>
                            <td className="px-3 py-2.5 text-center">
                              <span className="text-[10px] text-slate-500">{alerta.fonte || 'ANVISA'}</span>
                            </td>
                            <td className="px-3 py-2.5 text-center">
                              <span className={`px-2 py-0.5 rounded-full text-[9px] font-black ${
                                alerta.risco === 'ALTO' ? 'bg-red-500 text-white' :
                                alerta.risco === 'MEDIO' ? 'bg-amber-500 text-white' : 'bg-green-500 text-white'
                              }`}>{alerta.risco}</span>
                            </td>
                            <td className="px-3 py-2.5 text-center">
                              <span className={`px-2 py-0.5 rounded-full text-[9px] font-bold whitespace-nowrap ${
                                alerta.oportunidade === 'Importação' ? 'bg-blue-100 text-blue-700' :
                                alerta.oportunidade === 'Licitação provável' ? 'bg-emerald-100 text-emerald-700' :
                                alerta.oportunidade === 'Demanda pública crítica' ? 'bg-red-100 text-red-700' :
                                'bg-slate-100 text-slate-500'
                              }`}>{alerta.oportunidade}</span>
                            </td>
                            <td className="px-3 py-2.5 text-center">
                              {janela ? (
                                <span className="px-2 py-0.5 bg-red-500 text-white rounded text-[9px] font-black" title={alerta.motivo_janela}>ABERTA</span>
                              ) : (
                                <span className="text-[10px] text-slate-300">—</span>
                              )}
                            </td>
                            <td className="px-3 py-2.5 text-center">
                              <div className="flex flex-col items-center gap-0.5">
                                <span className={`text-xs font-black ${indice >= 70 ? 'text-red-600' : indice >= 40 ? 'text-amber-600' : 'text-slate-400'}`}>{indice}%</span>
                                <div className="w-10 h-1 bg-slate-200 rounded-full overflow-hidden">
                                  <div className={`h-full rounded-full ${indice >= 70 ? 'bg-red-500' : indice >= 40 ? 'bg-amber-500' : 'bg-slate-400'}`} style={{ width: `${indice}%` }}/>
                                </div>
                              </div>
                            </td>
                            <td className="px-3 py-2.5 text-center">
                              {temLic ? (
                                <button data-testid={`anvisa-licitacoes-${idx}`} onClick={() => setAnvisaExpandido(expandido ? null : idx)}
                                  className="px-2 py-1 bg-emerald-600 text-white rounded text-[10px] font-black hover:bg-emerald-700 animate-pulse hover:animate-none">
                                  {cruzData.licitacoes_encontradas}
                                </button>
                              ) : anvisaCruzamento ? <span className="text-[10px] text-slate-300">—</span> : <span className="text-[10px] text-slate-300">...</span>}
                            </td>
                            <td className="px-3 py-2.5 text-center">
                              <div className="flex flex-col gap-0.5">
                                <button data-testid={`anvisa-buscar-${idx}`}
                                  onClick={() => { if (med && med !== 'N/A') { setSearchTerm(med); setActiveTab('search'); executarBusca(med, '', ''); }}}
                                  className="px-2 py-1 bg-indigo-100 text-indigo-700 rounded text-[9px] font-bold hover:bg-indigo-200">
                                  <Search size={10} className="inline mr-0.5"/> Buscar
                                </button>
                                <button data-testid={`anvisa-monitorar-${idx}`}
                                  onClick={() => {
                                    if (!med || med === 'N/A') { toast.warning('Medicamento não identificado'); return; }
                                    const el = minhasListas[0];
                                    if (el) { const kw = el.keywords || ''; if (kw.toLowerCase().includes(med.toLowerCase())) { toast.info(`"${med}" já monitorado`); return; }
                                      const up = [...minhasListas]; up[0] = { ...up[0], keywords: kw ? `${kw}, ${med}` : med }; setMinhasListas(up); toast.success(`"${med}" adicionado ao monitor`);
                                    } else { setMinhasListas(prev => [...prev, { id: Date.now(), name: 'Monitor ANVISA', keywords: med }]); toast.success(`Monitor criado com "${med}"`); }
                                  }}
                                  className="px-2 py-1 bg-emerald-100 text-emerald-700 rounded text-[9px] font-bold hover:bg-emerald-200">
                                  <Plus size={10} className="inline mr-0.5"/> Monitor
                                </button>
                              </div>
                            </td>
                          </tr>
                          {expandido && temLic && (
                            <tr data-testid={`anvisa-licitacoes-expand-${idx}`}>
                              <td colSpan={11} className="px-3 py-3 bg-blue-50 border-l-4 border-emerald-500">
                                <p className="text-xs font-black text-emerald-700 mb-2">Licitações para "{med}" ({cruzData.licitacoes_encontradas})</p>
                                <div className="space-y-1">
                                  {cruzData.licitacoes.map((lic, li) => (
                                    <div key={li} className="flex items-center justify-between bg-white rounded p-2 border border-slate-200">
                                      <div className="flex-1 min-w-0">
                                        <p className="text-xs font-bold text-slate-700 truncate">{lic.objeto || lic.titulo || 'Sem título'}</p>
                                        <p className="text-[10px] text-slate-400">
                                          {lic.orgao} {lic.uf && `| ${lic.uf}`} {lic.modalidade && `| ${lic.modalidade}`} {lic.valor_estimado && `| R$ ${Number(lic.valor_estimado).toLocaleString('pt-BR')}`} {lic.data_publicacao && `| ${lic.data_publicacao.split('T')[0]}`}
                                        </p>
                                      </div>
                                      <div className="flex gap-1 ml-2 flex-shrink-0">
                                        {(lic.cnpj && lic.ano && lic.sequencial) && (
                                          <button onClick={() => window.open(`${API}/editais/download/${lic.cnpj}/${lic.ano}/${lic.sequencial}`, '_blank')}
                                            className="px-2 py-1 bg-blue-600 text-white rounded text-[10px] font-bold hover:bg-blue-700">PDF</button>
                                        )}
                                        {lic.link && <a href={lic.link} target="_blank" rel="noopener noreferrer" className="px-2 py-1 bg-slate-600 text-white rounded text-[10px] font-bold hover:bg-slate-700">Portal</a>}
                                      </div>
                                    </div>
                                  ))}
                                </div>
                              </td>
                            </tr>
                          )}
                        </React.Fragment>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="text-center py-16 bg-white rounded-2xl shadow border border-slate-200">
                <Pill size={48} className="text-slate-300 mx-auto mb-4"/>
                <p className="text-slate-500 font-bold text-lg">Nenhum alerta encontrado</p>
                <p className="text-slate-400 text-sm mt-2">Clique em "Atualizar Fontes" para coletar dados da ANVISA, DOU e Votos</p>
              </div>
            )}
          </div>
        </div>

        {/* ========== ABA CONFIGURAÇÕES v53.0 ========== */}
        <div id="tab-container-settings" style={{ display: activeTab === 'settings' ? 'block' : 'none' }}>
          <div className="space-y-8">
            <div className="text-center mb-10">
              <h2 className="text-4xl font-black text-slate-800 uppercase tracking-tight">Configurações</h2>
              <p className="text-slate-500 text-lg font-medium uppercase tracking-wider">Gestão de 10 Empresas para Faturamento</p>
            </div>
            
            {/* Lista de 10 Empresas */}
            <div className="grid gap-4">
              {companies.map((company, idx) => (
                <div key={`company-${company.id}`} className="bg-white p-6 rounded-2xl shadow-md border-2 border-slate-100 hover:border-indigo-300 transition-all">
                  {editingCompanyId === company.id ? (
                    // MODO EDIÇÃO
                    <div className="space-y-4">
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div>
                          <label className="block text-xs font-bold text-slate-500 uppercase mb-1">Razão Social</label>
                          <input 
                            type="text" 
                            className="w-full px-4 py-3 border-2 border-slate-200 rounded-xl font-semibold focus:border-indigo-500 outline-none"
                            value={editCompanyForm.name || ''}
                            onChange={(e) => setEditCompanyForm({...editCompanyForm, name: e.target.value})}
                            placeholder="Nome da Empresa"
                          />
                        </div>
                        <div>
                          <label className="block text-xs font-bold text-slate-500 uppercase mb-1">CNPJ</label>
                          <input 
                            type="text" 
                            className="w-full px-4 py-3 border-2 border-slate-200 rounded-xl font-semibold focus:border-indigo-500 outline-none"
                            value={editCompanyForm.cnpj || ''}
                            onChange={(e) => setEditCompanyForm({...editCompanyForm, cnpj: e.target.value})}
                            placeholder="00.000.000/0001-00"
                          />
                        </div>
                        <div>
                          <label className="block text-xs font-bold text-slate-500 uppercase mb-1">Inscrição Estadual</label>
                          <input 
                            type="text" 
                            className="w-full px-4 py-3 border-2 border-slate-200 rounded-xl font-semibold focus:border-indigo-500 outline-none"
                            value={editCompanyForm.ie || ''}
                            onChange={(e) => setEditCompanyForm({...editCompanyForm, ie: e.target.value})}
                            placeholder="IE"
                          />
                        </div>
                        <div>
                          <label className="block text-xs font-bold text-slate-500 uppercase mb-1">Email</label>
                          <input 
                            type="email" 
                            className="w-full px-4 py-3 border-2 border-slate-200 rounded-xl font-semibold focus:border-indigo-500 outline-none"
                            value={editCompanyForm.email || ''}
                            onChange={(e) => setEditCompanyForm({...editCompanyForm, email: e.target.value})}
                            placeholder="email@empresa.com"
                          />
                        </div>
                        <div className="md:col-span-2">
                          <label className="block text-xs font-bold text-slate-500 uppercase mb-1">Endereço Completo</label>
                          <input 
                            type="text" 
                            className="w-full px-4 py-3 border-2 border-slate-200 rounded-xl font-semibold focus:border-indigo-500 outline-none"
                            value={editCompanyForm.address || ''}
                            onChange={(e) => setEditCompanyForm({...editCompanyForm, address: e.target.value})}
                            placeholder="Rua, Número, Bairro, Cidade - UF"
                          />
                        </div>
                        <div>
                          <label className="block text-xs font-bold text-slate-500 uppercase mb-1">Telefone</label>
                          <input 
                            type="text" 
                            className="w-full px-4 py-3 border-2 border-slate-200 rounded-xl font-semibold focus:border-indigo-500 outline-none"
                            value={editCompanyForm.phone || ''}
                            onChange={(e) => setEditCompanyForm({...editCompanyForm, phone: e.target.value})}
                            placeholder="(00) 0000-0000"
                          />
                        </div>
                        <div>
                          <label className="block text-xs font-bold text-slate-500 uppercase mb-1">WhatsApp</label>
                          <input 
                            type="text" 
                            className="w-full px-4 py-3 border-2 border-slate-200 rounded-xl font-semibold focus:border-indigo-500 outline-none"
                            value={editCompanyForm.whatsapp || ''}
                            onChange={(e) => setEditCompanyForm({...editCompanyForm, whatsapp: e.target.value})}
                            placeholder="(00) 00000-0000"
                          />
                        </div>
                        
                        {/* v63.0: Upload Papel Timbrado */}
                        <div className="md:col-span-2">
                          <label className="block text-xs font-bold text-purple-600 uppercase mb-1 flex items-center gap-2">
                            <FileDown size={14}/> Papel Timbrado (.docx) - Para DAMA IA
                          </label>
                          <div className="flex items-center gap-4">
                            <label className="flex-grow border-2 border-dashed border-purple-200 bg-purple-50/50 px-4 py-3 rounded-xl text-center cursor-pointer hover:bg-purple-100 transition-all">
                              <input 
                                type="file" 
                                accept=".docx" 
                                className="hidden" 
                                onChange={(e) => {
                                  const file = e.target.files?.[0];
                                  if (file) {
                                    setEditCompanyForm({...editCompanyForm, timbrado: file, timbradoNome: file.name});
                                  }
                                }}
                              />
                              <span className="font-semibold text-slate-600 flex items-center justify-center gap-2">
                                <Upload size={18} className="text-purple-500"/>
                                {editCompanyForm.timbradoNome || 'Clique para enviar template Word'}
                              </span>
                            </label>
                            {editCompanyForm.timbradoNome && (
                              <CheckCircle size={24} className="text-emerald-500 flex-shrink-0"/>
                            )}
                          </div>
                          <p className="text-xs text-slate-400 mt-1">
                            O documento deve conter a tag <code className="bg-slate-100 px-1 rounded">{'{{TEXTO_DAMA}}'}</code> onde a proposta será inserida
                          </p>
                        </div>
                      </div>
                      <div className="flex gap-3 justify-end pt-2">
                        <button 
                          onClick={cancelEditCompany}
                          className="px-6 py-3 bg-slate-200 text-slate-700 rounded-xl font-bold text-sm hover:bg-slate-300"
                        >
                          Cancelar
                        </button>
                        <button 
                          onClick={saveCompany}
                          className="px-8 py-3 bg-emerald-600 text-white rounded-xl font-black text-sm uppercase hover:bg-emerald-700 flex items-center gap-2"
                        >
                          <CheckCircle size={18}/> Salvar Empresa
                        </button>
                      </div>
                    </div>
                  ) : (
                    // MODO VISUALIZAÇÃO
                    <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
                      <div className="flex items-center gap-4">
                        <div className={`p-4 rounded-2xl ${company.name ? 'bg-indigo-100 text-indigo-600' : 'bg-slate-100 text-slate-400'}`}>
                          <Building size={28}/>
                        </div>
                        <div>
                          <h3 className="text-lg font-black text-slate-800 uppercase">
                            {company.name || `Empresa ${idx + 1} (Vazio)`}
                          </h3>
                          <p className="text-sm text-slate-500 font-semibold">
                            CNPJ: {company.cnpj || 'Não cadastrado'} {company.ie && `| IE: ${company.ie}`}
                          </p>
                          {company.address && (
                            <p className="text-xs text-slate-400 mt-1">{company.address}</p>
                          )}
                          {company.email && (
                            <p className="text-xs text-indigo-500 mt-1">{company.email}</p>
                          )}
                          {/* v63.0: Indicador de Timbrado */}
                          {company.timbradoNome ? (
                            <p className="text-xs text-purple-600 mt-1 flex items-center gap-1">
                              <CheckCircle size={12}/> Timbrado: {company.timbradoNome}
                            </p>
                          ) : company.name && (
                            <p className="text-xs text-orange-500 mt-1 flex items-center gap-1">
                              <AlertTriangle size={12}/> Sem papel timbrado cadastrado
                            </p>
                          )}
                        </div>
                      </div>
                      <button 
                        onClick={() => startEditCompany(company)}
                        className="bg-slate-800 text-white px-6 py-3 rounded-xl font-bold text-sm uppercase flex items-center gap-2 hover:bg-indigo-600 transition-colors"
                      >
                        <PenTool size={16}/> Editar
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
            
            {/* Info Box */}
            <div className="bg-amber-50 border-2 border-amber-200 rounded-2xl p-6 mt-8">
              <div className="flex items-start gap-4">
                <AlertCircle size={24} className="text-amber-600 mt-1"/>
                <div>
                  <h4 className="font-black text-amber-800 uppercase text-sm">Empresas para DAMA IA</h4>
                  <p className="text-amber-700 text-sm mt-1">
                    As empresas cadastradas aqui serão usadas na geração de propostas comerciais do módulo DAMA IA. 
                    Certifique-se de que CNPJ, Inscrição Estadual e endereço estejam corretos.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>

      {/* ========== FOOTER ========== */}
      <footer className="p-10 bg-white border-t-2 border-slate-200 mt-auto">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row justify-between items-center gap-6">
          <div className="flex items-center gap-6">
            <div className="rounded-xl overflow-hidden">
              <img src="https://customer-assets.emergentagent.com/job_edital-seeker/artifacts/m5l6jiyo_LOGO-2-2048x828.png" alt="Grupo Smart Medical" className="h-12 w-auto" />
            </div>
          </div>
          <span className="flex items-center gap-4 text-blue-600 bg-blue-50 px-8 py-4 rounded-full border-2 border-blue-100 font-black tracking-wider uppercase">
            <BriefcaseBusiness size={24}/> v73.1 - Sistema Proprietário GSM
          </span>
        </div>
      </footer>
    </div>
  );
}

// v67.1: App com ErrorBoundary wrapper
export default function App() {
  return (
    <ErrorBoundary>
      <AppContent />
    </ErrorBoundary>
  );
}
