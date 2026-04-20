import React, { useState, useEffect, Component } from 'react';
import { 
  Search, ListChecks, Trash2, Plus, Mail, Download, Database, 
  Zap, ShieldCheck, TrendingUp, Activity, Globe, FileDown, Upload, 
  FileArchive, X, Scale, Settings, Building, ChevronRight, MapPin, 
  Hash, Tag, Clock, CheckCircle, RefreshCw, User, PenTool, Radar, 
  BriefcaseBusiness, Star, Eye, Calendar, FileText, Package, DollarSign,
  AlertCircle, Loader2, AlertTriangle, Edit2, Pill, Shield, ExternalLink, Copy, ChevronDown,
  TrendingDown
} from 'lucide-react';
import axios from 'axios';
import { Toaster, toast } from 'sonner';
import { AreaChart, Area, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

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

  // Central de Preços v44.0
  const [precosTermo, setPrecosTermo] = useState('');
  const [precosUF, setPrecosUF] = useState('');
  const [precosMeses, setPrecosMeses] = useState(12);
  const [loadingPrecos, setLoadingPrecos] = useState(false);
  const [precosResultados, setPrecosResultados] = useState([]);
  const [precosAgregacoes, setPrecosAgregacoes] = useState(null);
  const [precosTotalResultados, setPrecosTotalResultados] = useState(0);
  const [precosApresentacoes, setPrecosApresentacoes] = useState([]);
  const [precosApresentacaoAberta, setPrecosApresentacaoAberta] = useState(null);

  // Ver Itens - controle de expansão
  const [expandedItens, setExpandedItens] = useState({});

  // Janela ANVISA - Radar de Desabastecimento
  const [anvisaAlertas, setAnvisaAlertas] = useState([]);
  const [anvisaStats, setAnvisaStats] = useState(null);
  const [anvisaLoading, setAnvisaLoading] = useState(false);
  const [anvisaAtualizando, setAnvisaAtualizando] = useState(false);
  const [anvisaCruzamento, setAnvisaCruzamento] = useState(null);
  const [anvisaCruzando, setAnvisaCruzando] = useState(false);

  // Busca de Medicamento (Janela ANVISA)
  const [anvisaBuscaTermo, setAnvisaBuscaTermo] = useState('');
  const [anvisaBuscaResultados, setAnvisaBuscaResultados] = useState(null);
  const [anvisaBuscaLoading, setAnvisaBuscaLoading] = useState(false);
  const [anvisaExpandido, setAnvisaExpandido] = useState(null); // idx do alerta expandido
  
  // Esclarecimento Modal
  const [esclarecimentoModal, setEsclarecimentoModal] = useState(false);
  const [esclarecimentoAlerta, setEsclarecimentoAlerta] = useState(null);
  const [esclarecimentoEmpresa, setEsclarecimentoEmpresa] = useState('');
  const [esclarecimentoTexto, setEsclarecimentoTexto] = useState('');
  const [esclarecimentoGerando, setEsclarecimentoGerando] = useState(false);

  // DAMA P0: Vigência Normativa
  const [vigenciaValidacao, setVigenciaValidacao] = useState(null);
  const [vigenciaLoading, setVigenciaLoading] = useState(false);
  const [vigenciaBloqueio, setVigenciaBloqueio] = useState(false);
  const [vigenciaForceGenerate, setVigenciaForceGenerate] = useState(false);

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
    setPrecosApresentacoes([]);
    setPrecosApresentacaoAberta(null);
    
    try {
      const params = new URLSearchParams();
      params.append('q', precosTermo);
      if (precosUF) params.append('uf', precosUF);
      params.append('limite', '200');
      params.append('use_cache', 'false');
      params.append('meses', precosMeses.toString());
      
      const response = await axios.get(`${API}/precos/search?${params.toString()}`);
      
      const data = response.data;
      
      // Atualizar estados
      setPrecosResultados(data.resultados || []);
      setPrecosAgregacoes(data.agregacoes || null);
      setPrecosTotalResultados(data.total || 0);
      setPrecosApresentacoes(data.apresentacoes || []);
      
      // Abrir primeira apresentação por padrão
      if (data.apresentacoes && data.apresentacoes.length > 0) {
        setPrecosApresentacaoAberta(data.apresentacoes[0].nome);
      }
      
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
      toast.info('Coleta ANVISA + DOU iniciada. Aguarde ~60s...');
      // Poll for results every 10s for up to 90s
      let attempts = 0;
      const pollInterval = setInterval(async () => {
        attempts++;
        try {
          await carregarAnvisa();
          if (attempts >= 9) {
            clearInterval(pollInterval);
            setAnvisaAtualizando(false);
            toast.success('ANVISA atualizada!');
          }
        } catch (e) { /* ignore */ }
      }, 10000);
      // Final timeout
      setTimeout(() => {
        clearInterval(pollInterval);
        setAnvisaAtualizando(false);
        carregarAnvisa();
      }, 90000);
    } catch (err) {
      console.error('Erro ao atualizar ANVISA:', err);
      toast.error('Erro ao atualizar ANVISA');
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

  // Gerar Esclarecimento Técnico
  const gerarEsclarecimento = async () => {
    if (!esclarecimentoAlerta || !esclarecimentoEmpresa) {
      toast.warning('Selecione uma empresa');
      return;
    }
    setEsclarecimentoGerando(true);
    try {
      const res = await axios.post(`${API}/anvisa/esclarecimento`, {
        medicamento: esclarecimentoAlerta.medicamento_detectado || esclarecimentoAlerta.medicamento,
        principio_ativo: esclarecimentoAlerta.principio_ativo,
        situacao: esclarecimentoAlerta.situacao,
        link_prova: esclarecimentoAlerta.link || '',
        tipo_alerta: esclarecimentoAlerta.tipo_alerta,
        empresa_id: esclarecimentoEmpresa,
        force_generate: vigenciaForceGenerate,
      });
      // DAMA P0: Handle vigencia block
      if (res.data.bloqueado) {
        setVigenciaBloqueio(true);
        setVigenciaValidacao(prev => ({
          ...prev,
          bloqueios: res.data.vigencia_alertas || [],
          tem_bloqueio: true,
        }));
        toast.warning('Normas caducas/revogadas detectadas. Revise antes de gerar.');
        setEsclarecimentoGerando(false);
        return;
      }
      setEsclarecimentoTexto(res.data.texto);
      toast.success('Esclarecimento gerado com validação DAMA!');
    } catch (err) {
      console.error('Erro ao gerar esclarecimento:', err);
      toast.error('Erro ao gerar esclarecimento');
    } finally {
      setEsclarecimentoGerando(false);
    }
  };

  // DAMA P0: Validar vigência antes de gerar
  const validarVigenciaEsclarecimento = async () => {
    setVigenciaLoading(true);
    try {
      const res = await axios.post(`${API}/dama/vigencia/validar-esclarecimento`);
      setVigenciaValidacao(res.data);
      setVigenciaBloqueio(res.data.tem_bloqueio || false);
      if (res.data.tem_bloqueio) {
        toast.warning('DAMA: Normas caducas detectadas!');
      }
    } catch (err) {
      console.error('Erro na validação DAMA:', err);
    } finally {
      setVigenciaLoading(false);
    }
  };

  // Buscar medicamento em múltiplas fontes ANVISA
  const buscarMedicamentoAnvisa = async () => {
    if (!anvisaBuscaTermo.trim()) {
      toast.warning('Digite o nome do medicamento');
      return;
    }
    setAnvisaBuscaLoading(true);
    setAnvisaBuscaResultados(null);
    try {
      const res = await axios.get(`${API}/anvisa/buscar-medicamento`, { params: { q: anvisaBuscaTermo.trim() } });
      setAnvisaBuscaResultados(res.data);
      if (res.data.total > 0) {
        toast.success(`${res.data.total} resultado(s) encontrado(s) para "${anvisaBuscaTermo}"`);
      } else {
        toast.info(`Nenhum resultado para "${anvisaBuscaTermo}"`);
      }
    } catch (err) {
      console.error('Erro busca medicamento:', err);
      toast.error('Erro na busca de medicamento');
    } finally {
      setAnvisaBuscaLoading(false);
    }
  };


  // Highlight com <mark> amarelo (v65.3 - Match parcial correto)
  const highlightText = (text, highlight) => {
    if (!text) return '';
    if (!highlight || !highlight.trim()) return text;
    
    try {
      const textStr = String(text);
      const highlightLower = highlight.trim().toLowerCase();
      
      // Palavras do termo completo (3+ chars, sem preposições)
      const stopWords = ['de', 'do', 'da', 'dos', 'das', 'para', 'com', 'sem', 'por', 'sol', 'inj'];
      const todasPalavras = highlightLower.split(/\s+/).filter(t => t.length >= 3);
      const palavrasChave = todasPalavras.filter(t => !stopWords.includes(t));
      // Primeira palavra é sempre a mais importante (ex: "HEPARINA" em "HEPARINA SÓDICA BOVINA")
      const palavraPrincipal = palavrasChave[0] || todasPalavras[0] || '';
      
      if (!palavraPrincipal) return text;
      
      // Criar regex com todas as palavras
      const escapedAll = todasPalavras.map(t => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
      const regex = new RegExp(`(${escapedAll.join('|')})`, 'gi');
      
      const parts = textStr.split(regex);
      if (parts.length === 1) return text;
      
      return (
        <span>
          {parts.map((part, i) => {
            if (!part) return null;
            const partLower = part.toLowerCase();
            const isMatch = todasPalavras.some(t => partLower === t);
            
            if (isMatch) {
              // Palavra principal (ex: HEPARINA) → amarelo forte
              const isPrincipal = partLower === palavraPrincipal || palavrasChave.includes(partLower);
              if (isPrincipal) {
                return <mark key={`hl-${i}`} className="bg-yellow-300 px-0.5 font-black text-slate-900">{part}</mark>;
              }
              // Palavras secundárias (ex: SÓDICA, BOVINA) → azul suave
              return <mark key={`hl-${i}`} className="bg-blue-100 px-0.5 font-semibold text-blue-800">{part}</mark>;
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
                    <span className="inline-flex items-center gap-2">
                      {isLoading ? <Loader2 className="animate-spin" size={20}/> : <Search size={20}/>}
                      <span>{isLoading ? 'Buscando...' : 'Pesquisar'}</span>
                    </span>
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
                              (() => {
                                // Separar itens que contêm o termo de busca (mostrar primeiro)
                                const termoBusca = searchTerm ? searchTerm.toLowerCase().split(/\s+/).filter(p => p.length >= 3) : [];
                                let itensMatch = [];
                                let itensOutros = [];
                                if (termoBusca.length > 0) {
                                  bid.itens.forEach(item => {
                                    const desc = (item.descricao || '').toLowerCase();
                                    if (termoBusca.some(p => desc.includes(p))) {
                                      itensMatch.push(item);
                                    } else {
                                      itensOutros.push(item);
                                    }
                                  });
                                } else {
                                  itensOutros = bid.itens;
                                }
                                const totalItens = bid.itens.length;
                                const showAll = expandedItens[bid.id] === 'all';
                                return (
                                  <div>
                                    {/* Itens que contêm o termo de busca - sempre visíveis */}
                                    {itensMatch.length > 0 && (
                                      <div className="bg-emerald-50 border-b-2 border-emerald-300">
                                        <p className="px-4 py-2 text-xs font-black text-emerald-700 uppercase bg-emerald-100">
                                          {itensMatch.length} item(ns) com "{searchTerm}" (de {totalItens} itens totais)
                                        </p>
                                        <table className="w-full text-sm">
                                          <thead className="bg-emerald-100">
                                            <tr className="text-xs font-black text-emerald-600 uppercase tracking-wider">
                                              <th className="px-4 py-2 text-left">Item</th>
                                              <th className="px-4 py-2 text-left">Descricao</th>
                                              <th className="px-4 py-2 text-right">Qtd</th>
                                              <th className="px-4 py-2 text-right">Valor</th>
                                            </tr>
                                          </thead>
                                          <tbody className="divide-y divide-emerald-100">
                                            {itensMatch.map((item, idx) => (
                                              <tr key={`match-${bid.id}-${idx}`} className="bg-emerald-50/50">
                                                <td className="px-4 py-3 text-emerald-700 font-black">#{item.numero}</td>
                                                <td className="px-4 py-3 font-semibold text-slate-800">{highlightText(item.descricao, searchTerm)}</td>
                                                <td className="px-4 py-3 text-right font-bold">{item.quantidade} {item.unidade}</td>
                                                <td className="px-4 py-3 text-right font-black">{item.valor_total}</td>
                                              </tr>
                                            ))}
                                          </tbody>
                                        </table>
                                      </div>
                                    )}
                                    {/* Demais itens - colapsáveis */}
                                    {itensOutros.length > 0 && (
                                      <div>
                                        {(showAll || itensMatch.length === 0) ? (
                                          <table className="w-full text-sm">
                                            <thead className="bg-slate-100">
                                              <tr className="text-xs font-black text-slate-500 uppercase tracking-wider">
                                                <th className="px-4 py-2 text-left">Item</th>
                                                <th className="px-4 py-2 text-left">Descricao</th>
                                                <th className="px-4 py-2 text-right">Qtd</th>
                                                <th className="px-4 py-2 text-right">Valor</th>
                                              </tr>
                                            </thead>
                                            <tbody className="divide-y divide-slate-100">
                                              {(itensMatch.length === 0 ? itensOutros.slice(0, showAll ? itensOutros.length : 15) : itensOutros).map((item, idx) => (
                                                <tr key={`other-${bid.id}-${idx}`} className="hover:bg-slate-50">
                                                  <td className="px-4 py-3 text-blue-600 font-black">#{item.numero}</td>
                                                  <td className="px-4 py-3 font-semibold text-slate-700">{highlightText(item.descricao, searchTerm)}</td>
                                                  <td className="px-4 py-3 text-right font-bold">{item.quantidade} {item.unidade}</td>
                                                  <td className="px-4 py-3 text-right font-black">{item.valor_total}</td>
                                                </tr>
                                              ))}
                                            </tbody>
                                          </table>
                                        ) : null}
                                        {itensMatch.length > 0 && !showAll && (
                                          <button onClick={() => setExpandedItens(prev => ({...prev, [bid.id]: 'all'}))}
                                            className="w-full py-2 text-xs font-bold text-slate-500 hover:text-blue-600 hover:bg-blue-50 transition-all">
                                            Ver todos os {itensOutros.length} itens restantes
                                          </button>
                                        )}
                                        {itensMatch.length === 0 && !showAll && itensOutros.length > 15 && (
                                          <button onClick={() => setExpandedItens(prev => ({...prev, [bid.id]: 'all'}))}
                                            className="w-full py-2 text-xs font-bold text-slate-500 hover:text-blue-600 hover:bg-blue-50 transition-all">
                                            Ver todos os {itensOutros.length} itens (+{itensOutros.length - 15} restantes)
                                          </button>
                                        )}
                                      </div>
                                    )}
                                  </div>
                                );
                              })()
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
                          <span className="flex items-center gap-2"><Loader2 className="animate-spin" size={20}/> Extraindo...</span>
                        ) : (
                          <span className="flex items-center gap-2"><Radar size={20}/> Extrair Itens</span>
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
                      <span className="flex items-center gap-2"><Loader2 className="animate-spin" size={24}/> GERANDO PROPOSTA...</span>
                    ) : (
                      <span className="flex items-center gap-2"><Zap size={24}/> GERAR KIT LICITAÇÃO</span>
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
        <div id="tab-container-precos" data-testid="precos-tab" style={{ display: activeTab === 'precos' ? 'block' : 'none' }}>
          <div className="space-y-8">
            {/* Header */}
            <div className="text-center mb-8">
              <h2 className="text-4xl font-black text-slate-800 uppercase tracking-tight">Central de Preços</h2>
              <p className="text-slate-500 text-lg font-medium uppercase tracking-wider">Inteligência de Mercado</p>
            </div>
            
            {/* Barra de Pesquisa */}
            <div className="bg-white p-6 rounded-3xl shadow-xl border border-slate-200">
              <div className="flex gap-4">
                <div className="flex-grow relative">
                  <TrendingUp className="absolute left-4 top-1/2 -translate-y-1/2 text-emerald-500" size={24} />
                  <input 
                    type="text" 
                    data-testid="precos-search-input"
                    placeholder="Pesquisar preço histórico de medicamento..." 
                    className="w-full pl-14 pr-4 py-5 bg-slate-50 border-2 border-slate-200 rounded-xl text-lg font-semibold outline-none focus:border-emerald-500" 
                    value={precosTermo}
                    onChange={(e) => setPrecosTermo(e.target.value)}
                    onKeyPress={(e) => e.key === 'Enter' && buscarPrecos()}
                  />
                </div>
                <select 
                  data-testid="precos-uf-select"
                  className="py-4 px-3 bg-slate-50 border-2 border-slate-200 rounded-xl font-semibold text-base focus:border-emerald-500 outline-none cursor-pointer"
                  style={{ minWidth: '110px' }}
                  value={precosUF}
                  onChange={(e) => setPrecosUF(e.target.value)}
                >
                  <option value="">Todos UF</option>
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
                <select
                  data-testid="precos-meses-select"
                  className="py-4 px-3 bg-slate-50 border-2 border-slate-200 rounded-xl font-semibold text-base focus:border-emerald-500 outline-none cursor-pointer"
                  style={{ minWidth: '130px' }}
                  value={precosMeses}
                  onChange={(e) => setPrecosMeses(Number(e.target.value))}
                >
                  <option value={3}>3 meses</option>
                  <option value={6}>6 meses</option>
                  <option value={9}>9 meses</option>
                  <option value={12}>12 meses</option>
                  <option value={18}>18 meses</option>
                  <option value={24}>24 meses</option>
                </select>
                <button 
                  data-testid="precos-search-btn"
                  onClick={buscarPrecos}
                  disabled={loadingPrecos || !precosTermo.trim()}
                  className="bg-emerald-600 text-white px-10 rounded-xl font-black uppercase text-sm shadow-lg hover:bg-emerald-700 disabled:opacity-50 flex items-center gap-2"
                >
                  <span className="inline-flex items-center gap-2">
                    {loadingPrecos ? <Loader2 className="animate-spin" size={20}/> : <Search size={20}/>}
                    <span>Pesquisar</span>
                  </span>
                </button>
              </div>
            </div>
            
            {/* Big Numbers - Agregações Gerais */}
            {precosAgregacoes && precosAgregacoes.minimo > 0 && (
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="bg-emerald-50 p-8 rounded-3xl border-2 border-emerald-200 text-center">
                  <p className="text-sm font-black text-emerald-500 uppercase tracking-wider mb-2">Menor Preço</p>
                  <p className="text-4xl font-black text-emerald-700" data-testid="precos-minimo">
                    R$ {precosAgregacoes.minimo?.toLocaleString('pt-BR', { minimumFractionDigits: 2 }) || '0,00'}
                  </p>
                </div>
                <div className="bg-blue-50 p-8 rounded-3xl border-2 border-blue-200 text-center">
                  <p className="text-sm font-black text-blue-500 uppercase tracking-wider mb-2">Preço Médio</p>
                  <p className="text-4xl font-black text-blue-700" data-testid="precos-medio">
                    R$ {precosAgregacoes.medio?.toLocaleString('pt-BR', { minimumFractionDigits: 2 }) || '0,00'}
                  </p>
                </div>
                <div className="bg-red-50 p-8 rounded-3xl border-2 border-red-200 text-center">
                  <p className="text-sm font-black text-red-500 uppercase tracking-wider mb-2">Maior Preço</p>
                  <p className="text-4xl font-black text-red-700" data-testid="precos-maximo">
                    R$ {precosAgregacoes.maximo?.toLocaleString('pt-BR', { minimumFractionDigits: 2 }) || '0,00'}
                  </p>
                </div>
              </div>
            )}
            
            {/* Info de Resultados */}
            {precosTotalResultados > 0 && (
              <div className="flex items-center justify-between px-2">
                <p className="text-sm font-bold text-slate-600">
                  <CheckCircle size={16} className="inline mr-2 text-emerald-500"/>
                  <span className="text-2xl font-black text-slate-800" data-testid="precos-total">{precosTotalResultados}</span> registros encontrados para &ldquo;{precosTermo}&rdquo;
                  {precosApresentacoes.length > 1 && (
                    <span className="ml-3 text-xs bg-amber-100 text-amber-700 px-3 py-1 rounded-full font-black">
                      {precosApresentacoes.length} APRESENTACOES DISTINTAS
                    </span>
                  )}
                </p>
                <div className="flex items-center gap-3">
                  <p className="text-xs text-slate-400">
                    Fontes: PNCP + Base Local
                  </p>
                  <button
                    data-testid="precos-export-excel-btn"
                    onClick={() => {
                      const params = new URLSearchParams();
                      params.append('q', precosTermo);
                      if (precosUF) params.append('uf', precosUF);
                      params.append('limite', '200');
                      params.append('meses', precosMeses.toString());
                      window.open(`${API}/precos/export-excel?${params.toString()}`, '_blank');
                    }}
                    className="flex items-center gap-2 bg-emerald-600 text-white px-4 py-2 rounded-lg font-bold text-xs uppercase hover:bg-emerald-700 transition-colors shadow-md"
                  >
                    <FileDown size={16}/>
                    Exportar Excel
                  </button>
                </div>
              </div>
            )}
            
            {/* Loading */}
            {loadingPrecos && (
              <div className="py-20 text-center">
                <Loader2 className="animate-spin mx-auto text-emerald-500 mb-4" size={48}/>
                <p className="text-slate-400 font-bold uppercase tracking-wider">Buscando preços históricos...</p>
                <p className="text-xs text-slate-300 mt-2">Expandindo sinônimos e consultando PNCP</p>
              </div>
            )}
            
            {/* Resultados Agrupados por Apresentação */}
            {!loadingPrecos && precosApresentacoes.length > 0 && (
              <div className="space-y-4" data-testid="precos-apresentacoes">
                {precosApresentacoes.map((ap, apIdx) => (
                  <div key={`ap-${apIdx}`} className="bg-white rounded-2xl shadow-lg border border-slate-200 overflow-hidden">
                    {/* Header da Apresentação - Clicável */}
                    <button 
                      data-testid={`apresentacao-header-${apIdx}`}
                      onClick={() => setPrecosApresentacaoAberta(precosApresentacaoAberta === ap.nome ? null : ap.nome)}
                      className="w-full flex items-center justify-between px-6 py-4 hover:bg-slate-50 transition-colors"
                    >
                      <div className="flex items-center gap-4">
                        <div className={`w-3 h-3 rounded-full ${apIdx === 0 ? 'bg-emerald-500' : apIdx === 1 ? 'bg-blue-500' : 'bg-amber-500'}`}/>
                        <div className="text-left">
                          <h3 className="text-lg font-black text-slate-800 uppercase tracking-wide">{ap.nome}</h3>
                          <div className="flex items-center gap-2">
                            <p className="text-xs text-slate-400 font-semibold">{ap.total} registro{ap.total !== 1 ? 's' : ''}</p>
                            <a
                              href={`https://pncp.gov.br/app/editais?q=${encodeURIComponent(ap.nome.split(' ')[0])}&pagina=1`}
                              target="_blank"
                              rel="noopener noreferrer"
                              data-testid={`apresentacao-pncp-link-${apIdx}`}
                              onClick={(e) => e.stopPropagation()}
                              className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-blue-100 text-blue-700 hover:bg-blue-200 hover:text-blue-900 transition-colors"
                              title="Consultar no Portal PNCP"
                            >
                              PNCP <ExternalLink size={9}/>
                            </a>
                          </div>
                        </div>
                      </div>
                      <div className="flex items-center gap-5">
                        {/* Mini Gráfico de Tendência */}
                        {ap.tendencia && ap.tendencia.length >= 2 && (
                          <div className="w-[140px] h-[48px]" data-testid={`tendencia-chart-${apIdx}`}>
                            <ResponsiveContainer width="100%" height="100%">
                              <AreaChart data={ap.tendencia} margin={{ top: 2, right: 2, bottom: 2, left: 2 }}>
                                <defs>
                                  <linearGradient id={`grad-${apIdx}`} x1="0" y1="0" x2="0" y2="1">
                                    <stop offset="0%" stopColor={(() => { const t = ap.tendencia; const d = t[t.length-1].medio - t[0].medio; return d >= 0 ? '#ef4444' : '#10b981'; })()} stopOpacity={0.3}/>
                                    <stop offset="100%" stopColor={(() => { const t = ap.tendencia; const d = t[t.length-1].medio - t[0].medio; return d >= 0 ? '#ef4444' : '#10b981'; })()} stopOpacity={0.05}/>
                                  </linearGradient>
                                </defs>
                                <Tooltip 
                                  contentStyle={{ fontSize: '10px', padding: '4px 8px', borderRadius: '8px', border: '1px solid #e2e8f0' }}
                                  formatter={(v) => [`R$ ${Number(v).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}`, 'Médio']}
                                  labelFormatter={(l) => l}
                                />
                                <Area 
                                  type="monotone" 
                                  dataKey="medio" 
                                  stroke={(() => { const t = ap.tendencia; const d = t[t.length-1].medio - t[0].medio; return d >= 0 ? '#ef4444' : '#10b981'; })()}
                                  strokeWidth={2}
                                  fill={`url(#grad-${apIdx})`}
                                  dot={false}
                                />
                              </AreaChart>
                            </ResponsiveContainer>
                          </div>
                        )}
                        {/* Indicador de tendência */}
                        {ap.tendencia && ap.tendencia.length >= 2 && (() => {
                          const t = ap.tendencia;
                          const diff = t[t.length-1].medio - t[0].medio;
                          const pct = ((diff / t[0].medio) * 100).toFixed(1);
                          const isUp = diff >= 0;
                          return (
                            <div className={`text-center px-2 py-1 rounded-lg ${isUp ? 'bg-red-50' : 'bg-emerald-50'}`} data-testid={`tendencia-indicator-${apIdx}`}>
                              {isUp ? <TrendingUp size={14} className="mx-auto text-red-500"/> : <TrendingDown size={14} className="mx-auto text-emerald-500"/>}
                              <p className={`text-xs font-black ${isUp ? 'text-red-600' : 'text-emerald-600'}`}>{isUp ? '+' : ''}{pct}%</p>
                            </div>
                          );
                        })()}
                        <div className="text-right">
                          <p className="text-xs text-slate-400 font-bold uppercase">Min</p>
                          <p className="text-lg font-black text-emerald-600">R$ {ap.preco_minimo?.toLocaleString('pt-BR', { minimumFractionDigits: 2 })}</p>
                        </div>
                        <div className="text-right">
                          <p className="text-xs text-slate-400 font-bold uppercase">Médio</p>
                          <p className="text-lg font-black text-blue-600">R$ {ap.preco_medio?.toLocaleString('pt-BR', { minimumFractionDigits: 2 })}</p>
                        </div>
                        <div className="text-right">
                          <p className="text-xs text-slate-400 font-bold uppercase">Max</p>
                          <p className="text-lg font-black text-red-600">R$ {ap.preco_maximo?.toLocaleString('pt-BR', { minimumFractionDigits: 2 })}</p>
                        </div>
                        <ChevronDown size={20} className={`text-slate-400 transition-transform ${precosApresentacaoAberta === ap.nome ? 'rotate-180' : ''}`}/>
                      </div>
                    </button>
                    
                    {/* Gráfico Expandido + Tabela */}
                    {precosApresentacaoAberta === ap.nome && (
                      <div className="border-t border-slate-200">
                        {/* Gráfico grande quando expandido */}
                        {ap.tendencia && ap.tendencia.length >= 2 && (
                          <div className="px-6 py-4 bg-slate-50 border-b border-slate-200">
                            <div className="flex items-center justify-between mb-2">
                              <p className="text-xs font-black text-slate-500 uppercase tracking-wider">Tendência de Preço Médio por Mês</p>
                              {(() => {
                                const t = ap.tendencia;
                                const diff = t[t.length-1].medio - t[0].medio;
                                const pct = ((diff / t[0].medio) * 100).toFixed(1);
                                return (
                                  <p className={`text-xs font-black ${diff >= 0 ? 'text-red-600' : 'text-emerald-600'}`}>
                                    {diff >= 0 ? 'Tendência de alta' : 'Tendência de queda'}: {diff >= 0 ? '+' : ''}{pct}%
                                  </p>
                                );
                              })()}
                            </div>
                            <div className="h-[160px]" data-testid={`tendencia-chart-expanded-${apIdx}`}>
                              <ResponsiveContainer width="100%" height="100%">
                                <AreaChart data={ap.tendencia} margin={{ top: 5, right: 20, bottom: 5, left: 20 }}>
                                  <defs>
                                    <linearGradient id={`grad-exp-${apIdx}`} x1="0" y1="0" x2="0" y2="1">
                                      <stop offset="0%" stopColor="#3b82f6" stopOpacity={0.2}/>
                                      <stop offset="100%" stopColor="#3b82f6" stopOpacity={0.02}/>
                                    </linearGradient>
                                  </defs>
                                  <XAxis 
                                    dataKey="mes" 
                                    tick={{ fontSize: 10, fill: '#94a3b8' }}
                                    axisLine={{ stroke: '#e2e8f0' }}
                                    tickLine={false}
                                  />
                                  <YAxis 
                                    tick={{ fontSize: 10, fill: '#94a3b8' }}
                                    axisLine={false}
                                    tickLine={false}
                                    tickFormatter={(v) => `R$${v}`}
                                    width={65}
                                  />
                                  <Tooltip 
                                    contentStyle={{ fontSize: '11px', padding: '8px 12px', borderRadius: '10px', border: '1px solid #e2e8f0', boxShadow: '0 4px 12px rgba(0,0,0,0.08)' }}
                                    formatter={(v, name) => {
                                      const labels = { medio: 'Médio', min: 'Mínimo', max: 'Máximo' };
                                      return [`R$ ${Number(v).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}`, labels[name] || name];
                                    }}
                                    labelFormatter={(l) => `Mês: ${l}`}
                                  />
                                  <Area type="monotone" dataKey="max" stroke="#fbbf24" strokeWidth={1} fill="none" strokeDasharray="4 4" dot={false}/>
                                  <Area type="monotone" dataKey="medio" stroke="#3b82f6" strokeWidth={2.5} fill={`url(#grad-exp-${apIdx})`} dot={{ r: 3, fill: '#3b82f6', stroke: '#fff', strokeWidth: 2 }}/>
                                  <Area type="monotone" dataKey="min" stroke="#10b981" strokeWidth={1} fill="none" strokeDasharray="4 4" dot={false}/>
                                </AreaChart>
                              </ResponsiveContainer>
                            </div>
                          </div>
                        )}
                        {/* Tabela de itens */}
                        {ap.itens && (
                          <div>
                            <table className="w-full text-sm">
                              <thead className="bg-slate-50">
                                <tr className="text-xs font-black text-slate-400 uppercase tracking-wider">
                                  <th className="px-4 py-3 text-left">Órgão Comprador</th>
                                  <th className="px-4 py-3 text-left">UF</th>
                                  <th className="px-4 py-3 text-left">Descrição</th>
                                  <th className="px-4 py-3 text-right">Qtd</th>
                                  <th className="px-4 py-3 text-right">Valor Unitário</th>
                                  <th className="px-4 py-3 text-left">Data</th>
                                  <th className="px-4 py-3 text-left">Fonte</th>
                                </tr>
                              </thead>
                              <tbody className="divide-y divide-slate-100">
                                {ap.itens.map((item, idx) => (
                                  <tr key={`preco-${apIdx}-${idx}`} className="hover:bg-slate-50 transition-colors">
                                    <td className="px-4 py-3 font-semibold text-slate-700 max-w-[200px] truncate" title={item.orgao}>{item.orgao}</td>
                                    <td className="px-4 py-3 text-slate-500">{item.uf || '-'}</td>
                                    <td className="px-4 py-3 max-w-[280px] truncate text-slate-600" title={item.descricao}>{item.descricao?.replace(/<[^>]+>/g, ' ').replace(/&[a-z]+;/g, ' ')}</td>
                                    <td className="px-4 py-3 text-right font-bold text-slate-600">{item.quantidade} {item.unidade}</td>
                                    <td className="px-4 py-3 text-right font-black text-emerald-600">
                                      R$ {item.valor_unitario?.toLocaleString('pt-BR', { minimumFractionDigits: 2 }) || '0,00'}
                                    </td>
                                    <td className="px-4 py-3 text-slate-500 text-xs">{item.data_homologacao?.substring(0, 10) || '-'}</td>
                                    <td className="px-4 py-3">
                                      {(() => {
                                        const fonte = item.fonte || '';
                                        const np = item.numero_processo || '';
                                        let url = '';
                                        let label = fonte;
                                        
                                        // PNCP direto (cnpj/ano/seq)
                                        if (fonte === 'PNCP' && np.match(/^\d{10,}\/\d{4}\/\d+$/)) {
                                          url = `https://pncp.gov.br/app/editais/${np}`;
                                          label = 'PNCP';
                                        } else if (fonte.includes('PNCP') || fonte.includes('Portal Nacional')) {
                                          url = np ? `https://pncp.gov.br/app/editais?q=${encodeURIComponent(np.replace(/^PE\s*/i, ''))}` : 'https://pncp.gov.br/app/editais';
                                          label = 'PNCP';
                                        } else if (fonte.includes('Licitar Digital')) {
                                          url = 'https://licitardigital.com.br/';
                                          label = 'Licitar Digital';
                                        } else if (fonte.includes('ComprasNet')) {
                                          url = 'https://cnetmobile.estaleiro.serpro.gov.br/comprasnet-web/public/compras';
                                          label = 'ComprasNet';
                                        } else if (fonte === 'BNC') {
                                          url = 'https://bnc.org.br/';
                                          label = 'BNC';
                                        } else if (fonte.includes('BLL')) {
                                          url = 'https://bllcompras.com/';
                                          label = 'BLL Compras';
                                        }
                                        
                                        return url ? (
                                          <a 
                                            href={url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            data-testid={`preco-fonte-link-${apIdx}-${idx}`}
                                            className="inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-bold bg-blue-100 text-blue-700 hover:bg-blue-200 hover:text-blue-900 transition-colors cursor-pointer"
                                            title={`Abrir no ${label}${np ? ' - ' + np : ''}`}
                                          >
                                            {label} <ExternalLink size={11}/>
                                          </a>
                                        ) : (
                                          <span className="px-2 py-1 rounded-full text-xs font-bold bg-slate-100 text-slate-600">
                                            {fonte}
                                          </span>
                                        );
                                      })()}
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
            
            {/* Empty state quando tem resultados gerais mas sem apresentações */}
            {!loadingPrecos && precosTotalResultados === 0 && precosAgregacoes && (
              <div className="py-12 text-center text-slate-400 border-2 border-dashed border-slate-200 rounded-3xl">
                <Search size={36} className="mx-auto mb-3 opacity-50"/>
                <p className="font-black uppercase tracking-wider text-sm">Nenhum resultado relevante encontrado</p>
                <p className="text-xs mt-2">Tente outro termo ou verifique a ortografia</p>
              </div>
            )}
            
            {/* Empty State - Inicial */}
            {!loadingPrecos && precosResultados.length === 0 && !precosAgregacoes && (
              <div className="py-20 text-center text-slate-300 border-2 border-dashed border-slate-200 rounded-3xl">
                <TrendingUp size={48} className="mx-auto mb-4 opacity-50"/>
                <p className="font-black uppercase tracking-wider text-sm">Digite um medicamento e clique em Pesquisar</p>
                <p className="text-xs mt-2">Ex: Insulina, Canabidiol, Prolia, Denosumabe</p>
              </div>
            )}
          </div>
        </div>

        {/* ========== ABA JANELA ANVISA - SIMPLIFICADA v4 ========== */}
        <div id="tab-container-anvisa" data-testid="anvisa-dashboard" style={{ display: activeTab === 'anvisa' ? 'block' : 'none' }}>
          <div className="space-y-6">
            
            {/* Header + botões */}
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-2xl font-black text-slate-800 uppercase tracking-tight flex items-center gap-3">
                  <Shield size={28} className="text-red-500"/> JANELA ANVISA
                </h2>
                <p className="text-slate-400 text-xs font-medium mt-1">
                  Monitora desabastecimento e importação excepcional | ANVISA + DOU
                </p>
              </div>
              <div className="flex gap-2">
                <button data-testid="anvisa-atualizar-btn" onClick={atualizarAnvisa}
                  disabled={anvisaAtualizando}
                  className="flex items-center gap-2 px-4 py-2.5 bg-red-600 text-white rounded-xl font-bold text-sm hover:bg-red-700 transition-all disabled:opacity-50">
                  <span className="inline-flex items-center gap-2">
                    {anvisaAtualizando ? <Loader2 size={16} className="animate-spin"/> : <RefreshCw size={16}/>}
                    <span>{anvisaAtualizando ? 'Coletando...' : 'Atualizar'}</span>
                  </span>
                </button>
              </div>
            </div>

            {/* Campo de Busca de Medicamento */}
            <div className="bg-white rounded-2xl shadow-lg border-2 border-red-100 p-4" data-testid="anvisa-busca-medicamento">
              <div className="flex items-center gap-2 mb-3">
                <Search size={18} className="text-red-500"/>
                <span className="text-sm font-black text-slate-700 uppercase tracking-wide">Buscar Medicamento</span>
                <span className="text-[10px] text-slate-400 font-medium ml-1">DOU + CMED + Notícias + Legislação</span>
              </div>
              <div className="flex gap-2">
                <input
                  type="text"
                  data-testid="anvisa-busca-input"
                  value={anvisaBuscaTermo}
                  onChange={(e) => setAnvisaBuscaTermo(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && buscarMedicamentoAnvisa()}
                  onFocus={() => { if (anvisaBuscaResultados) setAnvisaBuscaTermo(''); }}
                  placeholder="Ex: Ravulizumabe, Epidiolex, Denosumabe..."
                  className="flex-1 px-4 py-3 bg-slate-50 border-2 border-slate-200 rounded-xl text-sm font-semibold text-slate-700 placeholder:text-slate-300 focus:border-red-400 focus:ring-2 focus:ring-red-100 outline-none transition-all"
                />
                <button
                  data-testid="anvisa-busca-btn"
                  onClick={buscarMedicamentoAnvisa}
                  disabled={anvisaBuscaLoading || !anvisaBuscaTermo.trim()}
                  className="px-6 py-3 bg-red-600 text-white rounded-xl font-black text-sm uppercase hover:bg-red-700 disabled:opacity-50 transition-all flex items-center gap-2"
                >
                  <span className="flex items-center gap-2">
                    {anvisaBuscaLoading ? <Loader2 size={16} className="animate-spin"/> : <Search size={16}/>}
                    <span>{anvisaBuscaLoading ? 'Buscando...' : 'Buscar'}</span>
                  </span>
                </button>
              </div>
            </div>

            {/* Resultados da Busca de Medicamento */}
            {anvisaBuscaLoading && (
              <div className="text-center py-10 bg-white rounded-2xl shadow border border-slate-100">
                <Loader2 size={36} className="animate-spin text-red-500 mx-auto mb-3"/>
                <p className="text-slate-500 font-bold text-sm">Consultando DOU, CMED, PNCP, Notícias ANVISA, Descontinuação...</p>
                <p className="text-slate-400 text-xs mt-1">Buscando em 6 fontes oficiais simultaneamente</p>
              </div>
            )}

            {anvisaBuscaResultados && !anvisaBuscaLoading && (
              <div className="bg-white rounded-2xl shadow-lg border border-slate-200 overflow-hidden" data-testid="anvisa-busca-resultados">
                {/* JANELA ABERTA Alert */}
                {anvisaBuscaResultados.janela_aberta && (
                  <div className="bg-red-600 px-5 py-3 flex items-center gap-3 animate-pulse" data-testid="janela-aberta-alert">
                    <AlertTriangle size={20} className="text-white"/>
                    <div className="flex flex-col">
                      <span className="text-white font-black text-sm uppercase">
                        JANELA ABERTA - Embasamento Legal para Esclarecimento Detectado
                      </span>
                      {anvisaBuscaResultados.motivo_janela && (
                        <span className="text-white/80 text-xs font-medium mt-0.5">
                          {anvisaBuscaResultados.motivo_janela}
                        </span>
                      )}
                    </div>
                  </div>
                )}

                {/* Header dos resultados */}
                <div className="bg-gradient-to-r from-red-600 to-red-700 px-5 py-3 flex items-center justify-between">
                  <div className="flex items-center gap-2 text-white">
                    <Pill size={18}/>
                    <span className="font-black text-sm uppercase">
                      {anvisaBuscaResultados.total} resultado(s) para "{anvisaBuscaResultados.medicamento_buscado}"
                    </span>
                    <span className="text-white/60 text-[10px] font-medium ml-2">filtro: {anvisaBuscaResultados.filtro_temporal || '>=2025'}</span>
                  </div>
                  <button onClick={() => setAnvisaBuscaResultados(null)} className="text-white/70 hover:text-white transition-colors">
                    <X size={18}/>
                  </button>
                </div>

                {/* Fontes consultadas */}
                <div className="px-5 py-2 bg-slate-50 border-b border-slate-100 flex flex-wrap gap-2">
                  {anvisaBuscaResultados.fontes_consultadas?.map((f, i) => (
                    <span key={i} className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-bold ${
                      f.status === 'ok' && f.total > 0 ? 'bg-emerald-100 text-emerald-700' :
                      f.status === 'ok' ? 'bg-slate-100 text-slate-500' :
                      'bg-red-100 text-red-600'
                    }`}>
                      {f.status === 'ok' ? <CheckCircle size={10}/> : <AlertCircle size={10}/>}
                      {f.nome}: {f.total}
                    </span>
                  ))}
                </div>

                {/* DAMA Análise Semântica */}
                {anvisaBuscaResultados.analise_dama?.aviso && (
                  <div data-testid="dama-analise-aviso" className={`px-5 py-2 border-b flex items-center gap-2 text-xs font-bold ${
                    anvisaBuscaResultados.analise_dama.impacto > 0
                      ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                      : 'bg-amber-50 border-amber-200 text-amber-800'
                  }`}>
                    {anvisaBuscaResultados.analise_dama.impacto > 0
                      ? <CheckCircle size={14} className="text-emerald-600 flex-shrink-0"/>
                      : <AlertCircle size={14} className="text-amber-600 flex-shrink-0"/>
                    }
                    <span>{anvisaBuscaResultados.analise_dama.aviso}</span>
                  </div>
                )}

                {/* Lista de resultados */}
                {anvisaBuscaResultados.total > 0 ? (
                  <div className="divide-y divide-slate-100 max-h-[500px] overflow-y-auto">
                    {anvisaBuscaResultados.resultados.map((r, idx) => (
                      <div key={idx} data-testid={`busca-resultado-${idx}`} className={`px-5 py-3 hover:bg-slate-50 transition-colors ${
                        r.janela_aberta_detectada ? 'bg-red-50 border-l-4 border-red-600' : ''
                      }`}>
                        <div className="flex items-start justify-between gap-3">
                          <div className="flex-1 min-w-0">
                            <div className="flex items-center gap-2 flex-wrap mb-1">
                              {/* JANELA ABERTA badge */}
                              {r.janela_aberta_detectada && (
                                <span className="px-2 py-0.5 rounded text-[10px] font-black bg-red-700 text-white animate-pulse" data-testid={`janela-aberta-badge-${idx}`}>
                                  JANELA ABERTA
                                </span>
                              )}
                              {/* RECENTE badge */}
                              {r.tag_recente && (
                                <span className="px-2 py-0.5 rounded text-[10px] font-black bg-emerald-600 text-white">
                                  RECENTE
                                </span>
                              )}
                              {/* ROTINA badge */}
                              {r.classificacao_dama === 'rotina' && (
                                <span className="px-2 py-0.5 rounded text-[10px] font-black bg-slate-400 text-white">
                                  ROTINA
                                </span>
                              )}
                              <span className={`px-2 py-0.5 rounded text-[10px] font-black uppercase ${
                                r.risco === 'ALTO' ? 'bg-red-600 text-white' :
                                r.risco === 'MÉDIO' ? 'bg-amber-500 text-white' :
                                'bg-slate-200 text-slate-600'
                              }`}>{r.risco}</span>
                              <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                r.tipo_alerta === 'importação excepcional' ? 'bg-purple-100 text-purple-700' :
                                r.tipo_alerta === 'desabastecimento' ? 'bg-red-100 text-red-700' :
                                r.tipo_alerta === 'decisão judicial' ? 'bg-blue-100 text-blue-700' :
                                r.tipo_alerta === 'regulamentação' ? 'bg-amber-100 text-amber-700' :
                                r.tipo_alerta === 'janela aberta' ? 'bg-red-100 text-red-700' :
                                r.tipo_alerta === 'dispensa' ? 'bg-orange-100 text-orange-700' :
                                r.tipo_alerta === 'descontinuação' ? 'bg-violet-100 text-violet-700' :
                                'bg-slate-100 text-slate-600'
                              }`}>{r.tipo_alerta || 'informativo'}</span>
                              <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                r.fonte_busca === 'DOU' ? 'bg-blue-100 text-blue-600' :
                                r.fonte_busca === 'CMED' ? 'bg-red-100 text-red-600' :
                                r.fonte_busca === 'Notícias ANVISA' ? 'bg-green-100 text-green-700' :
                                r.fonte_busca?.includes('PNCP') ? 'bg-indigo-100 text-indigo-700' :
                                r.fonte_busca?.includes('Descontinuação') ? 'bg-violet-100 text-violet-700' :
                                'bg-slate-100 text-slate-500'
                              }`}>{r.fonte_busca || r.fonte || 'GSM'}</span>
                              {r.data_publicacao && (
                                <span className="text-[10px] text-slate-400 font-medium">{r.data_publicacao}</span>
                              )}
                            </div>
                            <h4 className="text-sm font-bold text-slate-800 leading-snug">{r.titulo}</h4>
                            {r.descricao && (
                              <p className="text-xs text-slate-500 mt-1 line-clamp-2">{r.descricao?.replace(/<[^>]+>/g, ' ')}</p>
                            )}
                            {r.aviso_dama && (
                              <p className="text-[10px] text-amber-600 mt-1 font-semibold italic">{r.aviso_dama}</p>
                            )}
                          </div>
                          <div className="flex flex-col gap-1 flex-shrink-0">
                            {r.link && (
                              <a
                                href={r.link}
                                target="_blank"
                                rel="noopener noreferrer"
                                data-testid={`busca-link-${idx}`}
                                className="inline-flex items-center gap-1 px-3 py-1.5 bg-blue-600 text-white rounded-lg text-[11px] font-bold hover:bg-blue-700 transition-colors"
                              >
                                <ExternalLink size={12}/> Ver Documento
                              </a>
                            )}
                            <button
                              onClick={() => {
                                setEsclarecimentoAlerta({
                                  medicamento_detectado: r.medicamento_detectado || anvisaBuscaResultados.medicamento_buscado,
                                  principio_ativo: r.principio_ativo || anvisaBuscaResultados.medicamento_buscado,
                                  situacao: r.situacao || r.tipo_alerta || '',
                                  link: r.link || '',
                                  tipo_alerta: r.tipo_alerta || '',
                                });
                                setEsclarecimentoTexto('');
                                setEsclarecimentoEmpresa(companies.find(c => c.name)?.id || '');
                                setEsclarecimentoModal(true);
                                setVigenciaValidacao(null);
                                setVigenciaBloqueio(false);
                                setVigenciaForceGenerate(false);
                                validarVigenciaEsclarecimento();
                              }}
                              className="inline-flex items-center gap-1 px-3 py-1.5 bg-purple-600 text-white rounded-lg text-[11px] font-bold hover:bg-purple-700 transition-colors"
                            >
                              <FileText size={12}/> Esclarecimento
                            </button>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="py-10 text-center">
                    <Search size={32} className="text-slate-300 mx-auto mb-2"/>
                    <p className="text-slate-500 font-bold">Nenhum resultado encontrado</p>
                    <p className="text-slate-400 text-xs mt-1">Tente outro termo ou verifique a grafia</p>
                  </div>
                )}
              </div>
            )}

            {/* Resumo compacto */}
            {anvisaStats && (
              <div className="flex flex-wrap gap-3">
                <div className="bg-white px-4 py-2 rounded-xl shadow border border-slate-200 flex items-center gap-2">
                  <span className="text-lg font-black text-slate-800">{anvisaStats.total_alertas}</span>
                  <span className="text-[10px] font-bold text-slate-400 uppercase">Alertas</span>
                </div>
                <div className="bg-red-600 px-4 py-2 rounded-xl shadow flex items-center gap-2 text-white">
                  <span className="text-lg font-black">{anvisaStats.janelas_abertas || 0}</span>
                  <span className="text-[10px] font-bold uppercase opacity-90">Janelas Abertas</span>
                </div>
                <div className="bg-white px-4 py-2 rounded-xl shadow border border-red-200 flex items-center gap-2">
                  <span className="text-lg font-black text-red-600">{anvisaStats.risco_alto}</span>
                  <span className="text-[10px] font-bold text-red-400 uppercase">Risco Alto</span>
                </div>
                <div className="bg-white px-4 py-2 rounded-xl shadow border border-blue-200 flex items-center gap-2">
                  <span className="text-lg font-black text-blue-600">{anvisaStats.oportunidades_importacao}</span>
                  <span className="text-[10px] font-bold text-blue-400 uppercase">Importação</span>
                </div>
              </div>
            )}

            {/* ===== LISTA DE ALERTAS - FORMATO CARD SIMPLES ===== */}
            {anvisaLoading ? (
              <div className="text-center py-16">
                <Loader2 size={40} className="animate-spin text-red-500 mx-auto mb-4"/>
                <p className="text-slate-500 font-bold">Coletando dados ANVISA + DOU...</p>
              </div>
            ) : anvisaAlertas.length > 0 ? (
              <div className="space-y-3" data-testid="anvisa-lista">
                <p className="text-xs text-slate-400 font-bold uppercase tracking-wider">{anvisaAlertas.length} alertas | Ordenado por relevância</p>
                {anvisaAlertas.map((alerta, idx) => {
                  const med = alerta.medicamento_detectado || alerta.medicamento || '';
                  const pa = alerta.principio_ativo || '';
                  const janela = alerta.janela_importacao;
                  const indice = alerta.indice_oportunidade || 0;
                  // Use a clean, short name for search: first word if comma-separated, or PA if med is too long
                  let nomeBusca = med.includes(',') ? med.split(',')[0].trim() : med;
                  // If the name is very long (>40 chars) and PA is shorter, use PA
                  if (nomeBusca.length > 40 && pa && pa.length < nomeBusca.length && pa !== 'N/A') {
                    nomeBusca = pa;
                  }
                  
                  return (
                    <div key={idx} data-testid={`anvisa-alerta-${idx}`}
                      className={`bg-white rounded-2xl shadow-lg border-2 overflow-hidden transition-all hover:shadow-xl ${
                        janela ? 'border-red-400 bg-red-50/20' : indice >= 50 ? 'border-amber-300' : 'border-slate-200'
                      }`}
                    >
                      <div className="p-5">
                        <div className="flex items-start justify-between gap-4">
                          {/* Coluna principal - MEDICAMENTO EM DESTAQUE */}
                          <div className="flex-1 min-w-0">
                            {/* NOME DO MEDICAMENTO - O elemento mais importante */}
                            <div className="flex items-center gap-3 flex-wrap mb-2">
                              <h3 data-testid={`anvisa-med-nome-${idx}`} className="text-xl font-black text-slate-900 uppercase tracking-wide">
                                {nomeBusca}
                              </h3>
                              {janela && (
                                <span className="px-3 py-1 bg-red-600 text-white rounded-lg text-xs font-black animate-pulse shadow-md">
                                  JANELA ABERTA
                                </span>
                              )}
                              {!janela && indice >= 50 && (
                                <span className="px-2 py-0.5 bg-amber-100 text-amber-700 rounded text-[10px] font-black">
                                  MONITORAR
                                </span>
                              )}
                            </div>
                            
                            {/* Princípio ativo (se diferente do nome) */}
                            {pa && pa !== med && pa !== nomeBusca && (
                              <p className="text-sm text-blue-700 font-semibold mb-1">
                                Princípio Ativo: {pa}
                              </p>
                            )}
                            
                            {/* Situação */}
                            <p className="text-sm text-slate-600 mb-2">{alerta.situacao}</p>
                            
                            {/* Motivo da janela */}
                            {janela && alerta.motivo_janela && (
                              <p className="text-xs text-red-700 font-semibold bg-red-50 px-3 py-1.5 rounded-lg border border-red-200 mb-2">
                                {alerta.motivo_janela}
                              </p>
                            )}
                            
                            {/* Dados estruturados DOU */}
                            {(() => {
                              const re = alerta.numero_re && alerta.numero_re !== 'N/A' ? alerta.numero_re : '';
                              const proc = alerta.numero_processo_judicial && alerta.numero_processo_judicial !== 'N/A' ? alerta.numero_processo_judicial : '';
                              const org = alerta.orgao_destinatario && alerta.orgao_destinatario !== 'N/A' ? alerta.orgao_destinatario : '';
                              const qtd = alerta.quantidade_autorizada && alerta.quantidade_autorizada !== 'N/A' ? alerta.quantidade_autorizada : '';
                              if (!re && !proc && !org && !qtd) return null;
                              return (
                                <div className="flex flex-wrap gap-x-4 gap-y-1 mb-2 text-xs">
                                  {re && (
                                    <span className="text-blue-800 font-bold bg-blue-50 px-2 py-0.5 rounded border border-blue-200">
                                      RE nº {re}
                                    </span>
                                  )}
                                  {proc && (
                                    <span className="text-purple-800 font-bold bg-purple-50 px-2 py-0.5 rounded border border-purple-200">
                                      Processo: {proc}
                                    </span>
                                  )}
                                  {org && (
                                    <span className="text-slate-700 font-semibold">
                                      Dest: {org}
                                    </span>
                                  )}
                                  {qtd && (
                                    <span className="text-emerald-700 font-semibold">
                                      Qtd: {qtd}
                                    </span>
                                  )}
                                </div>
                              );
                            })()}
                            
                            {/* Tags compactas */}
                            <div className="flex flex-wrap gap-1.5">
                              <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                alerta.tipo_alerta === 'importação excepcional' || alerta.tipo_alerta === 'importacao_excepcional' ? 'bg-blue-500 text-white' :
                                alerta.tipo_alerta === 'decisão judicial' || alerta.tipo_alerta === 'decisao_judicial' ? 'bg-purple-500 text-white' :
                                alerta.tipo_alerta === 'desabastecimento' ? 'bg-red-100 text-red-700' :
                                alerta.tipo_alerta === 'interrupção fabricação' ? 'bg-red-100 text-red-700' :
                                alerta.tipo_alerta === 'recolhimento' ? 'bg-amber-100 text-amber-700' :
                                alerta.tipo_alerta === 'proibição' ? 'bg-red-100 text-red-700' :
                                'bg-slate-100 text-slate-500'
                              }`}>{alerta.tipo_alerta}</span>
                              <span className={`px-2 py-0.5 rounded-full text-[10px] font-black ${
                                alerta.risco === 'ALTO' ? 'bg-red-500 text-white' :
                                alerta.risco === 'MEDIO' ? 'bg-amber-500 text-white' : 'bg-green-100 text-green-700'
                              }`}>{alerta.risco}</span>
                              <span className="px-2 py-0.5 bg-slate-100 text-slate-500 rounded text-[10px] font-bold">{alerta.fonte || 'ANVISA'}</span>
                              {indice > 0 && (
                                <span className={`px-2 py-0.5 rounded text-[10px] font-black ${indice >= 70 ? 'bg-red-100 text-red-600' : indice >= 40 ? 'bg-amber-100 text-amber-600' : 'bg-slate-100 text-slate-400'}`}>
                                  {indice}%
                                </span>
                              )}
                            </div>
                          </div>
                          
                          {/* Coluna de ação - BOTÕES PRINCIPAIS */}
                          <div className="flex flex-col gap-2 items-end flex-shrink-0">
                            <button data-testid={`anvisa-buscar-${idx}`}
                              onClick={() => {
                                if (nomeBusca && nomeBusca !== 'N/A') {
                                  setSearchTerm(nomeBusca);
                                  setActiveTab('search');
                                  executarBusca(nomeBusca, '', '');
                                }
                              }}
                              className="px-5 py-3 bg-blue-600 text-white rounded-xl text-sm font-black hover:bg-blue-700 transition-all shadow-lg active:scale-95 flex items-center gap-2 whitespace-nowrap">
                              <Search size={16}/> Localizar Editais
                            </button>
                            {alerta.link && (
                              <a href={alerta.link} target="_blank" rel="noopener noreferrer"
                                data-testid={`anvisa-prova-${idx}`}
                                className="px-4 py-2 bg-amber-500 text-white rounded-xl text-xs font-black hover:bg-amber-600 transition-all inline-flex items-center gap-1.5 shadow">
                                <ExternalLink size={14}/> Ver Prova Documental
                              </a>
                            )}
                            <button data-testid={`anvisa-esclarecimento-${idx}`}
                              onClick={() => {
                                setEsclarecimentoAlerta(alerta);
                                setEsclarecimentoTexto('');
                                setEsclarecimentoEmpresa(companies.find(c => c.name)?.id || '');
                                setEsclarecimentoModal(true);
                                setVigenciaValidacao(null);
                                setVigenciaBloqueio(false);
                                setVigenciaForceGenerate(false);
                                validarVigenciaEsclarecimento();
                              }}
                              className="px-4 py-2 bg-purple-600 text-white rounded-xl text-xs font-black hover:bg-purple-700 transition-all inline-flex items-center gap-1.5 shadow">
                              <FileText size={14}/> Gerar Esclarecimento
                            </button>
                          </div>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="text-center py-16 bg-white rounded-2xl shadow border border-slate-200">
                <Pill size={48} className="text-slate-300 mx-auto mb-4"/>
                <p className="text-slate-500 font-bold text-lg">Nenhum alerta encontrado</p>
                <p className="text-slate-400 text-sm mt-2">Clique em "Atualizar" para coletar dados da ANVISA e DOU</p>
              </div>
            )}
          </div>
        </div>

        {/* ===== MODAL GERAR ESCLARECIMENTO ===== */}
        {esclarecimentoModal && esclarecimentoAlerta && (
          <div className="fixed inset-0 bg-black/70 z-50 flex items-center justify-center p-4" data-testid="esclarecimento-modal">
            <div className="bg-white rounded-3xl shadow-2xl w-full max-w-3xl max-h-[90vh] overflow-auto">
              <div className="p-8 space-y-6">
                {/* Header */}
                <div className="flex justify-between items-start">
                  <div>
                    <h2 className="text-xl font-black text-slate-800 uppercase flex items-center gap-3">
                      <FileText size={24} className="text-purple-600"/> Gerar Esclarecimento
                    </h2>
                    <p className="text-sm text-slate-500 mt-1">
                      Texto técnico para informar órgão público sobre desabastecimento
                    </p>
                  </div>
                  <button onClick={() => setEsclarecimentoModal(false)} className="text-slate-400 hover:text-slate-600">
                    <X size={28}/>
                  </button>
                </div>

                {/* Medicamento info */}
                <div className="bg-red-50 p-4 rounded-2xl border border-red-200">
                  <p className="text-xs font-bold text-red-400 uppercase mb-1">Medicamento em Desabastecimento</p>
                  <p className="text-lg font-black text-slate-800 uppercase">
                    {esclarecimentoAlerta.medicamento_detectado || esclarecimentoAlerta.medicamento}
                  </p>
                  {esclarecimentoAlerta.principio_ativo && (
                    <p className="text-sm text-blue-700 font-semibold">PA: {esclarecimentoAlerta.principio_ativo}</p>
                  )}
                  <p className="text-sm text-slate-600 mt-1">{esclarecimentoAlerta.situacao}</p>
                  {esclarecimentoAlerta.link && (
                    <a href={esclarecimentoAlerta.link} target="_blank" rel="noopener noreferrer"
                      className="text-xs text-blue-600 hover:underline mt-1 inline-flex items-center gap-1">
                      <ExternalLink size={12}/> Publicação oficial
                    </a>
                  )}
                </div>

                {/* Seleção de empresa */}
                <div>
                  <label className="text-sm font-black text-slate-500 uppercase flex items-center gap-2 mb-2">
                    <Building size={16}/> Empresa Proponente
                  </label>
                  <select 
                    data-testid="esclarecimento-empresa-select"
                    value={esclarecimentoEmpresa}
                    onChange={(e) => setEsclarecimentoEmpresa(e.target.value)}
                    className="w-full py-3 px-4 border-2 rounded-xl focus:border-purple-500 outline-none font-semibold"
                  >
                    <option value="">Selecione uma empresa...</option>
                    {companies.filter(c => c.name).map(c => (
                      <option key={c.id} value={c.id}>{c.name} — {c.cnpj}</option>
                    ))}
                  </select>
                </div>

                {/* DAMA P0: Painel de Validação de Vigência */}
                <div data-testid="dama-vigencia-panel" className="rounded-2xl border-2 overflow-hidden">
                  <div className={`px-4 py-3 flex items-center justify-between ${
                    vigenciaLoading ? 'bg-slate-50 border-slate-200' :
                    vigenciaBloqueio ? 'bg-red-50 border-red-300' :
                    vigenciaValidacao ? 'bg-emerald-50 border-emerald-300' :
                    'bg-slate-50 border-slate-200'
                  }`}>
                    <div className="flex items-center gap-2">
                      <Shield size={18} className={
                        vigenciaLoading ? 'text-slate-400 animate-pulse' :
                        vigenciaBloqueio ? 'text-red-600' :
                        vigenciaValidacao ? 'text-emerald-600' :
                        'text-slate-400'
                      }/>
                      <span className="text-sm font-black uppercase tracking-wide">
                        DAMA - Validação de Vigência
                      </span>
                    </div>
                    <div className="flex items-center">
                      {vigenciaLoading && (
                        <Loader2 size={16} className="animate-spin text-slate-500"/>
                      )}
                      {!vigenciaLoading && vigenciaValidacao && (
                        <span className={`text-xs font-black px-2 py-0.5 rounded-full ${
                          vigenciaBloqueio ? 'bg-red-600 text-white' : 'bg-emerald-600 text-white'
                        }`}>
                          {vigenciaBloqueio ? 'BLOQUEIO' : 'APROVADO'}
                        </span>
                      )}
                    </div>
                  </div>
                  
                  {vigenciaLoading && (
                    <div className="p-4 bg-white text-center">
                      <p className="text-xs text-slate-500">Verificando vigência das resoluções CMED...</p>
                    </div>
                  )}
                  
                  {!vigenciaLoading && vigenciaValidacao && (
                    <div className="p-4 bg-white space-y-3">
                      {/* Stats */}
                      {vigenciaValidacao.stats && (
                        <div className="flex flex-wrap gap-2">
                          <span className="px-2 py-1 bg-emerald-100 text-emerald-700 rounded text-xs font-bold">
                            {vigenciaValidacao.stats.vigentes || 0} Vigentes
                          </span>
                          <span className="px-2 py-1 bg-amber-100 text-amber-700 rounded text-xs font-bold">
                            {vigenciaValidacao.stats.vigentes_com_alteracoes || 0} Com Alterações
                          </span>
                          <span className="px-2 py-1 bg-red-100 text-red-700 rounded text-xs font-bold">
                            {vigenciaValidacao.stats.caducas || 0} Caducas
                          </span>
                          <span className="px-2 py-1 bg-slate-100 text-slate-600 rounded text-xs font-bold">
                            {vigenciaValidacao.stats.revogadas || 0} Revogadas
                          </span>
                        </div>
                      )}

                      {/* Validation results */}
                      {vigenciaValidacao.validacao && vigenciaValidacao.validacao.map((v, i) => (
                        <div key={i} data-testid={`vigencia-check-${i}`}
                          className={`flex items-start gap-2 p-2 rounded-lg text-xs ${
                            !v.encontrada ? 'bg-slate-50 text-slate-500' :
                            v.pode_usar ? 'bg-emerald-50 text-emerald-800' :
                            'bg-red-50 text-red-800'
                          }`}>
                          {!v.encontrada ? (
                            <AlertCircle size={14} className="text-slate-400 mt-0.5 flex-shrink-0"/>
                          ) : v.pode_usar ? (
                            <CheckCircle size={14} className="text-emerald-600 mt-0.5 flex-shrink-0"/>
                          ) : (
                            <AlertTriangle size={14} className="text-red-600 mt-0.5 flex-shrink-0"/>
                          )}
                          <div>
                            <span className="font-bold">{v.referencia_buscada}</span>
                            <span className={`ml-2 px-1.5 py-0.5 rounded text-[10px] font-black ${
                              v.status === 'vigente' ? 'bg-emerald-200 text-emerald-800' :
                              v.status === 'vigente com alterações' ? 'bg-amber-200 text-amber-800' :
                              v.status === 'caduca' ? 'bg-red-200 text-red-800' :
                              v.status === 'revogada' ? 'bg-red-300 text-red-900' :
                              'bg-slate-200 text-slate-600'
                            }`}>{v.status?.toUpperCase() || 'N/A'}</span>
                            {v.alerta && <p className="mt-1 text-[11px] opacity-80">{v.alerta}</p>}
                          </div>
                        </div>
                      ))}

                      {/* Bloqueio warning + override */}
                      {vigenciaBloqueio && (
                        <div className="bg-red-100 border border-red-300 p-3 rounded-xl space-y-2">
                          <p className="text-xs font-bold text-red-800 flex items-center gap-1">
                            <AlertTriangle size={14}/> Normas caducas/revogadas detectadas
                          </p>
                          <p className="text-[11px] text-red-700">
                            O sistema identificou normas que não estão mais vigentes. 
                            O texto gerado usará APENAS normas válidas, mas recomendamos revisão.
                          </p>
                          <label className="flex items-center gap-2 cursor-pointer">
                            <input 
                              type="checkbox"
                              data-testid="vigencia-force-checkbox"
                              checked={vigenciaForceGenerate}
                              onChange={(e) => setVigenciaForceGenerate(e.target.checked)}
                              className="w-4 h-4 rounded border-red-300 text-red-600 focus:ring-red-500"
                            />
                            <span className="text-xs font-bold text-red-800">
                              Estou ciente e desejo gerar mesmo assim
                            </span>
                          </label>
                        </div>
                      )}
                    </div>
                  )}
                </div>

                {/* Botão gerar */}
                <button 
                  data-testid="esclarecimento-gerar-btn"
                  onClick={gerarEsclarecimento}
                  disabled={esclarecimentoGerando || !esclarecimentoEmpresa || vigenciaLoading || (vigenciaBloqueio && !vigenciaForceGenerate)}
                  className={`w-full py-4 rounded-xl font-black uppercase flex items-center justify-center gap-3 transition-all ${
                    vigenciaBloqueio && !vigenciaForceGenerate 
                      ? 'bg-red-200 text-red-500 cursor-not-allowed' 
                      : 'bg-purple-600 text-white hover:bg-purple-700 disabled:opacity-50'
                  }`}
                >
                  {esclarecimentoGerando ? (
                    <span className="flex items-center gap-2"><Loader2 size={20} className="animate-spin"/> Gerando com IA + DAMA...</span>
                  ) : vigenciaBloqueio && !vigenciaForceGenerate ? (
                    <span className="flex items-center gap-2"><Shield size={20}/> Bloqueado - Marque a caixa para prosseguir</span>
                  ) : (
                    <span className="flex items-center gap-2"><Zap size={20}/> Gerar Texto de Esclarecimento</span>
                  )}
                </button>

                {/* Texto gerado */}
                {esclarecimentoTexto && (
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <p className="text-sm font-black text-emerald-600 uppercase flex items-center gap-2">
                        <CheckCircle size={16}/> Esclarecimento Gerado
                      </p>
                      <button 
                        data-testid="esclarecimento-copiar-btn"
                        onClick={() => {
                          navigator.clipboard.writeText(esclarecimentoTexto);
                          toast.success('Texto copiado!');
                        }}
                        className="px-4 py-2 bg-blue-600 text-white rounded-lg text-xs font-bold hover:bg-blue-700 flex items-center gap-1"
                      >
                        <Copy size={14}/> Copiar Texto
                      </button>
                    </div>
                    <div className="bg-slate-50 p-6 rounded-2xl border border-slate-200 max-h-96 overflow-auto">
                      <pre className="text-sm text-slate-700 whitespace-pre-wrap font-sans leading-relaxed" data-testid="esclarecimento-texto">
                        {esclarecimentoTexto}
                      </pre>
                    </div>
                    {esclarecimentoAlerta.link && (
                      <div className="bg-amber-50 p-4 rounded-xl border border-amber-200">
                        <p className="text-xs font-bold text-amber-700 uppercase mb-1">Prova Documental (anexar ao processo)</p>
                        <a href={esclarecimentoAlerta.link} target="_blank" rel="noopener noreferrer"
                          className="text-sm text-blue-700 hover:underline font-semibold flex items-center gap-1">
                          <ExternalLink size={14}/> {esclarecimentoAlerta.link}
                        </a>
                      </div>
                    )}
                  </div>
                )}

                {/* Fechar */}
                <button 
                  onClick={() => setEsclarecimentoModal(false)}
                  className="w-full py-3 bg-slate-200 text-slate-600 rounded-xl font-bold uppercase hover:bg-slate-300"
                >
                  Fechar
                </button>
              </div>
            </div>
          </div>
        )}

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
