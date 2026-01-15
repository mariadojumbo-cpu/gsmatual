import React, { useState, useEffect, useCallback } from 'react';
import { 
  Search, ListChecks, Trash2, Plus, Mail, Download, Database, 
  Zap, ShieldCheck, TrendingUp, Activity, Globe, FileDown, Upload, 
  FileArchive, X, Scale, Settings, Building, ChevronRight, MapPin, 
  Hash, Tag, Clock, CheckCircle, RefreshCw, User, PenTool, Radar, BriefcaseBusiness,
  Loader2, AlertCircle, ExternalLink, FileText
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
  const [searchResults, setSearchResults] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [searchError, setSearchError] = useState(null);
  const [totalResults, setTotalResults] = useState(0);

  // Estados de Listas (persistidas no backend)
  const [quickLists, setQuickLists] = useState([]);
  const [loadingListas, setLoadingListas] = useState(false);
  const [editingList, setEditingList] = useState(null);
  const [newListName, setNewListName] = useState('');
  const [newListKeywords, setNewListKeywords] = useState('');
  const [showNewListForm, setShowNewListForm] = useState(false);

  // Estados de Radares (Alertas com E-mail e Frequência)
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

  // Estados de Empresas (Configurações)
  const [companies, setCompanies] = useState([
    { id: 'c1', name: 'Smart Medical Group', cnpj: '12.345.678/0001-90' },
    { id: 'c2', name: 'GSM Distribuidora', cnpj: '98.765.432/0001-10' },
  ]);

  // Carregar listas e radares ao montar
  useEffect(() => {
    carregarListas();
    carregarRadares();
  }, []);

  // ============== FUNÇÕES DE LISTAS ==============
  const carregarListas = async () => {
    setLoadingListas(true);
    try {
      const response = await axios.get(`${API}/listas`);
      const listasBackend = response.data.listas || [];
      
      // Mapear para formato esperado pelo UI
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
      
      setQuickLists(listasCompletas);
    } catch (error) {
      console.error('Erro ao carregar listas:', error);
      // Criar listas placeholder em caso de erro
      const placeholders = Array.from({ length: 10 }, (_, i) => ({
        id: `placeholder_${i}`,
        name: `Lista ${i + 1}`,
        keywords: '',
        isPlaceholder: true
      }));
      setQuickLists(placeholders);
    } finally {
      setLoadingListas(false);
    }
  };

  const criarLista = async () => {
    if (!newListName.trim()) return;
    
    try {
      const medicamentos = newListKeywords.split(',').map(k => k.trim()).filter(Boolean);
      const response = await axios.post(`${API}/listas`, {
        nome: newListName,
        medicamentos
      });
      
      setShowNewListForm(false);
      setNewListName('');
      setNewListKeywords('');
      carregarListas();
    } catch (error) {
      console.error('Erro ao criar lista:', error);
      alert(error.response?.data?.detail || 'Erro ao criar lista');
    }
  };

  const atualizarLista = async (listaId, nome, keywords) => {
    try {
      const medicamentos = keywords.split(',').map(k => k.trim()).filter(Boolean);
      await axios.put(`${API}/listas/${listaId}`, {
        nome,
        medicamentos
      });
      setEditingList(null);
      carregarListas();
    } catch (error) {
      console.error('Erro ao atualizar lista:', error);
      alert(error.response?.data?.detail || 'Erro ao atualizar lista');
    }
  };

  const deletarLista = async (listaId) => {
    if (!confirm('Tem certeza que deseja deletar esta lista?')) return;
    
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
      // Mock inicial para demonstração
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
    if (!confirm('Tem certeza que deseja deletar este radar?')) return;
    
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
      
      setSearchResults(response.data.resultados || []);
      setTotalResults(response.data.total || 0);
    } catch (error) {
      console.error('Erro na busca:', error);
      setSearchError('Erro ao buscar editais. Tente novamente.');
      setSearchResults([]);
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Regra de Higiene: Selecionar lista limpa busca manual
  const handleSelectQuickList = (list) => {
    if (list.isPlaceholder || !list.keywords) {
      // Se é placeholder, abrir formulário de edição
      setEditingList(list);
      return;
    }
    
    setSelectedListId(list.id);
    setSearchTerm(list.keywords);
    setSearchCity(""); 
    setSelectedUF("");
    setActiveTab('search');
    
    // Executar busca automaticamente
    executarBusca(list.keywords, "", "");
  };

  // Regra de Higiene: Digitar manual desmarca a lista
  const handleManualSearch = (val) => {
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
    if (file && (file.type === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' || file.name.endsWith('.docx'))) {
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
      
      // Criar URL para download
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

  // ============== COMPONENTE DE RESULTADO ==============
  const ResultCard = ({ edital }) => (
    <div className="bg-white p-6 rounded-3xl shadow-lg border border-slate-200 hover:shadow-xl transition-all group">
      <div className="flex justify-between items-start mb-4">
        <div className="flex-1">
          <h3 className="text-lg font-bold text-slate-800 line-clamp-2 mb-2">
            {edital.objeto || edital.medicamento || 'Sem descrição'}
          </h3>
          <div className="flex flex-wrap gap-2 text-xs">
            {edital.orgao && (
              <span className="bg-blue-100 text-blue-700 px-3 py-1 rounded-full font-semibold">
                {edital.orgao.substring(0, 40)}...
              </span>
            )}
            {edital.uf && (
              <span className="bg-emerald-100 text-emerald-700 px-3 py-1 rounded-full font-semibold">
                {edital.municipio ? `${edital.municipio}/${edital.uf}` : edital.uf}
              </span>
            )}
            {edital.modalidade && (
              <span className="bg-purple-100 text-purple-700 px-3 py-1 rounded-full font-semibold">
                {edital.modalidade}
              </span>
            )}
          </div>
        </div>
        <div className="text-right ml-4">
          {edital.status_oportunidade && (
            <span className={`px-3 py-1 rounded-full text-xs font-black uppercase ${
              edital.status_oportunidade === 'ATIVA' ? 'bg-green-500 text-white' :
              edital.status_oportunidade === 'FUTURA' ? 'bg-yellow-500 text-white' :
              'bg-red-500 text-white'
            }`}>
              {edital.status_oportunidade}
            </span>
          )}
        </div>
      </div>
      
      <div className="flex justify-between items-center mt-4 pt-4 border-t border-slate-100">
        <div className="text-sm text-slate-500">
          {edital.data_abertura && (
            <span className="flex items-center gap-1">
              <Clock size={14} />
              {new Date(edital.data_abertura).toLocaleDateString('pt-BR')}
            </span>
          )}
        </div>
        {edital.link_edital && (
          <a 
            href={edital.link_edital} 
            target="_blank" 
            rel="noopener noreferrer"
            className="flex items-center gap-2 bg-slate-900 text-white px-4 py-2 rounded-xl text-sm font-bold hover:bg-blue-600 transition-all"
          >
            <ExternalLink size={16} /> Ver Edital
          </a>
        )}
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-[#F1F5F9] font-sans text-slate-900 flex flex-col text-[16px]">
      {/* Header com 6 abas independentes (Não fundir!) */}
      <header className="bg-[#0F172A] text-white p-6 sticky top-0 z-50 shadow-2xl border-b-4 border-blue-600 text-left">
        <div className="max-w-7xl mx-auto flex justify-between items-center">
          <div className="flex items-center gap-10">
            <div className="bg-white p-3 rounded-2xl shadow-xl flex items-center justify-center transform hover:scale-105 transition-all">
               <span className="text-2xl font-black text-blue-600">GSM</span>
            </div>
            <div className="hidden lg:block text-left">
              <h1 className="text-2xl font-black uppercase italic text-indigo-400 leading-none tracking-tighter">Buscador GSM</h1>
              <p className="text-[10px] text-emerald-400 font-bold uppercase tracking-[0.2em] mt-1 flex items-center gap-2 text-left">
                <ShieldCheck size={16}/> v25.1 - Reconstituído Sem Exclusões
              </p>
            </div>
          </div>
          <nav className="flex bg-slate-800 p-1.5 rounded-2xl border border-slate-700 shadow-inner overflow-x-auto">
            <button onClick={() => setActiveTab('search')} className={`px-5 py-3 rounded-xl text-[10px] font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'search' ? 'bg-blue-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`} data-testid="tab-pesquisa"><Search size={24}/> Pesquisa</button>
            <button onClick={() => setActiveTab('lists')} className={`px-5 py-3 rounded-xl text-[10px] font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'lists' ? 'bg-indigo-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`} data-testid="tab-listas"><ListChecks size={24}/> Minhas Listas</button>
            <button onClick={() => setActiveTab('radar')} className={`px-5 py-3 rounded-xl text-[10px] font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'radar' ? 'bg-emerald-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`} data-testid="tab-radares"><Radar size={24}/> Radares</button>
            <button onClick={() => setActiveTab('precos')} className={`px-5 py-3 rounded-xl text-[10px] font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'precos' ? 'bg-amber-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`} data-testid="tab-precos"><TrendingUp size={24}/> Preços</button>
            <button onClick={() => setActiveTab('dama')} className={`px-5 py-3 rounded-xl text-[10px] font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'dama' ? 'bg-purple-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`} data-testid="tab-dama"><Zap size={24}/> DAMA IA</button>
            <button onClick={() => setActiveTab('settings')} className={`px-4 py-3 transition-all ${activeTab === 'settings' ? 'text-white' : 'text-slate-400'}`} data-testid="tab-settings"><Settings size={32}/></button>
          </nav>
        </div>
      </header>

      <main className="max-w-7xl mx-auto p-6 md:p-10 w-full flex-grow text-left">
        
        {/* VIEW: PESQUISA (3 FILTROS v10 PRESERVADOS) */}
        <div className={activeTab === 'search' ? 'block space-y-10 animate-in fade-in duration-500' : 'hidden'} id="view-search" data-testid="view-search">
             <form onSubmit={handleSearchSubmit} className="bg-white p-8 rounded-[3.5rem] shadow-xl border border-slate-100 grid grid-cols-1 md:grid-cols-12 gap-4 text-left">
                <div className="md:col-span-5 relative text-left">
                   <Search className="absolute left-5 top-1/2 -translate-y-1/2 text-slate-400" size={24} />
                   <input 
                     type="text" 
                     placeholder="Medicamento ou NCM..." 
                     className="w-full pl-14 pr-4 py-5 bg-slate-50 border-2 border-slate-100 rounded-2xl outline-none font-bold text-lg text-left focus:border-blue-400" 
                     value={searchTerm} 
                     onChange={(e) => handleManualSearch(e.target.value)}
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
                  className="md:col-span-2 bg-blue-600 text-white rounded-2xl font-black uppercase text-xs shadow-lg hover:bg-blue-700 transition-all disabled:opacity-50 flex items-center justify-center gap-2"
                  data-testid="btn-buscar"
                >
                  {isLoading ? <Loader2 className="animate-spin" size={20} /> : <Search size={20} />}
                  Buscar
                </button>
             </form>

             {/* Resultados da Busca */}
             {searchError && (
               <div className="bg-red-50 border-2 border-red-200 rounded-3xl p-6 flex items-center gap-4 text-red-700">
                 <AlertCircle size={24} />
                 <span className="font-bold">{searchError}</span>
               </div>
             )}

             {searchResults.length > 0 ? (
               <div className="space-y-6">
                 <div className="flex justify-between items-center">
                   <h2 className="text-2xl font-black text-slate-800">
                     {totalResults} resultados encontrados
                   </h2>
                 </div>
                 <div className="grid gap-6">
                   {searchResults.map((edital, idx) => (
                     <ResultCard key={edital.id || edital.hash_dedup || `result-${idx}`} edital={edital} />
                   ))}
                 </div>
               </div>
             ) : !isLoading && !searchError && (
               <div className="py-20 text-center text-slate-300 font-black uppercase tracking-widest text-xs border-2 border-dashed border-slate-200 rounded-[4rem]">
                 Aguardando busca conforme v10 original...
               </div>
             )}

             {isLoading && (
               <div className="py-20 text-center">
                 <Loader2 className="animate-spin mx-auto text-blue-500 mb-4" size={48} />
                 <p className="text-slate-400 font-bold uppercase tracking-widest text-sm">Buscando editais...</p>
               </div>
             )}
        </div>

        {/* VIEW: MINHAS LISTAS (ATALHOS DA v10) */}
        <div className={activeTab === 'lists' ? 'block space-y-10 animate-in fade-in duration-500' : 'hidden'} id="view-lists" data-testid="view-lists">
             <div className="flex justify-between items-center text-left">
                <h2 className="text-4xl font-black text-slate-800 uppercase tracking-tighter italic leading-none text-left">Minhas Listas / Atalhos</h2>
                <button 
                  onClick={() => setShowNewListForm(true)}
                  className="bg-indigo-600 text-white px-10 py-5 rounded-[2rem] font-black text-xs uppercase flex items-center gap-3 shadow-xl hover:bg-indigo-700 transition-all"
                  data-testid="btn-nova-lista"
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

             {loadingListas ? (
               <div className="py-20 text-center">
                 <Loader2 className="animate-spin mx-auto text-indigo-500" size={48} />
               </div>
             ) : (
               <div className="grid grid-cols-1 md:grid-cols-2 gap-8 text-left">
                  {quickLists.map(list => (
                    <div key={list.id} className={`bg-white p-10 rounded-[4rem] shadow-xl border border-slate-200 relative overflow-hidden text-left group transition-all ${list.isPlaceholder ? 'opacity-60' : ''}`}>
                       <div className="absolute top-0 left-0 w-3 h-full bg-indigo-500 group-hover:w-5 transition-all"></div>
                       <div className="space-y-6 text-left">
                          <h3 className="text-3xl font-black text-slate-800 uppercase leading-none text-left">{list.name}</h3>
                          <p className="text-slate-500 text-sm font-bold h-20 overflow-hidden uppercase text-left">{list.keywords || 'Nenhum item cadastrado'}</p>
                          <div className="flex gap-3">
                            <button 
                              onClick={() => handleSelectQuickList(list)} 
                              className="flex-1 bg-slate-900 text-white py-6 rounded-[2rem] font-black uppercase text-xs tracking-widest hover:bg-indigo-600 transition-all shadow-lg flex items-center justify-center gap-4 active:scale-95"
                              data-testid={`btn-pesquisar-lista-${list.id}`}
                            >
                               <Search size={22}/> {list.isPlaceholder ? 'Configurar' : 'Pesquisar'}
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
             )}
        </div>

        {/* VIEW: RADARES (SISTEMA DE ALERTA E EMAIL SEPARADO) */}
        <div className={activeTab === 'radar' ? 'block space-y-10 animate-in fade-in duration-500' : 'hidden'} id="view-radar" data-testid="view-radar">
             <div className="flex justify-between items-center text-left">
                <h2 className="text-4xl font-black text-slate-800 uppercase tracking-tighter italic leading-none text-left">Gestão de Radares (E-mail)</h2>
                <button 
                  onClick={() => setShowNewRadarForm(true)}
                  className="bg-emerald-600 text-white px-10 py-5 rounded-[2rem] font-black text-xs uppercase flex items-center gap-3 shadow-xl hover:bg-emerald-700 transition-all"
                  data-testid="btn-novo-radar"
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

             {loadingRadares ? (
               <div className="py-20 text-center">
                 <Loader2 className="animate-spin mx-auto text-emerald-500" size={48} />
               </div>
             ) : (
               <div className="grid gap-8">
                  {alertRadares.map(radar => (
                    <div key={radar.id} className="bg-white p-10 rounded-[4rem] shadow-xl border border-slate-200 relative overflow-hidden text-left">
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
                                <button className="bg-slate-900 text-white px-10 py-5 rounded-[2rem] font-black uppercase text-xs tracking-widest shadow-xl hover:bg-black">Salvar Radar</button>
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
             )}
        </div>

        {/* VIEW: DAMA IA (INTEGRADA v7.5 - Word + PDF) */}
        <div className={activeTab === 'dama' ? 'block space-y-12 animate-in fade-in duration-700' : 'hidden'} id="view-dama" data-testid="view-dama">
            {damaStep === 'upload' && (
               <div className="grid lg:grid-cols-2 gap-12 text-left">
                  <div className="space-y-8 bg-white p-12 rounded-[5rem] shadow-2xl border border-slate-100 text-left">
                     <div className="space-y-5 text-left">
                        <label className="text-xs font-black text-slate-400 uppercase tracking-widest ml-6 flex items-center gap-2 text-left"><FileArchive size={20}/> 1. Subir PDF do Edital</label>
                        <label className="border-4 border-dashed border-indigo-100 bg-slate-50 p-14 rounded-[4rem] text-center space-y-5 cursor-pointer hover:bg-indigo-50 transition-all group shadow-inner block">
                           <input type="file" accept=".pdf" onChange={handleEditalUpload} className="hidden" />
                           <Upload size={60} className="mx-auto text-indigo-400 group-hover:scale-110 transition-transform"/>
                           <p className="text-lg font-black text-slate-700 uppercase">
                             {editalFile ? editalFile.name : 'Arraste o Edital oficial'}
                           </p>
                           {editalFile && <CheckCircle className="mx-auto text-green-500" size={32} />}
                        </label>
                     </div>
                     <div className="space-y-5 pt-8 border-t border-slate-100 text-left">
                        <label className="text-xs font-black text-slate-400 uppercase tracking-widest ml-6 flex items-center gap-2 text-left"><PenTool size={20}/> 2. Subir Word de Timbrado (.docx)</label>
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
                       data-testid="btn-gerar-kit"
                     >
                       {damaProcessing ? (
                         <>
                           <Loader2 className="animate-spin" size={32} />
                           PROCESSANDO...
                         </>
                       ) : (
                         'GERAR KIT v25.1'
                       )}
                     </button>
                  </div>
                  <div className="bg-slate-900 text-white p-16 rounded-[6rem] shadow-3xl relative overflow-hidden flex flex-col justify-center border-2 border-indigo-500/30 text-left">
                    <div className="absolute -top-16 -right-16 opacity-10"><Scale size={320}/></div>
                    <h3 className="text-sm font-black text-indigo-400 uppercase mb-10 tracking-[0.4em] text-left">Status da Inteligência</h3>
                    <p className="text-3xl font-black uppercase leading-tight text-indigo-100 text-left">Análise automática de editais e geração de propostas sobre o timbrado Smart Medical.</p>
                    <div className="mt-8 space-y-4">
                      <div className="flex items-center gap-3">
                        <CheckCircle className="text-emerald-400" size={20} />
                        <span className="text-emerald-300 font-bold">Extração de itens via IA</span>
                      </div>
                      <div className="flex items-center gap-3">
                        <CheckCircle className="text-emerald-400" size={20} />
                        <span className="text-emerald-300 font-bold">Análise de requisitos</span>
                      </div>
                      <div className="flex items-center gap-3">
                        <CheckCircle className="text-emerald-400" size={20} />
                        <span className="text-emerald-300 font-bold">Geração de proposta</span>
                      </div>
                    </div>
                  </div>
               </div>
            )}
            {damaStep === 'success' && (
               <div className="bg-white p-20 rounded-[6rem] shadow-3xl border-4 border-emerald-100 text-center space-y-12 animate-in zoom-in-95 duration-500 text-left">
                  <CheckCircle size={120} className="mx-auto text-emerald-500 shadow-xl"/>
                  <h3 className="text-6xl font-black text-slate-800 uppercase tracking-tighter italic leading-none text-center">Kit Licitação Pronto!</h3>
                  <div className="flex gap-8 justify-center">
                     <button 
                       onClick={baixarKitDama}
                       className="bg-emerald-600 text-white px-20 py-10 rounded-[4rem] font-black text-2xl uppercase shadow-2xl hover:bg-emerald-700 border-b-[15px] border-emerald-800 active:translate-y-4 flex items-center gap-4"
                       data-testid="btn-baixar-zip"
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

        {/* VIEW: PREÇOS (HISTÓRICO 24 MESES) */}
        <div className={activeTab === 'precos' ? 'block space-y-10 animate-in fade-in duration-500' : 'hidden'} id="view-precos" data-testid="view-precos">
             <div className="text-center space-y-4 mb-10 text-left leading-none">
                <h2 className="text-5xl font-black text-slate-800 uppercase tracking-tighter italic text-left leading-none">Central de Preços</h2>
                <p className="text-slate-500 text-xl font-medium uppercase tracking-widest text-left leading-none">Consulta histórica de medicamentos (Últimos 24 meses)</p>
             </div>
             <form onSubmit={(e) => { e.preventDefault(); buscarPrecos(); }} className="bg-white p-8 rounded-[3.5rem] shadow-xl border border-slate-100 flex gap-4 text-left shadow-inner">
                <div className="flex-grow relative text-left">
                   <TrendingUp className="absolute left-6 top-1/2 -translate-y-1/2 text-emerald-500" size={32} />
                   <input 
                     type="text" 
                     placeholder="Pesquisar preço histórico governamental..." 
                     className="w-full pl-20 pr-10 py-8 bg-slate-50 border-2 border-slate-100 rounded-[2.5rem] text-2xl font-bold outline-none focus:border-emerald-500 text-left"
                     value={precosTerm}
                     onChange={(e) => setPrecosTerm(e.target.value)}
                     data-testid="input-precos"
                   />
                </div>
                <button 
                  type="submit"
                  disabled={loadingPrecos}
                  className="bg-emerald-600 text-white px-14 rounded-[2.5rem] font-black uppercase text-sm shadow-xl hover:bg-emerald-700 transition-all active:scale-95 disabled:opacity-50"
                  data-testid="btn-pesquisar-precos"
                >
                  {loadingPrecos ? <Loader2 className="animate-spin" size={24} /> : 'Pesquisar'}
                </button>
             </form>

             {/* Resultados de Preços */}
             {precosResults.length > 0 && (
               <div className="space-y-4">
                 {precosResults.map((item, idx) => (
                   <div key={idx} className="bg-white p-6 rounded-3xl shadow border border-slate-200">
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

             {!loadingPrecos && precosResults.length === 0 && precosTerm && (
               <div className="py-20 text-center text-slate-300 font-black uppercase tracking-widest text-xs border-2 border-dashed border-slate-200 rounded-[4rem]">
                 Nenhum resultado encontrado para "{precosTerm}"
               </div>
             )}
        </div>

        {/* CONFIGURAÇÕES (GESTÃO DE EMPRESAS) */}
        <div className={activeTab === 'settings' ? 'block space-y-10 animate-in fade-in duration-500' : 'hidden'} id="view-settings" data-testid="view-settings">
             <h2 className="text-4xl font-black text-slate-800 uppercase tracking-tighter italic text-left">Configurações de Faturamento</h2>
             <div className="grid gap-6">
                {companies.map(company => (
                  <div key={company.id} className="bg-white p-8 rounded-[3rem] border border-slate-200 flex justify-between items-center shadow-sm">
                     <div className="flex items-center gap-6 text-left">
                        <div className="p-5 bg-blue-50 text-blue-600 rounded-3xl"><Building size={32}/></div>
                        <div className="text-left">
                           <p className="text-2xl font-black text-slate-800 uppercase leading-tight">{company.name}</p>
                           <p className="text-slate-400 font-bold uppercase text-xs tracking-widest">CNPJ: {company.cnpj}</p>
                        </div>
                     </div>
                     <button className="p-4 text-slate-300 hover:text-blue-600 transition-all"><PenTool size={28}/></button>
                  </div>
                ))}
             </div>
        </div>
      </main>

      <footer className="p-16 bg-white border-t-2 border-slate-200 flex flex-col md:flex-row justify-between items-center gap-12 mt-auto text-left">
        <div className="flex items-center gap-10 text-left">
           <span className="text-3xl font-black text-blue-600">GSM</span>
           <div className="w-px h-12 bg-slate-300 hidden md:block"></div>
           <span className="text-sm font-black text-slate-400 uppercase tracking-[0.7em] text-left">GSM Smart Intelligence © 2026</span>
        </div>
        <span className="flex items-center gap-6 text-indigo-600 bg-indigo-50 px-14 py-8 rounded-full border-4 border-indigo-100 shadow-3xl font-black tracking-[0.2em] uppercase text-lg animate-pulse">
          <BriefcaseBusiness size={48}/> v25.1 Consolidação de Elite
        </span>
      </footer>
    </div>
  );
}
