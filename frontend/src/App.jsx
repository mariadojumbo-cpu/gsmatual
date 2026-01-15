import React, { useState, useEffect, useCallback } from 'react';
import { 
  Search, ListChecks, Trash2, Plus, Mail, Download, Database, 
  Zap, ShieldCheck, TrendingUp, Activity, Globe, FileDown, Upload, 
  FileArchive, X, Scale, Settings, Building, ChevronRight, MapPin, 
  Hash, Tag, Clock, CheckCircle, RefreshCw, User, PenTool, Radar, BriefcaseBusiness,
  Loader2, AlertCircle
} from 'lucide-react';
import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function App() {
  const [activeTab, setActiveTab] = useState('search'); 
  const [searchTerm, setSearchTerm] = useState('');
  const [searchCity, setSearchCity] = useState('');
  const [selectedUF, setSelectedUF] = useState('');
  const [selectedRadarId, setSelectedRadarId] = useState(null);
  const [damaStep, setDamaStep] = useState('upload');
  
  // Estados de busca - P0: Conectar à API real
  const [results, setResults] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [searchError, setSearchError] = useState(null);

  // Estados de Listas (Minhas Listas)
  const [quickLists, setQuickLists] = useState([]);
  const [showNewListForm, setShowNewListForm] = useState(false);
  const [newListName, setNewListName] = useState('');
  const [newListKeywords, setNewListKeywords] = useState('');

  // Estados de Radares (E-mail Alerts)
  const [alertRadares, setAlertRadares] = useState([]);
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

  // Empresas Smart Medical (UI Only)
  const companies = [
    { id: 'c1', name: 'Smart Medical - Matriz SP', cnpj: '11.111.111/0001-11' },
    { id: 'c2', name: 'Smart Medical - Filial SC', cnpj: '22.222.222/0001-22' },
    { id: 'c3', name: 'GSM Distribuidora Eireli', cnpj: '33.333.333/0001-33' },
    { id: 'c4', name: 'Smart Importação Logística', cnpj: '44.444.444/0001-44' }
  ];

  // Carregar dados iniciais
  useEffect(() => {
    carregarListas();
    carregarRadares();
  }, []);

  // ============== HIGHLIGHT ==============
  const highlightText = (text, highlight) => {
    if (!text) return '';
    if (!highlight || !highlight.trim()) return text;
    try {
      const parts = String(text).split(new RegExp(`(${highlight})`, 'gi'));
      return <span>{parts.map((p, i) => p.toLowerCase() === highlight.toLowerCase() ? <mark key={i} className="bg-yellow-300">{p}</mark> : p)}</span>;
    } catch { return text; }
  };

  // ============== LISTAS (MINHAS LISTAS) ==============
  const carregarListas = async () => {
    try {
      const res = await axios.get(`${API}/listas`);
      setQuickLists((res.data.listas || []).map(l => ({ 
        id: l.id, 
        name: l.nome, 
        keywords: (l.medicamentos || []).join(', ') 
      })));
    } catch {
      // Fallback para demonstração
      setQuickLists([
        { id: 'ql1', name: 'Paloma', keywords: 'insulina, seringa' }, 
        { id: 'ql2', name: 'Claudio', keywords: 'prolia, denosumabe' }
      ]);
    }
  };

  const criarLista = async () => {
    if (!newListName.trim()) return;
    try {
      await axios.post(`${API}/listas`, { 
        nome: newListName, 
        medicamentos: newListKeywords.split(',').map(k => k.trim()).filter(Boolean) 
      });
      setShowNewListForm(false); 
      setNewListName(''); 
      setNewListKeywords('');
      carregarListas();
    } catch (e) { 
      alert(e.response?.data?.detail || 'Erro ao criar lista'); 
    }
  };

  const deletarLista = async (id) => {
    if (!window.confirm('Deletar esta lista?')) return;
    try { 
      await axios.delete(`${API}/listas/${id}`); 
      carregarListas(); 
    } catch {}
  };

  // ============== RADARES (E-MAIL ALERTS) ==============
  const carregarRadares = async () => {
    try {
      const res = await axios.get(`${API}/radares`);
      setAlertRadares((res.data.radares || []).map(r => ({ 
        id: r.id, 
        name: r.nome, 
        email: r.email, 
        freq: r.frequencia, 
        terms: r.termos 
      })));
    } catch {
      // Fallback para demonstração
      setAlertRadares([
        { id: 'r1', name: 'Radar Comercial SC', email: 'vendas.sc@gsm.com.br', freq: '8h', terms: 'canabidiol' }
      ]);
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
    } catch (e) { 
      alert(e.response?.data?.detail || 'Erro ao criar radar'); 
    }
  };

  const atualizarRadar = async (id, data) => {
    try { 
      await axios.put(`${API}/radares/${id}`, data); 
      carregarRadares(); 
    } catch {}
  };

  const deletarRadar = async (id) => {
    if (!window.confirm('Deletar este radar?')) return;
    try { 
      await axios.delete(`${API}/radares/${id}`); 
      carregarRadares(); 
    } catch {}
  };

  // ============== BUSCA PRINCIPAL (P0 - CONEXÃO API REAL) ==============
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
      
      const res = await axios.get(`${API}/search/local?${params.toString()}`);
      
      // Mapear resultados da API para o formato do card v30.0
      setResults((res.data.resultados || []).map(e => ({
        id: e.id || e.hash_dedup || e.id_externo || `${Date.now()}-${Math.random()}`,
        uasg: e.uasg || e.cnpj_orgao || 'N/A',
        portal: e.fonte || 'PNCP',
        licitacao_num: e.numero_processo || e.numero_licitacao || 'N/A',
        orgao: e.orgao || 'Órgão não informado',
        cidade: e.municipio || '',
        uf: e.uf || '',
        objeto: e.objeto || e.medicamento || 'Objeto não informado',
        data_pub: e.data_publicacao ? new Date(e.data_publicacao).toLocaleDateString('pt-BR') : '-',
        data_limite: e.data_abertura ? new Date(e.data_abertura).toLocaleString('pt-BR') : '-',
        valor_total: e.valor_total ? `R$ ${Number(e.valor_total).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}` : 'A definir',
        link_portal: e.link_edital || e.link_pncp || '#',
        status: e.status_oportunidade || 'ATIVA',
        // Tabela de Itens (Alta Densidade v30.0)
        itens: (e.itens_correspondentes || e.itens || []).length > 0 
          ? (e.itens_correspondentes || e.itens || []).map((it, idx) => ({
              id: it.numero_item || String(idx + 1),
              desc: it.descricao || it.nome || 'Item',
              qtd: it.quantidade || '-',
              total: it.valor_total ? `R$ ${Number(it.valor_total).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}` : '-'
            }))
          : [{ 
              id: '1', 
              desc: e.medicamento || (e.objeto?.substring(0, 80)) || 'Item principal', 
              qtd: '-', 
              total: e.valor_total ? `R$ ${Number(e.valor_total).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}` : '-' 
            }]
      })));
    } catch (err) {
      console.error('Erro na busca:', err);
      setSearchError('Erro ao buscar editais. Tente novamente.');
      setResults([]);
    } finally { 
      setIsLoading(false); 
    }
  }, []);

  // REGRA DE HIGIENE v30.0: Selecionar Radar/Lista limpa busca manual
  const handleSelectRadar = (id, keywords) => {
    setSelectedRadarId(id);
    setSearchTerm(""); // REGRA: Limpa busca manual
    setSearchCity("");
    setSelectedUF("");
    // Disparar busca com as keywords da lista
    if (keywords) {
      executarBusca(keywords, '', '');
    }
  };

  // REGRA DE HIGIENE v30.0: Digitar manual desmarca radar/lista
  const handleManualTyping = (val) => {
    setSearchTerm(val);
    if (val !== "") setSelectedRadarId(null); // REGRA: Desmarca lista ao digitar
  };

  const handleSearchSubmit = (e) => {
    e?.preventDefault();
    executarBusca(searchTerm, searchCity, selectedUF);
  };

  // ============== PREÇOS ==============
  const buscarPrecos = async () => {
    if (!precosTerm.trim()) return;
    setLoadingPrecos(true);
    try {
      const res = await axios.get(`${API}/precos/search?q=${encodeURIComponent(precosTerm)}`);
      setPrecosResults(res.data.resultados || []);
    } catch { 
      setPrecosResults([]); 
    } finally { 
      setLoadingPrecos(false); 
    }
  };

  // ============== DAMA IA ==============
  const handleEditalUpload = (e) => { 
    if (e.target.files?.[0]?.type === 'application/pdf') setEditalFile(e.target.files[0]); 
  };
  const handleTimbradoUpload = (e) => { 
    if (e.target.files?.[0]) setTimbradoFile(e.target.files[0]); 
  };

  const processarDama = async () => {
    if (!editalFile || !timbradoFile) { 
      alert('Selecione os dois arquivos'); 
      return; 
    }
    setDamaProcessing(true);
    try {
      const fd = new FormData();
      fd.append('edital', editalFile);
      fd.append('timbrado', timbradoFile);
      const res = await axios.post(`${API}/dama/process`, fd, { 
        headers: { 'Content-Type': 'multipart/form-data' }, 
        responseType: 'blob' 
      });
      setDamaResult(window.URL.createObjectURL(new Blob([res.data], { type: 'application/zip' })));
      setDamaStep('success');
    } catch { 
      alert('Erro no processamento DAMA IA.'); 
    } finally { 
      setDamaProcessing(false); 
    }
  };

  const baixarKitDama = () => {
    if (damaResult) { 
      const a = document.createElement('a'); 
      a.href = damaResult; 
      a.download = 'kit_licitacao_gsm.zip'; 
      document.body.appendChild(a); 
      a.click(); 
      document.body.removeChild(a); 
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
      
      {/* Header Unificado - Preservar Cores e Estilo v10 */}
      <header className="bg-[#0F172A] text-white p-6 sticky top-0 z-50 shadow-2xl border-b-4 border-blue-600">
        <div className="max-w-7xl mx-auto flex justify-between items-center text-left">
          <div className="flex items-center gap-10">
            <div className="bg-white p-3 rounded-2xl shadow-xl flex items-center justify-center transform hover:scale-105 transition-all">
               <img src="LOGO-2-2048x828.png" alt="GSM" className="h-12 w-auto object-contain" onError={(e) => { e.target.style.display = 'none'; e.target.parentNode.innerHTML = '<span class="text-2xl font-black text-blue-600">GSM</span>'; }} />
            </div>
            <div className="hidden lg:block text-left">
              <h1 className="text-2xl font-black uppercase italic text-indigo-400 leading-none tracking-tighter">Buscador GSM</h1>
              <p className="text-[10px] text-emerald-400 font-bold uppercase tracking-[0.2em] mt-1 flex items-center gap-2 text-left">
                <ShieldCheck size={16}/> v30.0 - Reconstituição Integral v10
              </p>
            </div>
          </div>
          <nav className="flex bg-slate-800 p-1.5 rounded-2xl border border-slate-700 shadow-inner overflow-x-auto">
            <button onClick={() => setActiveTab('search')} className={`px-5 py-3 rounded-xl text-[10px] font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'search' ? 'bg-blue-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`} data-testid="tab-pesquisa"><Search size={24}/> Pesquisa</button>
            <button onClick={() => setActiveTab('lists')} className={`px-5 py-3 rounded-xl text-[10px] font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'lists' ? 'bg-indigo-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`} data-testid="tab-listas"><ListChecks size={24}/> Minhas Listas</button>
            <button onClick={() => setActiveTab('radar')} className={`px-5 py-3 rounded-xl text-[10px] font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'radar' ? 'bg-emerald-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`} data-testid="tab-radares"><Radar size={24}/> Radares</button>
            <button onClick={() => setActiveTab('precos')} className={`px-5 py-3 rounded-xl text-[10px] font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'precos' ? 'bg-amber-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`} data-testid="tab-precos"><TrendingUp size={24}/> Preços</button>
            <button onClick={() => setActiveTab('dama')} className={`px-5 py-3 rounded-xl text-[10px] font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'dama' ? 'bg-purple-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`} data-testid="tab-dama"><Zap size={24}/> DAMA IA</button>
            <button className="px-4 py-3 text-slate-400 hover:text-white"><Settings size={32}/></button>
          </nav>
        </div>
      </header>

      <main className="max-w-7xl mx-auto p-6 md:p-10 w-full flex-grow text-left">
        
        {/* VIEW: PESQUISA (RESTAURADO v10) */}
        <div className={activeTab === 'search' ? 'block space-y-10 animate-in fade-in duration-500' : 'hidden'} id="tab-search" data-testid="view-pesquisa">
             <form onSubmit={handleSearchSubmit} className="bg-white p-8 rounded-[3.5rem] shadow-xl border border-slate-100 grid grid-cols-1 md:grid-cols-12 gap-4 text-left">
                <div className="md:col-span-5 relative text-left">
                   <Search className="absolute left-5 top-1/2 -translate-y-1/2 text-slate-400" size={24} />
                   <input type="text" placeholder="Medicamento ou NCM..." className="w-full pl-14 pr-4 py-5 bg-slate-50 border-2 border-slate-100 rounded-2xl outline-none font-bold text-lg text-left" value={searchTerm} onChange={(e) => handleManualTyping(e.target.value)} data-testid="input-busca" />
                </div>
                <div className="md:col-span-3 relative text-left">
                   <MapPin className="absolute left-5 top-1/2 -translate-y-1/2 text-slate-400" size={24} />
                   <input type="text" placeholder="Cidade/Município..." className="w-full pl-14 pr-4 py-5 bg-slate-50 border-2 border-slate-100 rounded-2xl outline-none font-bold text-lg text-left" value={searchCity} onChange={(e) => setSearchCity(e.target.value)} data-testid="input-cidade" />
                </div>
                <div className="md:col-span-2 text-left">
                   <select className="w-full p-5 bg-slate-50 border-2 border-slate-100 rounded-[2rem] outline-none font-bold text-lg appearance-none text-left" value={selectedUF} onChange={(e) => setSelectedUF(e.target.value)} data-testid="select-uf">
                      <option value="">Brasil Full</option><option value="SC">SC</option><option value="SP">SP</option><option value="RJ">RJ</option><option value="MG">MG</option><option value="PR">PR</option><option value="RS">RS</option><option value="BA">BA</option><option value="PE">PE</option><option value="CE">CE</option><option value="GO">GO</option><option value="DF">DF</option>
                   </select>
                </div>
                <button type="submit" disabled={isLoading} className="md:col-span-2 bg-blue-600 text-white rounded-2xl font-black uppercase text-xs shadow-lg hover:bg-blue-700 transition-all active:scale-95 disabled:opacity-50 flex items-center justify-center gap-2" data-testid="btn-buscar">
                  {isLoading ? <Loader2 className="animate-spin" size={20}/> : null} Buscar
                </button>
             </form>

             {/* RADARES RÁPIDOS v10 */}
             <div className="flex flex-wrap gap-3 px-4 text-left">
                <p className="text-[10px] font-black text-slate-400 uppercase tracking-widest w-full mb-1">Radares de Atalho:</p>
                {quickLists.map(r => (
                   <button key={r.id} onClick={() => handleSelectRadar(r.id, r.keywords)} className={`px-6 py-2 rounded-full border-2 text-[10px] font-black uppercase tracking-widest transition-all ${selectedRadarId === r.id ? 'bg-blue-600 text-white border-blue-400 shadow-md' : 'bg-white text-slate-400 border-slate-100 hover:border-blue-200'}`} data-testid={`radar-atalho-${r.id}`}>{r.name}</button>
                ))}
             </div>

             {/* LOADING STATE */}
             {isLoading && (
               <div className="py-20 text-center">
                 <Loader2 className="animate-spin mx-auto text-blue-500 mb-4" size={48}/>
                 <p className="text-slate-400 font-bold uppercase tracking-widest text-sm">Buscando editais...</p>
               </div>
             )}

             {/* ERROR STATE */}
             {searchError && (
               <div className="bg-red-50 border-2 border-red-200 rounded-3xl p-6 flex items-center gap-4 text-red-700">
                 <AlertCircle size={24}/>
                 <span className="font-bold">{searchError}</span>
               </div>
             )}

             {/* RESULTADOS (Obrigatório manter o layout de Alta Densidade) */}
             {!isLoading && !searchError && results.length > 0 && (
               <div className="grid gap-12 text-left" data-testid="resultados-container">
                  <h2 className="text-2xl font-black text-slate-800 uppercase">{results.length} RESULTADOS ENCONTRADOS</h2>
                  {results.map(bid => (
                    <div key={bid.id} className="bg-white rounded-[3rem] shadow-sm border border-slate-200 overflow-hidden hover:shadow-2xl transition-all text-left" data-testid={`resultado-${bid.id}`}>
                       <div className="bg-[#F8FAFC] px-10 py-5 border-b flex flex-wrap justify-between items-center gap-4 text-[10px] font-black uppercase text-slate-500 tracking-wider">
                          <div className="flex gap-8 items-center text-left">
                             <span className="flex items-center gap-2 text-left font-black"><Database size={16} className="text-blue-600"/>Portal: {bid.portal}</span>
                             <span className="flex items-center gap-2 text-left font-black"><Hash size={16}/>UASG: {bid.uasg}</span>
                          </div>
                          <span className="bg-blue-600 text-white px-4 py-1.5 rounded-lg shadow-sm font-black">LICITAÇÃO: {bid.licitacao_num}</span>
                       </div>
                       <div className="p-10 text-left">
                          <div className="flex flex-col lg:flex-row justify-between items-start gap-10 mb-10 text-left">
                             <div className="flex-1 space-y-5 text-left text-left">
                                <h2 className="text-sm font-black text-blue-600 uppercase tracking-tight text-left">{bid.cidade} - {bid.uf} / {bid.orgao}</h2>
                                <h3 className="text-3xl font-black text-slate-800 leading-tight uppercase text-left">{highlightText(bid.objeto, searchTerm)}</h3>
                                <div className="flex flex-wrap gap-10 text-xs font-bold text-slate-500 text-left">
                                   <div className="space-y-1 text-left"><p className="text-[9px] uppercase text-slate-400 text-left font-black tracking-widest">Publicação</p>{bid.data_pub}</div>
                                   <div className="space-y-1 text-red-600 font-black text-left"><p className="text-[9px] uppercase text-red-400 text-left font-black tracking-widest">Abertura</p><Clock size={16} className="inline mr-1"/> {bid.data_limite}</div>
                                </div>
                             </div>
                             <div className="bg-blue-50 p-8 rounded-[2.5rem] border-2 border-blue-100 text-right min-w-[300px]">
                                <p className="text-[10px] font-black text-blue-400 uppercase mb-2 tracking-widest">Valor Estimado</p>
                                <p className="text-4xl font-black text-blue-800 tracking-tighter italic">{bid.valor_total}</p>
                             </div>
                          </div>

                          {/* TABELA DE ITENS (A VOLTA DOS DADOS DETALHADOS) */}
                          <div className="rounded-[2.5rem] border border-slate-200 overflow-hidden mb-10 shadow-inner text-left">
                             <table className="w-full text-left text-[12px] border-collapse">
                                <thead className="bg-slate-100 text-slate-500 font-black uppercase tracking-widest text-left">
                                   <tr><th className="px-8 py-5 text-left">Item</th><th className="px-8 py-5 text-left">Descrição Técnica do Medicamento</th><th className="px-8 py-5 text-left">Qtd</th><th className="px-8 py-5 text-right">Total Estimado</th></tr>
                                </thead>
                                <tbody className="divide-y divide-slate-200 font-bold text-slate-700 uppercase text-left">
                                   {bid.itens.map((i, idx) => (
                                      <tr key={`${bid.id}-item-${i.id || idx}`} className="hover:bg-slate-50 transition-colors text-left">
                                         <td className="px-8 py-6 text-blue-600 font-black text-left">#{i.id}</td>
                                         <td className="px-8 py-6 text-left">{highlightText(i.desc, searchTerm)} <span className="ml-3 bg-yellow-400 text-black text-[9px] px-3 py-1 rounded-full font-black shadow-sm text-left">CONFIRMADO</span></td>
                                         <td className="px-8 py-6 text-left">{i.qtd}</td>
                                         <td className="px-8 py-6 text-right text-slate-900 font-black italic">{i.total}</td>
                                      </tr>
                                   ))}
                                </tbody>
                             </table>
                          </div>
                          <button onClick={() => window.open(bid.link_portal, '_blank')} className="w-full flex items-center justify-center gap-4 bg-emerald-600 text-white py-6 rounded-3xl font-black text-sm hover:bg-emerald-700 transition-all shadow-xl uppercase tracking-widest active:scale-95" data-testid={`btn-download-${bid.id}`}><Download size={24}/> Baixar Edital Oficial (PDF/ZIP)</button>
                       </div>
                    </div>
                  ))}
               </div>
             )}

             {/* EMPTY STATE */}
             {!isLoading && !searchError && results.length === 0 && (
               <div className="py-20 text-center text-slate-300 font-black uppercase tracking-widest text-xs border-2 border-dashed border-slate-200 rounded-[4rem]" data-testid="empty-state">
                 Digite um termo e clique em Buscar para encontrar editais
               </div>
             )}
        </div>

        {/* VIEW: MINHAS LISTAS (RESTAURADO v10) */}
        <div className={activeTab === 'lists' ? 'block space-y-10 animate-in fade-in duration-500 text-left' : 'hidden'} id="tab-lists" data-testid="view-listas">
             <div className="flex justify-between items-center text-left">
                <h2 className="text-4xl font-black text-slate-800 uppercase tracking-tighter italic text-left">Minhas Listas / Atalhos</h2>
                <button onClick={() => setShowNewListForm(true)} className="bg-indigo-600 text-white px-10 py-5 rounded-[2rem] font-black text-xs uppercase flex items-center gap-3 shadow-xl hover:bg-indigo-700 transition-all" data-testid="btn-nova-lista"><Plus size={24}/> Nova Lista</button>
             </div>

             {showNewListForm && (
               <div className="bg-white p-8 rounded-[3rem] shadow-xl border-2 border-indigo-200 space-y-4">
                 <h3 className="text-xl font-black text-slate-800">Nova Lista</h3>
                 <input type="text" placeholder="Nome da lista..." className="w-full p-4 bg-slate-50 border-2 border-slate-100 rounded-2xl font-bold" value={newListName} onChange={(e) => setNewListName(e.target.value)} data-testid="input-nome-lista" />
                 <textarea placeholder="Keywords (separadas por vírgula)..." className="w-full p-4 bg-slate-50 border-2 border-slate-100 rounded-2xl font-bold h-24" value={newListKeywords} onChange={(e) => setNewListKeywords(e.target.value)} data-testid="input-keywords-lista" />
                 <div className="flex gap-4">
                   <button onClick={criarLista} className="bg-indigo-600 text-white px-8 py-3 rounded-xl font-bold" data-testid="btn-salvar-lista">Salvar</button>
                   <button onClick={() => setShowNewListForm(false)} className="bg-slate-200 px-8 py-3 rounded-xl font-bold">Cancelar</button>
                 </div>
               </div>
             )}

             <div className="grid grid-cols-1 md:grid-cols-2 gap-8 text-left">
                {quickLists.map(list => (
                  <div key={list.id} className="bg-white p-10 rounded-[4rem] shadow-xl border border-slate-200 relative overflow-hidden text-left group">
                     <div className="absolute top-0 left-0 w-3 h-full bg-indigo-500 group-hover:w-5 transition-all shadow-xl"></div>
                     <div className="space-y-6 text-left">
                        <h3 className="text-3xl font-black text-slate-800 uppercase leading-none text-left">{list.name}</h3>
                        <p className="text-slate-500 text-sm font-bold h-20 overflow-hidden uppercase text-left">{list.keywords || 'Nenhum termo configurado'}</p>
                        <div className="flex gap-3">
                          <button onClick={() => { handleSelectRadar(list.id, list.keywords); setActiveTab('search'); }} className="flex-1 bg-slate-900 text-white py-6 rounded-[2rem] font-black uppercase text-xs tracking-widest hover:bg-indigo-600 transition-all shadow-lg flex items-center justify-center gap-4 active:scale-95" data-testid={`btn-pesquisar-lista-${list.id}`}>
                             <Search size={22}/> Pesquisar esta Lista agora
                          </button>
                          <button onClick={() => deletarLista(list.id)} className="p-4 text-slate-300 hover:text-red-500 transition-all" data-testid={`btn-deletar-lista-${list.id}`}><Trash2 size={24}/></button>
                        </div>
                     </div>
                  </div>
                ))}
             </div>
        </div>

        {/* VIEW: RADARES (ALERTAS COM EMAIL) */}
        <div className={activeTab === 'radar' ? 'block space-y-10 animate-in fade-in duration-500 text-left' : 'hidden'} id="tab-radar" data-testid="view-radares">
             <div className="flex justify-between items-center text-left">
               <h2 className="text-4xl font-black text-slate-800 uppercase tracking-tighter italic text-left">Gestão de Radares (E-mail)</h2>
               <button onClick={() => setShowNewRadarForm(true)} className="bg-emerald-600 text-white px-10 py-5 rounded-[2rem] font-black text-xs uppercase flex items-center gap-3 shadow-xl hover:bg-emerald-700 transition-all" data-testid="btn-novo-radar"><Plus size={24}/> Novo Radar</button>
             </div>

             {showNewRadarForm && (
               <div className="bg-white p-8 rounded-[3rem] shadow-xl border-2 border-emerald-200 space-y-4">
                 <h3 className="text-xl font-black text-slate-800">Novo Radar</h3>
                 <input type="text" placeholder="Nome do radar..." className="w-full p-4 bg-slate-50 border-2 border-slate-100 rounded-2xl font-bold" value={newRadarName} onChange={(e) => setNewRadarName(e.target.value)} data-testid="input-nome-radar" />
                 <input type="email" placeholder="E-mail para notificações..." className="w-full p-4 bg-slate-50 border-2 border-slate-100 rounded-2xl font-bold" value={newRadarEmail} onChange={(e) => setNewRadarEmail(e.target.value)} data-testid="input-email-radar" />
                 <textarea placeholder="Termos de busca (separados por vírgula)..." className="w-full p-4 bg-slate-50 border-2 border-slate-100 rounded-2xl font-bold h-24" value={newRadarTerms} onChange={(e) => setNewRadarTerms(e.target.value)} data-testid="input-termos-radar" />
                 <select className="w-full p-4 bg-slate-50 border-2 border-slate-100 rounded-2xl font-bold" value={newRadarFreq} onChange={(e) => setNewRadarFreq(e.target.value)} data-testid="select-freq-radar">
                   <option value="8h">8 em 8 horas</option>
                   <option value="12h">12 em 12 horas</option>
                   <option value="24h">Diário</option>
                 </select>
                 <div className="flex gap-4">
                   <button onClick={criarRadar} className="bg-emerald-600 text-white px-8 py-3 rounded-xl font-bold" data-testid="btn-salvar-radar">Salvar</button>
                   <button onClick={() => setShowNewRadarForm(false)} className="bg-slate-200 px-8 py-3 rounded-xl font-bold">Cancelar</button>
                 </div>
               </div>
             )}

             <div className="grid gap-8 text-left">
                {alertRadares.map(radar => (
                  <div key={radar.id} className="bg-white p-10 rounded-[4rem] shadow-xl border border-slate-200 relative overflow-hidden text-left" data-testid={`radar-${radar.id}`}>
                     <div className="absolute top-0 left-0 w-3 h-full bg-emerald-500 shadow-xl"></div>
                     <div className="grid md:grid-cols-2 gap-12 text-left">
                        <div className="space-y-6 text-left">
                           <input className="text-3xl font-black text-slate-800 outline-none w-full bg-transparent text-left font-black" defaultValue={radar.name} onBlur={(e) => atualizarRadar(radar.id, { nome: e.target.value })} />
                           <textarea className="w-full p-8 bg-slate-50 border-2 border-slate-100 rounded-[3rem] h-40 font-bold text-lg outline-none focus:border-emerald-400 text-left" defaultValue={radar.terms} onBlur={(e) => atualizarRadar(radar.id, { termos: e.target.value })} />
                        </div>
                        <div className="space-y-8 flex flex-col justify-between text-left">
                           <div className="grid gap-4 text-left">
                              <div className="bg-blue-50/50 p-6 rounded-[2.5rem] border-2 border-blue-100 space-y-2 text-left">
                                 <label className="text-[10px] font-black text-blue-400 uppercase tracking-widest ml-4 flex items-center gap-2 text-left font-black"><Mail size={16}/> Notificar E-mail:</label>
                                 <input className="w-full bg-transparent border-none outline-none font-black text-xl text-blue-900 text-left" defaultValue={radar.email} onBlur={(e) => atualizarRadar(radar.id, { email: e.target.value })} />
                              </div>
                              <div className="bg-slate-50 p-6 rounded-[2.5rem] border-2 border-slate-100 flex justify-between items-center text-left">
                                 <div className="flex items-center gap-3 text-left font-black">
                                    <Clock size={20} className="text-emerald-500"/>
                                    <span className="text-[10px] font-black text-slate-400 uppercase tracking-widest text-left">Frequência:</span>
                                 </div>
                                 <select className="bg-transparent font-black text-emerald-700 outline-none text-left" defaultValue={radar.freq} onChange={(e) => atualizarRadar(radar.id, { frequencia: e.target.value })}>
                                    <option value="8h">8 em 8 horas</option><option value="12h">12 em 12 horas</option><option value="24h">Diário</option>
                                 </select>
                              </div>
                           </div>
                           <div className="flex justify-end gap-4">
                             <button onClick={() => deletarRadar(radar.id)} className="p-4 text-slate-300 hover:text-red-500 transition-all" data-testid={`btn-deletar-radar-${radar.id}`}><Trash2 size={28}/></button>
                             <button className="bg-slate-900 text-white px-10 py-5 rounded-[2rem] font-black uppercase text-xs tracking-widest shadow-xl hover:bg-black transition-all">Salvar Radar</button>
                           </div>
                        </div>
                     </div>
                  </div>
                ))}
                {alertRadares.length === 0 && (
                  <div className="py-20 text-center text-slate-300 font-black uppercase tracking-widest text-xs border-2 border-dashed border-slate-200 rounded-[4rem]">Nenhum radar configurado</div>
                )}
             </div>
        </div>

        {/* VIEW: DAMA IA (INTEGRADO v10) */}
        <div className={activeTab === 'dama' ? 'block space-y-12 animate-in fade-in duration-700 text-left' : 'hidden'} id="tab-dama" data-testid="view-dama">
            {damaStep === 'upload' && (
               <div className="grid lg:grid-cols-2 gap-12 text-left">
                  <div className="space-y-8 bg-white p-12 rounded-[5rem] shadow-2xl border border-slate-100 text-left text-left">
                     <div className="space-y-5 text-left text-left text-left">
                        <label className="text-xs font-black text-slate-400 uppercase tracking-widest ml-6 flex items-center gap-2 text-left font-black text-left"><FileArchive size={20}/> 1. Subir PDF do Edital Oficial</label>
                        <label className="border-4 border-dashed border-indigo-100 bg-slate-50 p-14 rounded-[4rem] text-center space-y-5 cursor-pointer hover:bg-indigo-50 transition-all group shadow-inner block">
                           <input type="file" accept=".pdf" onChange={handleEditalUpload} className="hidden" data-testid="input-edital-pdf" />
                           <Upload size={60} className="mx-auto text-indigo-400 group-hover:scale-110 transition-transform"/>
                           <p className="text-lg font-black text-slate-700 uppercase leading-none text-left text-center">{editalFile ? editalFile.name : 'Arraste o Edital oficial aqui'}</p>
                           {editalFile && <CheckCircle className="mx-auto text-green-500" size={32}/>}
                        </label>
                     </div>
                     <div className="space-y-5 pt-8 border-t border-slate-100 text-left text-left text-left">
                        <label className="text-xs font-black text-slate-400 uppercase tracking-widest ml-6 flex items-center gap-2 text-left font-black text-left text-left"><PenTool size={20}/> 2. Subir Word de Timbrado (.docx)</label>
                        <label className="border-4 border-dashed border-emerald-100 bg-emerald-50/30 p-14 rounded-[4rem] text-center space-y-5 cursor-pointer hover:bg-emerald-50 transition-all group shadow-inner block">
                           <input type="file" accept=".docx" onChange={handleTimbradoUpload} className="hidden" data-testid="input-timbrado-docx" />
                           <FileDown size={60} className="mx-auto text-emerald-400 hover:scale-110 transition-transform"/>
                           <p className="text-sm font-black text-slate-700 uppercase italic text-left leading-none text-center text-left">{timbradoFile ? timbradoFile.name : 'Injeção na tag {{TEXTO_DAMA}}'}</p>
                           {timbradoFile && <CheckCircle className="mx-auto text-green-500" size={32}/>}
                        </label>
                     </div>
                     <button onClick={processarDama} disabled={damaProcessing || !editalFile || !timbradoFile} className="w-full bg-slate-900 text-white py-10 rounded-[4rem] font-black uppercase text-xl shadow-2xl hover:bg-black transition-all flex items-center justify-center gap-6 border-b-[15px] border-slate-700 active:translate-y-4 disabled:opacity-50" data-testid="btn-gerar-kit">
                       {damaProcessing ? <><Loader2 className="animate-spin" size={32}/> PROCESSANDO...</> : 'GERAR KIT v30.0'}
                     </button>
                  </div>
                  <div className="bg-slate-900 text-white p-16 rounded-[6rem] shadow-3xl relative overflow-hidden flex flex-col justify-center border-2 border-indigo-500/30 text-left"><div className="absolute -top-16 -right-16 opacity-10"><Scale size={320}/></div><h3 className="text-sm font-black text-indigo-400 uppercase mb-10 tracking-[0.4em] text-left font-black">Motor de Inteligência</h3><p className="text-3xl font-black uppercase leading-tight text-indigo-100 text-left text-left">Geração automática de propostas em Word sobre o papel timbrado da Smart Medical.</p></div>
               </div>
            )}
            {damaStep === 'success' && (
               <div className="bg-white p-20 rounded-[6rem] shadow-3xl border-4 border-emerald-100 text-center space-y-12 animate-in zoom-in-95 duration-500 text-left text-center">
                  <CheckCircle size={120} className="mx-auto text-emerald-500 shadow-xl"/><h3 className="text-6xl font-black text-slate-800 uppercase tracking-tighter italic leading-none text-center text-left text-center text-left text-left">Kit Licitação Pronto!</h3>
                  <div className="flex gap-8 justify-center">
                     <button onClick={baixarKitDama} className="bg-emerald-600 text-white px-20 py-10 rounded-[4rem] font-black text-2xl uppercase shadow-2xl hover:bg-emerald-700 border-b-[15px] border-emerald-800 active:translate-y-4" data-testid="btn-baixar-zip"><Download size={40}/> Baixar ZIP</button>
                     <button onClick={resetarDama} className="bg-slate-100 text-slate-500 px-12 py-10 rounded-[4rem] font-black text-xl uppercase hover:bg-slate-200 transition-all flex items-center gap-6 text-center text-center"><X size={40}/> Fechar e Voltar</button>
                  </div>
               </div>
            )}
        </div>

        {/* VIEW: PREÇOS (HISTÓRICO 24 MESES) */}
        <div className={activeTab === 'precos' ? 'block space-y-10 animate-in fade-in duration-500' : 'hidden'} id="tab-precos" data-testid="view-precos">
             <div className="text-center space-y-4 mb-10 text-left leading-none text-left text-left">
                <h2 className="text-5xl font-black text-slate-800 uppercase tracking-tighter italic text-left leading-none text-left text-left text-left text-left">Central de Preços</h2>
                <p className="text-slate-500 text-xl font-medium uppercase tracking-widest text-left leading-none text-left text-left text-left text-left">Consulta histórica governamental (Últimos 24 meses)</p>
             </div>
             <form onSubmit={(e) => { e.preventDefault(); buscarPrecos(); }} className="bg-white p-8 rounded-[3.5rem] shadow-xl border border-slate-100 flex gap-4 text-left shadow-inner text-left text-left">
                <div className="flex-grow relative text-left text-left">
                   <TrendingUp className="absolute left-6 top-1/2 -translate-y-1/2 text-emerald-500" size={32} />
                   <input type="text" placeholder="Pesquisar preço histórico..." className="w-full pl-20 pr-10 py-8 bg-slate-50 border-2 border-slate-100 rounded-[2.5rem] text-2xl font-bold outline-none focus:border-emerald-500 text-left text-left" value={precosTerm} onChange={(e) => setPrecosTerm(e.target.value)} data-testid="input-preco" />
                </div>
                <button type="submit" disabled={loadingPrecos} className="bg-emerald-600 text-white px-14 rounded-[2.5rem] font-black uppercase text-sm shadow-xl hover:bg-emerald-700 transition-all active:scale-95 text-center disabled:opacity-50" data-testid="btn-pesquisar-preco">
                  {loadingPrecos ? <Loader2 className="animate-spin" size={24}/> : 'Pesquisar'}
                </button>
             </form>
             {precosResults.length > 0 && (
               <div className="space-y-4">{precosResults.map((p, i) => (
                 <div key={`preco-${i}`} className="bg-white p-6 rounded-3xl shadow border border-slate-200 flex justify-between items-center">
                   <div><h4 className="font-bold text-slate-800">{p.descricao}</h4><p className="text-sm text-slate-500">{p.orgao}</p></div>
                   <div className="text-right"><p className="text-2xl font-black text-emerald-600">R$ {p.preco_unitario?.toFixed?.(2) || '-'}</p><p className="text-xs text-slate-400">{p.data}</p></div>
                 </div>
               ))}</div>
             )}
        </div>
      </main>

      <footer className="p-16 bg-white border-t-2 border-slate-200 flex flex-col md:flex-row justify-between items-center gap-12 mt-auto text-left text-left text-left text-left text-left">
        <div className="flex items-center gap-10 text-left text-left text-left">
           <img src="LOGO-2-2048x828.png" alt="GSM" className="h-12 w-auto grayscale opacity-40 hover:opacity-100 transition-opacity transform hover:scale-110 text-left text-left text-left" onError={(e) => { e.target.style.display = 'none'; }} />
           <div className="w-px h-12 bg-slate-300 hidden md:block text-left text-left"></div>
           <span className="text-sm font-black text-slate-400 uppercase tracking-[0.7em] text-left text-left text-left font-black">GSM Smart Intelligence © 2026</span>
        </div>
        <span className="flex items-center gap-6 text-blue-600 bg-blue-50 px-14 py-8 rounded-full border-4 border-blue-100 shadow-3xl font-black tracking-[0.2em] uppercase text-lg animate-pulse text-center">
          <BriefcaseBusiness size={48}/> v30.0 Reconstituição de Elite
        </span>
      </footer>
    </div>
  );
}
