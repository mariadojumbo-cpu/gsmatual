import React, { useState, useEffect, useCallback } from 'react';
import { 
  Search, ListChecks, Trash2, Plus, Mail, Download, Database, 
  Zap, ShieldCheck, TrendingUp, Activity, Globe, FileDown, Upload, 
  FileArchive, X, Scale, Settings, Building, ChevronRight, MapPin, 
  Hash, Tag, Clock, CheckCircle, RefreshCw, User, PenTool, Radar, BriefcaseBusiness,
  Loader2, AlertCircle, ExternalLink
} from 'lucide-react';
import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function App() {
  const [activeTab, setActiveTab] = useState('search'); 
  const [searchTerm, setSearchTerm] = useState('');
  const [searchCity, setSearchCity] = useState('');
  const [selectedUF, setSelectedUF] = useState('');
  const [selectedListId, setSelectedListId] = useState(null);
  const [damaStep, setDamaStep] = useState('upload');

  // Estados de busca
  const [results, setResults] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [searchError, setSearchError] = useState(null);
  const [totalResults, setTotalResults] = useState(0);

  // Estados de Listas (persistidas no backend)
  const [userLists, setUserLists] = useState([]);
  const [loadingListas, setLoadingListas] = useState(false);
  const [showNewListForm, setShowNewListForm] = useState(false);
  const [newListName, setNewListName] = useState('');
  const [newListKeywords, setNewListKeywords] = useState('');

  // Estados de Radares
  const [alertRadares, setAlertRadares] = useState([]);
  const [loadingRadares, setLoadingRadares] = useState(false);
  const [showNewRadarForm, setShowNewRadarForm] = useState(false);
  const [newRadarName, setNewRadarName] = useState('');
  const [newRadarTerms, setNewRadarTerms] = useState('');
  const [newRadarEmail, setNewRadarEmail] = useState('');
  const [newRadarFreq, setNewRadarFreq] = useState('24h');

  // Estados de Preços
  const [precosTerm, setPrecosTerm] = useState('');
  const [precosResults, setPrecosResults] = useState([]);
  const [loadingPrecos, setLoadingPrecos] = useState(false);

  // Estados de DAMA IA
  const [editalFile, setEditalFile] = useState(null);
  const [timbradoFile, setTimbradoFile] = useState(null);
  const [damaProcessing, setDamaProcessing] = useState(false);
  const [damaResult, setDamaResult] = useState(null);

  // Carregar dados iniciais
  useEffect(() => {
    carregarListas();
    carregarRadares();
  }, []);

  // ============== HIGHLIGHT DE TERMOS ==============
  const highlightText = (text, highlight) => {
    if (!text) return '';
    if (!highlight || !highlight.trim()) return text;
    
    try {
      const terms = highlight.split(',').map(t => t.trim()).filter(Boolean);
      let result = text;
      
      terms.forEach(term => {
        const regex = new RegExp(`(${term})`, 'gi');
        result = result.replace(regex, '<<<MARK>>>$1<<<ENDMARK>>>');
      });
      
      const parts = result.split(/(<<<MARK>>>|<<<ENDMARK>>>)/);
      let inMark = false;
      
      return (
        <span>
          {parts.map((part, i) => {
            if (part === '<<<MARK>>>') {
              inMark = true;
              return null;
            }
            if (part === '<<<ENDMARK>>>') {
              inMark = false;
              return null;
            }
            if (inMark) {
              return <mark key={i} className="bg-yellow-300 px-1 font-black">{part}</mark>;
            }
            return part;
          })}
        </span>
      );
    } catch {
      return text;
    }
  };

  // ============== FUNÇÕES DE LISTAS ==============
  const carregarListas = async () => {
    setLoadingListas(true);
    try {
      const response = await axios.get(`${API}/listas`);
      const listasBackend = response.data.listas || [];
      
      const listasFormatadas = listasBackend.map(l => ({
        id: l.id,
        name: l.nome,
        keywords: (l.medicamentos || []).join(', ')
      }));
      
      // Preencher slots vazios até 10
      const listasCompletas = [...listasFormatadas];
      for (let i = listasFormatadas.length; i < 10; i++) {
        listasCompletas.push({
          id: `placeholder_${i}`,
          name: `Lista ${i + 1}`,
          keywords: '',
          isPlaceholder: true
        });
      }
      
      setUserLists(listasCompletas);
    } catch (error) {
      console.error('Erro ao carregar listas:', error);
      setUserLists([
        { id: 'u1', name: 'Lista Paloma', keywords: 'insulina, seringa, agulha' },
        { id: 'u2', name: 'Lista Claudio', keywords: 'canabidiol, prolia, denosumabe' }
      ]);
    } finally {
      setLoadingListas(false);
    }
  };

  const criarLista = async () => {
    if (!newListName.trim()) return;
    
    try {
      const medicamentos = newListKeywords.split(',').map(k => k.trim()).filter(Boolean);
      await axios.post(`${API}/listas`, { nome: newListName, medicamentos });
      setShowNewListForm(false);
      setNewListName('');
      setNewListKeywords('');
      carregarListas();
    } catch (error) {
      console.error('Erro ao criar lista:', error);
      alert(error.response?.data?.detail || 'Erro ao criar lista');
    }
  };

  const deletarLista = async (listaId) => {
    if (!window.confirm('Tem certeza que deseja deletar esta lista?')) return;
    try {
      await axios.delete(`${API}/listas/${listaId}`);
      carregarListas();
    } catch (error) {
      console.error('Erro ao deletar lista:', error);
    }
  };

  // ============== FUNÇÕES DE RADARES ==============
  const carregarRadares = async () => {
    setLoadingRadares(true);
    try {
      const response = await axios.get(`${API}/radares`);
      const radaresBackend = response.data.radares || [];
      
      const radaresFormatados = radaresBackend.map(r => ({
        id: r.id,
        name: r.nome,
        email: r.email,
        freq: r.frequencia,
        terms: r.termos
      }));
      
      setAlertRadares(radaresFormatados);
    } catch (error) {
      console.error('Erro ao carregar radares:', error);
      setAlertRadares([
        { id: 'r1', name: 'Monitoramento Comercial', email: 'claudio@gruposmartmedical.com.br', freq: '8h', terms: 'canabidiol, judicial' }
      ]);
    } finally {
      setLoadingRadares(false);
    }
  };

  const criarRadar = async () => {
    if (!newRadarName.trim() || !newRadarEmail.trim()) return;
    
    try {
      await axios.post(`${API}/radares`, {
        nome: newRadarName,
        email: newRadarEmail,
        termos: newRadarTerms,
        frequencia: newRadarFreq
      });
      
      setShowNewRadarForm(false);
      setNewRadarName('');
      setNewRadarTerms('');
      setNewRadarEmail('');
      setNewRadarFreq('24h');
      carregarRadares();
    } catch (error) {
      console.error('Erro ao criar radar:', error);
      alert(error.response?.data?.detail || 'Erro ao criar radar');
    }
  };

  const atualizarRadar = async (radarId, data) => {
    try {
      await axios.put(`${API}/radares/${radarId}`, data);
      carregarRadares();
    } catch (error) {
      console.error('Erro ao atualizar radar:', error);
    }
  };

  const deletarRadar = async (radarId) => {
    if (!window.confirm('Tem certeza que deseja deletar este radar?')) return;
    try {
      await axios.delete(`${API}/radares/${radarId}`);
      carregarRadares();
    } catch (error) {
      console.error('Erro ao deletar radar:', error);
    }
  };

  // ============== FUNÇÕES DE BUSCA ==============
  const executarBusca = useCallback(async (termo, cidade, uf) => {
    if (!termo && !cidade) return;
    
    setIsLoading(true);
    setSearchError(null);
    
    try {
      const params = new URLSearchParams();
      if (termo) params.append('q', termo);
      if (cidade) params.append('municipio', cidade);
      if (uf) params.append('estados', uf);
      params.append('limit', '50');
      
      const response = await axios.get(`${API}/search/local?${params.toString()}`);
      
      // Processar resultados para formato v26.1
      const resultadosProcessados = (response.data.resultados || []).map(edital => ({
        id: edital.id || edital.hash_dedup || `${Date.now()}-${Math.random()}`,
        uasg: edital.uasg || edital.cnpj_orgao || 'N/A',
        portal: edital.fonte || 'PNCP',
        licitacao_num: edital.numero_processo || edital.numero_licitacao || 'N/A',
        orgao: edital.orgao || 'Órgão não informado',
        cidade: edital.municipio || '',
        uf: edital.uf || '',
        objeto: edital.objeto || edital.medicamento || 'Objeto não informado',
        data_pub: edital.data_publicacao ? new Date(edital.data_publicacao).toLocaleDateString('pt-BR') : '',
        data_limite: edital.data_abertura ? new Date(edital.data_abertura).toLocaleString('pt-BR') : '',
        valor_total: edital.valor_total ? `R$ ${Number(edital.valor_total).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}` : 'A definir',
        link_portal: edital.link_edital || edital.link_pncp || '#',
        status: edital.status_oportunidade || 'ATIVA',
        itens: (edital.itens || []).map((item, idx) => ({
          id: item.numero_item || String(idx + 1),
          desc: item.descricao || item.nome || 'Item sem descrição',
          qtd: item.quantidade || '-',
          unit: item.valor_unitario ? `R$ ${Number(item.valor_unitario).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}` : '-',
          total: item.valor_total ? `R$ ${Number(item.valor_total).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}` : '-'
        }))
      }));
      
      setResults(resultadosProcessados);
      setTotalResults(response.data.total || resultadosProcessados.length);
    } catch (error) {
      console.error('Erro na busca:', error);
      setSearchError('Erro ao buscar editais. Tente novamente.');
      setResults([]);
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Regra de Higiene: Selecionar lista limpa busca manual
  const handleSelectQuickList = (list) => {
    if (list.isPlaceholder || !list.keywords) return;
    
    setSelectedListId(list.id);
    setSearchTerm(list.keywords);
    setSearchCity("");
    setSelectedUF("");
    setActiveTab('search');
    
    // Executar busca automaticamente
    executarBusca(list.keywords, "", "");
  };

  // Regra de Higiene: Digitar manual desmarca a lista
  const handleManualTyping = (val) => {
    setSearchTerm(val);
    if (val !== "") setSelectedListId(null);
  };

  const handleSearchSubmit = (e) => {
    e?.preventDefault();
    executarBusca(searchTerm, searchCity, selectedUF);
  };

  // ============== FUNÇÕES DE PREÇOS ==============
  const buscarPrecos = async () => {
    if (!precosTerm.trim()) return;
    
    setLoadingPrecos(true);
    try {
      const response = await axios.get(`${API}/precos/search?q=${encodeURIComponent(precosTerm)}`);
      setPrecosResults(response.data.resultados || []);
    } catch (error) {
      console.error('Erro ao buscar preços:', error);
      setPrecosResults([]);
    } finally {
      setLoadingPrecos(false);
    }
  };

  // ============== FUNÇÕES DAMA IA ==============
  const handleEditalUpload = (e) => {
    const file = e.target.files?.[0];
    if (file && file.type === 'application/pdf') {
      setEditalFile(file);
    }
  };

  const handleTimbradoUpload = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      setTimbradoFile(file);
    }
  };

  const processarDama = async () => {
    if (!editalFile || !timbradoFile) {
      alert('Por favor, selecione os dois arquivos (PDF do Edital e DOCX do Timbrado)');
      return;
    }
    
    setDamaProcessing(true);
    
    try {
      const formData = new FormData();
      formData.append('edital', editalFile);
      formData.append('timbrado', timbradoFile);
      
      const response = await axios.post(`${API}/dama/process`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        responseType: 'blob'
      });
      
      const blob = new Blob([response.data], { type: 'application/zip' });
      const url = window.URL.createObjectURL(blob);
      setDamaResult(url);
      setDamaStep('success');
    } catch (error) {
      console.error('Erro no processamento DAMA:', error);
      alert('Erro ao processar documentos. Tente novamente.');
    } finally {
      setDamaProcessing(false);
    }
  };

  const baixarKitDama = () => {
    if (damaResult) {
      const link = document.createElement('a');
      link.href = damaResult;
      link.download = 'kit_licitacao_gsm.zip';
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    }
  };

  const resetarDama = () => {
    setDamaStep('upload');
    setEditalFile(null);
    setTimbradoFile(null);
    setDamaResult(null);
  };

  return (
    <div className="min-h-screen bg-[#F1F5F9] font-sans text-slate-900 flex flex-col text-[16px]">
      {/* HEADER v26.1 */}
      <header className="bg-[#0F172A] text-white p-6 sticky top-0 z-50 shadow-2xl border-b-4 border-blue-600 text-left">
        <div className="max-w-7xl mx-auto flex justify-between items-center text-left">
          <div className="flex items-center gap-10">
            <div className="bg-white p-3 rounded-2xl shadow-xl flex items-center justify-center transform hover:scale-105 transition-all">
               <span className="text-2xl font-black text-blue-600">GSM</span>
            </div>
            <div className="hidden lg:block text-left">
              <h1 className="text-2xl font-black uppercase italic text-indigo-400 leading-none">Buscador GSM</h1>
              <p className="text-[10px] text-emerald-400 font-bold uppercase tracking-[0.2em] mt-1 flex items-center gap-2">
                <ShieldCheck size={16}/> v26.1 - Reconstituição Integral v10
              </p>
            </div>
          </div>
          <nav className="flex bg-slate-800 p-1.5 rounded-2xl border border-slate-700 shadow-inner overflow-x-auto">
            <button onClick={() => setActiveTab('search')} className={`px-5 py-3 rounded-xl text-[10px] font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'search' ? 'bg-blue-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`} data-testid="tab-pesquisa"><Search size={24}/> Pesquisa</button>
            <button onClick={() => setActiveTab('lists')} className={`px-5 py-3 rounded-xl text-[10px] font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'lists' ? 'bg-indigo-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`} data-testid="tab-listas"><ListChecks size={24}/> Minhas Listas</button>
            <button onClick={() => setActiveTab('radar')} className={`px-5 py-3 rounded-xl text-[10px] font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'radar' ? 'bg-emerald-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`} data-testid="tab-radares"><Radar size={24}/> Radares</button>
            <button onClick={() => setActiveTab('precos')} className={`px-5 py-3 rounded-xl text-[10px] font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'precos' ? 'bg-amber-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`} data-testid="tab-precos"><TrendingUp size={24}/> Preços</button>
            <button onClick={() => setActiveTab('dama')} className={`px-5 py-3 rounded-xl text-[10px] font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'dama' ? 'bg-purple-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`} data-testid="tab-dama"><Zap size={24}/> DAMA IA</button>
            <button className="px-4 py-3 text-slate-400 hover:text-white transition-all"><Settings size={32}/></button>
          </nav>
        </div>
      </header>

      <main className="max-w-7xl mx-auto p-6 md:p-10 w-full flex-grow text-left">
        
        {/* VIEW: PESQUISA (RESTAURADA INTEGRAL v10 COM ALTA DENSIDADE) */}
        {activeTab === 'search' && (
          <div className="space-y-10 animate-in fade-in duration-500" id="view-search" data-testid="view-search">
             <form onSubmit={handleSearchSubmit} className="bg-white p-8 rounded-[3.5rem] shadow-xl border border-slate-100 grid grid-cols-1 md:grid-cols-12 gap-4 text-left">
                <div className="md:col-span-5 relative text-left">
                   <Search className="absolute left-5 top-1/2 -translate-y-1/2 text-slate-400" size={24} />
                   <input 
                     type="text" 
                     placeholder="Medicamento ou Processo..." 
                     className="w-full pl-14 pr-4 py-5 bg-slate-50 border-2 border-slate-100 rounded-2xl outline-none font-bold text-lg text-left focus:border-blue-400" 
                     value={searchTerm} 
                     onChange={(e) => handleManualTyping(e.target.value)}
                     data-testid="input-medicamento"
                   />
                </div>
                <div className="md:col-span-3 relative text-left">
                   <MapPin className="absolute left-5 top-1/2 -translate-y-1/2 text-slate-400" size={24} />
                   <input 
                     type="text" 
                     placeholder="Município..." 
                     className="w-full pl-14 pr-4 py-5 bg-slate-50 border-2 border-slate-100 rounded-2xl outline-none font-bold text-lg text-left focus:border-blue-400" 
                     value={searchCity} 
                     onChange={(e) => setSearchCity(e.target.value)}
                     data-testid="input-municipio"
                   />
                </div>
                <div className="md:col-span-2 text-left">
                   <select 
                     className="w-full p-5 bg-slate-50 border-2 border-slate-100 rounded-[2rem] outline-none font-bold text-lg appearance-none text-left"
                     value={selectedUF} 
                     onChange={(e) => setSelectedUF(e.target.value)}
                     data-testid="select-uf"
                   >
                      <option value="">Brasil Full</option>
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
                <button 
                  type="submit"
                  disabled={isLoading}
                  className="md:col-span-2 bg-blue-600 text-white rounded-2xl font-black uppercase text-xs shadow-lg hover:bg-blue-700 transition-all active:scale-95 disabled:opacity-50 flex items-center justify-center gap-2"
                  data-testid="btn-buscar"
                >
                  {isLoading ? <Loader2 className="animate-spin" size={20} /> : <Search size={20} />}
                  Buscar
                </button>
             </form>

             {/* ERROR STATE */}
             {searchError && (
               <div className="bg-red-50 border-2 border-red-200 rounded-3xl p-6 flex items-center gap-4 text-red-700">
                 <AlertCircle size={24} />
                 <span className="font-bold">{searchError}</span>
               </div>
             )}

             {/* LOADING STATE */}
             {isLoading && (
               <div className="py-20 text-center">
                 <Loader2 className="animate-spin mx-auto text-blue-500 mb-4" size={48} />
                 <p className="text-slate-400 font-bold uppercase tracking-widest text-sm">Buscando editais em tempo real...</p>
               </div>
             )}

             {/* RESULTADOS DE ALTA DENSIDADE (ESTILO EFFECTI v10) */}
             {!isLoading && results.length > 0 && (
               <div className="space-y-6">
                 <div className="flex justify-between items-center">
                   <h2 className="text-2xl font-black text-slate-800 uppercase">
                     {totalResults} resultados encontrados
                   </h2>
                 </div>
                 <div className="grid gap-12 text-left">
                    {results.map(bid => (
                      <div key={`bid-${bid.id}`} className="bg-white rounded-[3rem] shadow-sm border border-slate-200 overflow-hidden hover:shadow-2xl transition-all text-left">
                         {/* HEADER COM UASG, PORTAL E NÚMERO */}
                         <div className="bg-[#F8FAFC] px-10 py-5 border-b flex flex-wrap justify-between items-center gap-4 text-[10px] font-black uppercase text-slate-500 tracking-wider">
                            <div className="flex gap-8 items-center text-left">
                               <span className="flex items-center gap-2"><Database size={16} className="text-blue-600"/>Portal: {bid.portal}</span>
                               <span className="flex items-center gap-2"><Hash size={16}/>UASG: {bid.uasg}</span>
                            </div>
                            <div className="flex items-center gap-4">
                               <span className={`px-4 py-1.5 rounded-lg shadow-sm ${
                                 bid.status === 'ATIVA' ? 'bg-green-500 text-white' :
                                 bid.status === 'FUTURA' ? 'bg-yellow-500 text-white' :
                                 'bg-red-500 text-white'
                               }`}>{bid.status}</span>
                               <span className="bg-blue-600 text-white px-4 py-1.5 rounded-lg shadow-sm">LICITAÇÃO: {bid.licitacao_num}</span>
                            </div>
                         </div>
                         
                         <div className="p-10 text-left">
                            {/* ÓRGÃO E OBJETO */}
                            <div className="flex flex-col lg:flex-row justify-between items-start gap-10 mb-10 text-left">
                               <div className="flex-1 space-y-5 text-left">
                                  <h2 className="text-sm font-black text-blue-600 uppercase tracking-tight text-left">
                                    {bid.cidade && bid.uf ? `${bid.cidade} - ${bid.uf} / ` : ''}{bid.orgao}
                                  </h2>
                                  <h3 className="text-3xl font-black text-slate-800 leading-tight uppercase text-left">
                                    {highlightText(bid.objeto, searchTerm)}
                                  </h3>
                                  <div className="flex flex-wrap gap-10 text-xs font-bold text-slate-500 text-left">
                                     {bid.data_pub && (
                                       <div className="space-y-1 text-left">
                                         <p className="text-[9px] uppercase text-slate-400 text-left">Publicação</p>
                                         {bid.data_pub}
                                       </div>
                                     )}
                                     {bid.data_limite && (
                                       <div className="space-y-1 text-red-600 font-black text-left">
                                         <p className="text-[9px] uppercase text-red-400 text-left">Abertura</p>
                                         <Clock size={16} className="inline mr-1"/> {bid.data_limite}
                                       </div>
                                     )}
                                  </div>
                               </div>
                               <div className="bg-blue-50 p-8 rounded-[2.5rem] border-2 border-blue-100 text-right min-w-[300px]">
                                  <p className="text-[11px] font-black text-blue-400 uppercase mb-2">Valor Estimado</p>
                                  <p className="text-4xl font-black text-blue-800 tracking-tighter italic">{bid.valor_total}</p>
                               </div>
                            </div>

                            {/* TABELA DE ITENS (O VALOR DO SISTEMA) */}
                            {bid.itens && bid.itens.length > 0 && (
                              <div className="rounded-[2.5rem] border border-slate-200 overflow-hidden mb-10 shadow-inner text-left">
                                 <table className="w-full text-left text-[12px] border-collapse">
                                    <thead className="bg-slate-100 text-slate-500 font-black uppercase tracking-widest text-left">
                                       <tr>
                                         <th className="px-8 py-5">Item</th>
                                         <th className="px-8 py-5">Descrição Técnica</th>
                                         <th className="px-8 py-5">Qtd</th>
                                         <th className="px-8 py-5 text-right">Total</th>
                                       </tr>
                                    </thead>
                                    <tbody className="divide-y divide-slate-200 font-bold text-slate-700 uppercase text-left">
                                       {bid.itens.map((item, idx) => (
                                          <tr key={`item-${bid.id}-${item.id || idx}`} className="hover:bg-slate-50 transition-colors">
                                             <td className="px-8 py-6 text-blue-600 font-black">#{item.id}</td>
                                             <td className="px-8 py-6">
                                               {highlightText(item.desc, searchTerm)}
                                               <span className="ml-3 bg-yellow-400 text-black text-[9px] px-3 py-1 rounded-full font-black shadow-sm">CONFIRMADO</span>
                                             </td>
                                             <td className="px-8 py-6">{item.qtd}</td>
                                             <td className="px-8 py-6 text-right text-slate-900 font-black italic">{item.total}</td>
                                          </tr>
                                       ))}
                                    </tbody>
                                 </table>
                              </div>
                            )}
                            
                            {/* BOTÃO DE DOWNLOAD */}
                            <button 
                              onClick={() => window.open(bid.link_portal, '_blank')} 
                              className="w-full flex items-center justify-center gap-4 bg-emerald-600 text-white py-6 rounded-3xl font-black text-sm hover:bg-emerald-700 transition-all shadow-xl uppercase tracking-widest active:scale-95"
                            >
                              <Download size={24}/> Baixar Edital Oficial (PDF/ZIP)
                            </button>
                         </div>
                      </div>
                    ))}
                 </div>
               </div>
             )}

             {/* EMPTY STATE */}
             {!isLoading && !searchError && results.length === 0 && (
               <div className="py-20 text-center text-slate-300 font-black uppercase tracking-widest text-xs border-2 border-dashed border-slate-200 rounded-[4rem]">
                 Aguardando busca conforme v10 original...
               </div>
             )}
          </div>
        )}

        {/* VIEW: MINHAS LISTAS (ATALHOS v10) */}
        {activeTab === 'lists' && (
          <div className="space-y-10 animate-in fade-in duration-500 text-left" id="view-lists" data-testid="view-lists">
             <div className="flex justify-between items-center text-left">
                <h2 className="text-4xl font-black text-slate-800 uppercase tracking-tighter italic leading-none text-left">Minhas Listas / Atalhos</h2>
                <button 
                  onClick={() => setShowNewListForm(true)}
                  className="bg-indigo-600 text-white px-10 py-5 rounded-[2rem] font-black text-xs uppercase flex items-center gap-3 shadow-xl hover:bg-indigo-700 transition-all"
                >
                  <Plus size={24}/> Nova Lista
                </button>
             </div>

             {/* Formulário Nova Lista */}
             {showNewListForm && (
               <div className="bg-white p-8 rounded-[3rem] shadow-xl border-2 border-indigo-200 space-y-4">
                 <h3 className="text-xl font-black text-slate-800">Criar Nova Lista</h3>
                 <input 
                   type="text"
                   placeholder="Nome da lista..."
                   className="w-full p-4 bg-slate-50 border-2 border-slate-100 rounded-2xl font-bold"
                   value={newListName}
                   onChange={(e) => setNewListName(e.target.value)}
                 />
                 <textarea
                   placeholder="Palavras-chave separadas por vírgula..."
                   className="w-full p-4 bg-slate-50 border-2 border-slate-100 rounded-2xl font-bold h-32"
                   value={newListKeywords}
                   onChange={(e) => setNewListKeywords(e.target.value)}
                 />
                 <div className="flex gap-4">
                   <button onClick={criarLista} className="bg-indigo-600 text-white px-8 py-3 rounded-xl font-bold">Salvar</button>
                   <button onClick={() => setShowNewListForm(false)} className="bg-slate-200 text-slate-600 px-8 py-3 rounded-xl font-bold">Cancelar</button>
                 </div>
               </div>
             )}

             <div className="grid grid-cols-1 md:grid-cols-2 gap-8 text-left">
                {userLists.map(list => (
                  <div key={`list-${list.id}`} className={`bg-white p-10 rounded-[4rem] shadow-xl border border-slate-200 relative overflow-hidden text-left group ${list.isPlaceholder ? 'opacity-50' : ''}`}>
                     <div className="absolute top-0 left-0 w-3 h-full bg-indigo-500 group-hover:w-5 transition-all shadow-xl"></div>
                     <div className="space-y-6 text-left">
                        <h3 className="text-3xl font-black text-slate-800 uppercase leading-none text-left">{list.name}</h3>
                        <p className="text-slate-500 text-sm font-bold h-20 overflow-hidden uppercase text-left">{list.keywords || 'Nenhum item cadastrado'}</p>
                        <div className="flex gap-3">
                          <button 
                            onClick={() => handleSelectQuickList(list)} 
                            disabled={list.isPlaceholder}
                            className="flex-1 bg-slate-900 text-white py-6 rounded-[2rem] font-black uppercase text-xs tracking-widest hover:bg-indigo-600 transition-all shadow-lg flex items-center justify-center gap-4 active:scale-95 disabled:opacity-50"
                          >
                             <Search size={22}/> Pesquisar esta Lista agora
                          </button>
                          {!list.isPlaceholder && (
                            <button 
                              onClick={() => deletarLista(list.id)}
                              className="p-4 text-slate-300 hover:text-red-500 transition-all"
                            >
                              <Trash2 size={24} />
                            </button>
                          )}
                        </div>
                     </div>
                  </div>
                ))}
             </div>
          </div>
        )}

        {/* VIEW: RADARES (ALERTAS E-MAIL v26.1) */}
        {activeTab === 'radar' && (
          <div className="space-y-10 animate-in fade-in duration-500 text-left" id="view-radar" data-testid="view-radar">
             <div className="flex justify-between items-center text-left">
                <h2 className="text-4xl font-black text-slate-800 uppercase tracking-tighter italic leading-none text-left">Gestão de Radares (E-mail)</h2>
                <button 
                  onClick={() => setShowNewRadarForm(true)}
                  className="bg-emerald-600 text-white px-10 py-5 rounded-[2rem] font-black text-xs uppercase flex items-center gap-3 shadow-xl hover:bg-emerald-700 transition-all"
                >
                  <Plus size={24}/> Novo Radar
                </button>
             </div>

             {/* Formulário Novo Radar */}
             {showNewRadarForm && (
               <div className="bg-white p-8 rounded-[3rem] shadow-xl border-2 border-emerald-200 space-y-4">
                 <h3 className="text-xl font-black text-slate-800">Criar Novo Radar</h3>
                 <input 
                   type="text"
                   placeholder="Nome do radar..."
                   className="w-full p-4 bg-slate-50 border-2 border-slate-100 rounded-2xl font-bold"
                   value={newRadarName}
                   onChange={(e) => setNewRadarName(e.target.value)}
                 />
                 <input 
                   type="email"
                   placeholder="E-mail para notificações..."
                   className="w-full p-4 bg-slate-50 border-2 border-slate-100 rounded-2xl font-bold"
                   value={newRadarEmail}
                   onChange={(e) => setNewRadarEmail(e.target.value)}
                 />
                 <textarea
                   placeholder="Palavras-chave monitoradas..."
                   className="w-full p-4 bg-slate-50 border-2 border-slate-100 rounded-2xl font-bold h-32"
                   value={newRadarTerms}
                   onChange={(e) => setNewRadarTerms(e.target.value)}
                 />
                 <select
                   className="w-full p-4 bg-slate-50 border-2 border-slate-100 rounded-2xl font-bold"
                   value={newRadarFreq}
                   onChange={(e) => setNewRadarFreq(e.target.value)}
                 >
                   <option value="8h">8 em 8 horas</option>
                   <option value="12h">12 em 12 horas</option>
                   <option value="24h">Diário (24h)</option>
                 </select>
                 <div className="flex gap-4">
                   <button onClick={criarRadar} className="bg-emerald-600 text-white px-8 py-3 rounded-xl font-bold">Salvar Radar</button>
                   <button onClick={() => setShowNewRadarForm(false)} className="bg-slate-200 text-slate-600 px-8 py-3 rounded-xl font-bold">Cancelar</button>
                 </div>
               </div>
             )}

             <div className="grid gap-8">
                {alertRadares.map(radar => (
                  <div key={`radar-${radar.id}`} className="bg-white p-10 rounded-[4rem] shadow-xl border border-slate-200 relative overflow-hidden text-left">
                     <div className="absolute top-0 left-0 w-3 h-full bg-emerald-500 shadow-xl"></div>
                     <div className="grid md:grid-cols-2 gap-12 text-left">
                        <div className="space-y-6 text-left">
                           <input 
                             className="text-3xl font-black text-slate-800 outline-none w-full bg-transparent text-left" 
                             defaultValue={radar.name} 
                             placeholder="Nome do Radar..."
                             onBlur={(e) => atualizarRadar(radar.id, { nome: e.target.value })}
                           />
                           <textarea 
                             className="w-full p-8 bg-slate-50 border-2 border-slate-100 rounded-[3rem] h-40 font-bold text-lg outline-none focus:border-emerald-400 text-left" 
                             defaultValue={radar.terms} 
                             placeholder="Palavras monitoradas..."
                             onBlur={(e) => atualizarRadar(radar.id, { termos: e.target.value })}
                           />
                        </div>
                        <div className="space-y-8 flex flex-col justify-between text-left">
                           <div className="grid gap-4 text-left">
                              <div className="bg-blue-50/50 p-6 rounded-[2.5rem] border-2 border-blue-100 space-y-2 text-left">
                                 <label className="text-[10px] font-black text-blue-400 uppercase tracking-widest ml-4 flex items-center gap-2 text-left"><Mail size={16}/> Notificar E-mail:</label>
                                 <input 
                                   className="w-full bg-transparent border-none outline-none font-black text-xl text-blue-900 text-left" 
                                   defaultValue={radar.email}
                                   onBlur={(e) => atualizarRadar(radar.id, { email: e.target.value })}
                                 />
                              </div>
                              <div className="bg-slate-50 p-6 rounded-[2.5rem] border-2 border-slate-100 flex justify-between items-center text-left">
                                 <div className="flex items-center gap-3 text-left">
                                    <Clock size={20} className="text-emerald-500"/>
                                    <span className="text-[10px] font-black text-slate-400 uppercase tracking-widest">Frequência:</span>
                                 </div>
                                 <select 
                                   className="bg-transparent font-black text-emerald-700 outline-none text-left" 
                                   defaultValue={radar.freq}
                                   onChange={(e) => atualizarRadar(radar.id, { frequencia: e.target.value })}
                                 >
                                    <option value="8h">8 em 8 horas</option>
                                    <option value="12h">12 em 12 horas</option>
                                    <option value="24h">Diário</option>
                                 </select>
                              </div>
                           </div>
                           <div className="flex justify-end gap-5 text-left">
                              <button 
                                onClick={() => deletarRadar(radar.id)}
                                className="p-5 text-slate-300 hover:text-red-500 transition-all"
                              >
                                <Trash2 size={36}/>
                              </button>
                              <button className="bg-slate-900 text-white px-10 py-5 rounded-[2rem] font-black uppercase text-xs tracking-widest shadow-xl hover:bg-black transition-all">Salvar Radar</button>
                           </div>
                        </div>
                     </div>
                  </div>
                ))}

                {alertRadares.length === 0 && (
                  <div className="py-20 text-center text-slate-300 font-black uppercase tracking-widest text-xs border-2 border-dashed border-slate-200 rounded-[4rem]">
                    Nenhum radar configurado. Clique em "Novo Radar" para começar.
                  </div>
                )}
             </div>
          </div>
        )}

        {/* VIEW: DAMA IA (Word + PDF) */}
        {activeTab === 'dama' && (
          <div className="space-y-12 animate-in fade-in duration-700 text-left" id="view-dama" data-testid="view-dama">
            {damaStep === 'upload' && (
              <div className="grid lg:grid-cols-2 gap-12 text-left">
                 <div className="space-y-8 bg-white p-12 rounded-[5rem] shadow-2xl border border-slate-100 text-left">
                    <div className="space-y-5 text-left">
                      <label className="text-xs font-black text-slate-400 uppercase tracking-widest ml-6 flex items-center gap-2 text-left"><FileArchive size={20}/> 1. Subir PDF do Edital</label>
                      <label className="border-4 border-dashed border-indigo-100 bg-slate-50 p-14 rounded-[4rem] text-center space-y-5 cursor-pointer hover:bg-indigo-50 transition-all group shadow-inner block">
                        <input type="file" accept=".pdf" onChange={handleEditalUpload} className="hidden" />
                        <Upload size={60} className="mx-auto text-indigo-400 group-hover:scale-110 transition-transform"/>
                        <p className="text-lg font-black text-slate-700 uppercase leading-none">
                          {editalFile ? editalFile.name : 'Arraste o PDF aqui'}
                        </p>
                        {editalFile && <CheckCircle className="mx-auto text-green-500" size={32} />}
                      </label>
                    </div>
                    <div className="space-y-5 pt-8 border-t border-slate-100 text-left">
                      <label className="text-xs font-black text-slate-400 uppercase tracking-widest ml-6 flex items-center gap-2 text-left"><PenTool size={20}/> 2. Subir Word do Timbrado (.docx)</label>
                      <label className="border-4 border-dashed border-emerald-100 bg-emerald-50/30 p-14 rounded-[4rem] text-center space-y-5 cursor-pointer hover:bg-emerald-50 transition-all group shadow-inner block">
                        <input type="file" accept=".docx" onChange={handleTimbradoUpload} className="hidden" />
                        <FileDown size={60} className="mx-auto text-emerald-400 hover:scale-110 transition-transform"/>
                        <p className="text-sm font-black text-slate-700 uppercase italic">
                          {timbradoFile ? timbradoFile.name : 'Injetar na tag {{TEXTO_DAMA}}'}
                        </p>
                        {timbradoFile && <CheckCircle className="mx-auto text-green-500" size={32} />}
                      </label>
                    </div>
                    <button 
                      onClick={processarDama}
                      disabled={damaProcessing || !editalFile || !timbradoFile}
                      className="w-full bg-slate-900 text-white py-10 rounded-[4rem] font-black uppercase text-xl shadow-2xl hover:bg-black transition-all flex items-center justify-center gap-6 border-b-[15px] border-slate-700 active:translate-y-4 disabled:opacity-50"
                    >
                      {damaProcessing ? (
                        <>
                          <Loader2 className="animate-spin" size={32} />
                          PROCESSANDO...
                        </>
                      ) : (
                        'GERAR KIT v26.1'
                      )}
                    </button>
                 </div>
                 <div className="bg-slate-900 text-white p-16 rounded-[6rem] shadow-3xl relative overflow-hidden flex flex-col justify-center border-2 border-indigo-500/30 text-left">
                   <div className="absolute -top-16 -right-16 opacity-10"><Scale size={320}/></div>
                   <h3 className="text-sm font-black text-indigo-400 uppercase mb-10 tracking-[0.4em] text-left">Motor de Documentos</h3>
                   <p className="text-3xl font-black uppercase leading-tight text-indigo-100 text-left">Geração automática de propostas sobre o timbrado da Smart Medical em Word editável.</p>
                   <div className="mt-8 space-y-4">
                     <div className="flex items-center gap-3">
                       <CheckCircle className="text-emerald-400" size={20} />
                       <span className="text-emerald-300 font-bold">Extração de itens via IA (Gemini 3 Flash)</span>
                     </div>
                     <div className="flex items-center gap-3">
                       <CheckCircle className="text-emerald-400" size={20} />
                       <span className="text-emerald-300 font-bold">Análise de requisitos</span>
                     </div>
                     <div className="flex items-center gap-3">
                       <CheckCircle className="text-emerald-400" size={20} />
                       <span className="text-emerald-300 font-bold">Geração de proposta Word</span>
                     </div>
                   </div>
                 </div>
              </div>
            )}
            {damaStep === 'success' && (
               <div className="bg-white p-20 rounded-[6rem] shadow-3xl border-4 border-emerald-100 text-center space-y-12 animate-in zoom-in-95 duration-500">
                  <CheckCircle size={120} className="mx-auto text-emerald-500 shadow-xl"/>
                  <h3 className="text-6xl font-black text-slate-800 uppercase tracking-tighter italic leading-none">Kit Licitação Pronto!</h3>
                  <div className="flex gap-8 justify-center">
                     <button 
                       onClick={baixarKitDama}
                       className="bg-emerald-600 text-white px-20 py-10 rounded-[4rem] font-black text-2xl uppercase shadow-2xl hover:bg-emerald-700 border-b-[15px] border-emerald-800 active:translate-y-4 flex items-center gap-4"
                     >
                       <Download size={40}/> Baixar ZIP
                     </button>
                     <button 
                       onClick={resetarDama}
                       className="bg-slate-100 text-slate-500 px-12 py-10 rounded-[4rem] font-black text-xl uppercase hover:bg-slate-200 transition-all flex items-center gap-6"
                     >
                       <X size={40}/> Fechar e Voltar
                     </button>
                  </div>
               </div>
            )}
          </div>
        )}

        {/* VIEW: PREÇOS (24 MESES) */}
        {activeTab === 'precos' && (
          <div className="space-y-10 animate-in fade-in duration-500 text-left" id="view-precos" data-testid="view-precos">
             <div className="text-left space-y-4 mb-10 leading-none">
                <h2 className="text-5xl font-black text-slate-800 uppercase tracking-tighter italic text-left leading-none">Central de Preços</h2>
                <p className="text-slate-500 text-xl font-medium uppercase tracking-widest text-left leading-none">Consulta histórica de medicamentos (Últimos 24 meses)</p>
             </div>
             <form onSubmit={(e) => { e.preventDefault(); buscarPrecos(); }} className="bg-white p-8 rounded-[3.5rem] shadow-xl border border-slate-100 flex gap-4 text-left shadow-inner">
                <div className="flex-grow relative text-left">
                  <TrendingUp className="absolute left-6 top-1/2 -translate-y-1/2 text-emerald-500" size={32} />
                  <input 
                    type="text" 
                    placeholder="Pesquisar preço histórico..." 
                    className="w-full pl-20 pr-10 py-8 bg-slate-50 border-2 border-slate-100 rounded-[2.5rem] text-2xl font-bold outline-none focus:border-emerald-500 text-left"
                    value={precosTerm}
                    onChange={(e) => setPrecosTerm(e.target.value)}
                  />
                </div>
                <button 
                  type="submit"
                  disabled={loadingPrecos}
                  className="bg-emerald-600 text-white px-14 rounded-[2.5rem] font-black uppercase text-sm shadow-xl hover:bg-emerald-700 transition-all active:scale-95 disabled:opacity-50"
                >
                  {loadingPrecos ? <Loader2 className="animate-spin" size={24} /> : 'Pesquisar'}
                </button>
             </form>

             {/* Resultados de Preços */}
             {precosResults.length > 0 && (
               <div className="space-y-4">
                 {precosResults.map((item, idx) => (
                   <div key={`preco-${idx}`} className="bg-white p-6 rounded-3xl shadow border border-slate-200">
                     <div className="flex justify-between items-center">
                       <div>
                         <h4 className="font-bold text-slate-800">{item.descricao}</h4>
                         <p className="text-sm text-slate-500">{item.orgao}</p>
                       </div>
                       <div className="text-right">
                         <p className="text-2xl font-black text-emerald-600">R$ {item.preco_unitario?.toFixed(2)}</p>
                         <p className="text-xs text-slate-400">{item.data}</p>
                       </div>
                     </div>
                   </div>
                 ))}
               </div>
             )}
          </div>
        )}
      </main>

      {/* FOOTER v26.1 */}
      <footer className="p-16 bg-white border-t-2 border-slate-200 flex flex-col md:flex-row justify-between items-center gap-12 mt-auto text-left">
        <div className="flex items-center gap-10 text-left">
           <span className="text-3xl font-black text-blue-600">GSM</span>
           <div className="w-px h-12 bg-slate-300 hidden md:block"></div>
           <span className="text-sm font-black text-slate-400 uppercase tracking-[0.7em] text-left">GSM Smart Intelligence © 2026</span>
        </div>
        <span className="flex items-center gap-6 text-blue-600 bg-blue-50 px-14 py-8 rounded-full border-4 border-blue-100 shadow-3xl font-black tracking-[0.2em] uppercase text-lg animate-pulse">
          <BriefcaseBusiness size={48}/> v26.1 Reconstituição Integral
        </span>
      </footer>
    </div>
  );
}
