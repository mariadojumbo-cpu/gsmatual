import React, { useState, useEffect } from 'react';
import { 
  Search, ListChecks, Trash2, Plus, Mail, Download, Database, 
  Zap, ShieldCheck, TrendingUp, Activity, Globe, FileDown, Upload, 
  FileArchive, X, Scale, Settings, Building, ChevronRight, MapPin, 
  Hash, Tag, Clock, CheckCircle, RefreshCw, User, PenTool, Radar, BriefcaseBusiness
} from 'lucide-react';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL + '/api';

export default function App() {
  const [activeTab, setActiveTab] = useState('search'); 
  const [searchTerm, setSearchTerm] = useState('');
  const [searchCity, setSearchCity] = useState('');
  const [selectedUF, setSelectedUF] = useState('');
  const [selectedRadarId, setSelectedRadarId] = useState(null);
  const [damaStep, setDamaStep] = useState('upload');
  const [results, setResults] = useState([]); // Desenvolvedor: Conectar P0 aqui
  const [isLoading, setIsLoading] = useState(false);

  // Listas e Radares carregados da API
  const [minhasListas, setMinhasListas] = useState([{id:1, name:'Paloma', k:'insulina'}, {id:2, name:'Claudio', k:'prolia'}]);
  const [meusRadares, setMeusRadares] = useState([{id:1, name: 'Radar Comercial SC', email: 'vendas.sc@gsm.com.br', freq: '8h', terms: 'canabidiol'}]);
  const [radaresAtalho, setRadaresAtalho] = useState([{id:'r1', name:'Paloma', k:'insulina'}, {id:'r2', name:'Claudio', k:'prolia'}]);

  // Empresas Smart Medical
  const companies = [
    { id: 'c1', name: 'Smart Medical - Matriz SP', cnpj: '11.111.111/0001-11' },
    { id: 'c2', name: 'Smart Medical - Filial SC', cnpj: '22.222.222/0001-22' },
    { id: 'c3', name: 'GSM Distribuidora Eireli', cnpj: '33.333.333/0001-33' },
    { id: 'c4', name: 'Smart Importação Logística', cnpj: '44.444.444/0001-44' }
  ];

  // Carregar dados iniciais
  useEffect(() => {
    // Carregar Listas
    axios.get(`${API}/listas`).then(res => {
      const listas = res.data.listas || [];
      if (listas.length > 0) {
        setMinhasListas(listas.map(l => ({ id: l.id, name: l.nome, k: (l.medicamentos || []).join(', ') })));
        setRadaresAtalho(listas.slice(0, 4).map(l => ({ id: l.id, name: l.nome, k: (l.medicamentos || []).join(', ') })));
      }
    }).catch(() => {});
    // Carregar Radares
    axios.get(`${API}/radares`).then(res => {
      const radares = res.data.radares || [];
      if (radares.length > 0) {
        setMeusRadares(radares.map(r => ({ id: r.id, name: r.nome, email: r.email, freq: r.frequencia, terms: r.termos })));
      }
    }).catch(() => {});
  }, []);

  // P0: Função de busca conectada à API real
  const executarBusca = async (termo, cidade, uf) => {
    if (!termo && !cidade) return;
    setIsLoading(true);
    try {
      const params = new URLSearchParams();
      if (termo) params.append('q', termo);
      if (cidade) params.append('municipio', cidade);
      if (uf) params.append('estados', uf);
      params.append('limit', '50');
      
      const res = await axios.get(`${API}/search/local?${params.toString()}`);
      
      // Mapear para o formato do card v30.0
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
        itens: (e.itens_correspondentes || e.itens || []).length > 0 
          ? (e.itens_correspondentes || e.itens || []).map((it, idx) => ({
              id: it.numero_item || String(idx + 1),
              desc: it.descricao || it.nome || 'Item',
              qtd: it.quantidade || '-',
              total: it.valor_total ? `R$ ${Number(it.valor_total).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}` : '-'
            }))
          : [{ id: '1', desc: e.medicamento || (e.objeto?.substring(0, 80)) || 'Item principal', qtd: '-', total: e.valor_total ? `R$ ${Number(e.valor_total).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}` : '-' }]
      })));
    } catch (err) {
      console.error('Erro na busca:', err);
    } finally { 
      setIsLoading(false); 
    }
  };

  const handleSelectRadar = (id, keywords) => {
    setSelectedRadarId(id);
    setSearchTerm(""); // REGRA: Limpa busca manual
    setSearchCity("");
    setSelectedUF("");
    // Disparar busca real com as keywords da lista
    if (keywords) {
      executarBusca(keywords, '', '');
    }
  };

  const handleManualTyping = (val) => {
    setSearchTerm(val);
    if (val !== "") setSelectedRadarId(null); // REGRA: Desmarca lista ao digitar
  };

  const highlightText = (text, highlight) => {
    if (!text) return '';
    if (!highlight || !highlight.trim()) return text;
    try {
      const parts = String(text).split(new RegExp(`(${highlight})`, 'gi'));
      return <span>{parts.map((p, i) => p.toLowerCase() === highlight.toLowerCase() ? <mark key={i} className="bg-yellow-300">{p}</mark> : p)}</span>;
    } catch { return text; }
  };

  return (
    <div className="min-h-screen bg-[#F1F5F9] font-sans text-slate-900 flex flex-col text-[16px]">
      
      {/* Header Unificado - Preservar Cores e Estilo v10 */}
      <header className="bg-[#0F172A] text-white p-6 sticky top-0 z-50 shadow-2xl border-b-4 border-blue-600">
        <div className="max-w-7xl mx-auto flex justify-between items-center text-left">
          <div className="flex items-center gap-10">
            <div className="bg-white p-3 rounded-2xl shadow-xl flex items-center justify-center transform hover:scale-105 transition-all">
               <img src="LOGO-2-2048x828.png" alt="GSM" className="h-12 w-auto object-contain" />
            </div>
            <div className="hidden lg:block text-left">
              <h1 className="text-2xl font-black uppercase italic text-indigo-400 leading-none tracking-tighter">Buscador GSM</h1>
              <p className="text-[10px] text-emerald-400 font-bold uppercase tracking-[0.2em] mt-1 flex items-center gap-2 text-left">
                <ShieldCheck size={16}/> v30.0 - Reconstituição Integral v10
              </p>
            </div>
          </div>
          <nav className="flex bg-slate-800 p-1.5 rounded-2xl border border-slate-700 shadow-inner overflow-x-auto">
            <button onClick={() => setActiveTab('search')} className={`px-5 py-3 rounded-xl text-[10px] font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'search' ? 'bg-blue-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`}><Search size={24}/> Pesquisa</button>
            <button onClick={() => setActiveTab('lists')} className={`px-5 py-3 rounded-xl text-[10px] font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'lists' ? 'bg-indigo-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`}><ListChecks size={24}/> Minhas Listas</button>
            <button onClick={() => setActiveTab('radar')} className={`px-5 py-3 rounded-xl text-[10px] font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'radar' ? 'bg-emerald-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`}><Radar size={24}/> Radares</button>
            <button onClick={() => setActiveTab('precos')} className={`px-5 py-3 rounded-xl text-[10px] font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'precos' ? 'bg-amber-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`}><TrendingUp size={24}/> Preços</button>
            <button onClick={() => setActiveTab('dama')} className={`px-5 py-3 rounded-xl text-[10px] font-black uppercase flex items-center gap-2 transition-all ${activeTab === 'dama' ? 'bg-purple-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'}`}><Zap size={24}/> DAMA IA</button>
            <button className="px-4 py-3 text-slate-400 hover:text-white"><Settings size={32}/></button>
          </nav>
        </div>
      </header>

      <main className="max-w-7xl mx-auto p-6 md:p-10 w-full flex-grow text-left">
        
        {/* VIEW: PESQUISA (RESTAURADO v10) */}
        <div className={activeTab === 'search' ? 'block space-y-10 animate-in fade-in duration-500' : 'hidden'} id="tab-search">
             <div className="bg-white p-8 rounded-[3.5rem] shadow-xl border border-slate-100 grid grid-cols-1 md:grid-cols-12 gap-4 text-left">
                <div className="md:col-span-5 relative text-left">
                   <Search className="absolute left-5 top-1/2 -translate-y-1/2 text-slate-400" size={24} />
                   <input type="text" placeholder="Medicamento ou NCM..." className="w-full pl-14 pr-4 py-5 bg-slate-50 border-2 border-slate-100 rounded-2xl outline-none font-bold text-lg text-left" value={searchTerm} onChange={(e) => handleManualTyping(e.target.value)} />
                </div>
                <div className="md:col-span-3 relative text-left">
                   <MapPin className="absolute left-5 top-1/2 -translate-y-1/2 text-slate-400" size={24} />
                   <input type="text" placeholder="Cidade/Município..." className="w-full pl-14 pr-4 py-5 bg-slate-50 border-2 border-slate-100 rounded-2xl outline-none font-bold text-lg text-left" value={searchCity} onChange={(e) => setSearchCity(e.target.value)} />
                </div>
                <div className="md:col-span-2 text-left">
                   <select className="w-full p-5 bg-slate-50 border-2 border-slate-100 rounded-[2rem] outline-none font-bold text-lg appearance-none text-left" value={selectedUF} onChange={(e) => setSelectedUF(e.target.value)}>
                      <option value="">Brasil Full</option><option value="SC">SC</option><option value="SP">SP</option><option value="RJ">RJ</option>
                   </select>
                </div>
                <button onClick={() => executarBusca(searchTerm, searchCity, selectedUF)} disabled={isLoading} className="md:col-span-2 bg-blue-600 text-white rounded-2xl font-black uppercase text-xs shadow-lg hover:bg-blue-700 transition-all active:scale-95 disabled:opacity-50">{isLoading ? 'Buscando...' : 'Buscar'}</button>
             </div>

             {/* RADARES RÁPIDOS v10 */}
             <div className="flex flex-wrap gap-3 px-4 text-left">
                <p className="text-[10px] font-black text-slate-400 uppercase tracking-widest w-full mb-1">Radares de Atalho:</p>
                {radaresAtalho.map(r => (
                   <button key={r.id} onClick={() => handleSelectRadar(r.id, r.k)} className={`px-6 py-2 rounded-full border-2 text-[10px] font-black uppercase tracking-widest transition-all ${selectedRadarId === r.id ? 'bg-blue-600 text-white border-blue-400 shadow-md' : 'bg-white text-slate-400 border-slate-100 hover:border-blue-200'}`}>{r.name}</button>
                ))}
             </div>

             {/* RESULTADOS (Obrigatório manter o layout de Alta Densidade) */}
             <div className="grid gap-12 text-left">
                {results.length > 0 ? results.map(bid => (
                  <div key={bid.id} className="bg-white rounded-[3rem] shadow-sm border border-slate-200 overflow-hidden hover:shadow-2xl transition-all text-left">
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
                                    <tr key={idx} className="hover:bg-slate-50 transition-colors text-left">
                                       <td className="px-8 py-6 text-blue-600 font-black text-left">#{i.id}</td>
                                       <td className="px-8 py-6 text-left">{highlightText(i.desc, searchTerm)} <span className="ml-3 bg-yellow-400 text-black text-[9px] px-3 py-1 rounded-full font-black shadow-sm text-left">CONFIRMADO</span></td>
                                       <td className="px-8 py-6 text-left">{i.qtd}</td>
                                       <td className="px-8 py-6 text-right text-slate-900 font-black italic">{i.total}</td>
                                    </tr>
                                 ))}
                              </tbody>
                           </table>
                        </div>
                        <button onClick={() => window.open(bid.link_portal, '_blank')} className="w-full flex items-center justify-center gap-4 bg-emerald-600 text-white py-6 rounded-3xl font-black text-sm hover:bg-emerald-700 transition-all shadow-xl uppercase tracking-widest active:scale-95"><Download size={24}/> Baixar Edital Oficial (PDF/ZIP)</button>
                     </div>
                  </div>
                )) : (
                   <div className="py-20 text-center text-slate-300 font-black uppercase tracking-widest text-xs border-2 border-dashed border-slate-200 rounded-[4rem]">{isLoading ? 'Buscando editais...' : 'Aguardando conexão com a API de busca real (P0)...'}</div>
                )}
             </div>
        </div>

        {/* VIEW: MINHAS LISTAS (RESTAURADO v10) */}
        <div className={activeTab === 'lists' ? 'block space-y-10 animate-in fade-in duration-500 text-left' : 'hidden'} id="tab-lists">
             <div className="flex justify-between items-center text-left">
                <h2 className="text-4xl font-black text-slate-800 uppercase tracking-tighter italic text-left">Minhas Listas / Atalhos</h2>
                <button className="bg-indigo-600 text-white px-10 py-5 rounded-[2rem] font-black text-xs uppercase flex items-center gap-3 shadow-xl hover:bg-indigo-700 transition-all"><Plus size={24}/> Nova Lista</button>
             </div>
             <div className="grid grid-cols-1 md:grid-cols-2 gap-8 text-left">
                {minhasListas.map(list => (
                  <div key={list.id} className="bg-white p-10 rounded-[4rem] shadow-xl border border-slate-200 relative overflow-hidden text-left group">
                     <div className="absolute top-0 left-0 w-3 h-full bg-indigo-500 group-hover:w-5 transition-all shadow-xl"></div>
                     <div className="space-y-6 text-left">
                        <h3 className="text-3xl font-black text-slate-800 uppercase leading-none text-left">{list.name}</h3>
                        <p className="text-slate-500 text-sm font-bold h-20 overflow-hidden uppercase text-left">{list.k}</p>
                        <button onClick={() => { handleSelectRadar(list.id, list.k); setActiveTab('search'); }} className="w-full bg-slate-900 text-white py-6 rounded-[2rem] font-black uppercase text-xs tracking-widest hover:bg-indigo-600 transition-all shadow-lg flex items-center justify-center gap-4 active:scale-95">
                           <Search size={22}/> Pesquisar esta Lista agora
                        </button>
                     </div>
                  </div>
                ))}
             </div>
        </div>

        {/* VIEW: RADARES (ALERTAS COM EMAIL) */}
        <div className={activeTab === 'radar' ? 'block space-y-10 animate-in fade-in duration-500 text-left' : 'hidden'} id="tab-radar">
             <h2 className="text-4xl font-black text-slate-800 uppercase tracking-tighter italic text-left">Gestão de Radares (E-mail)</h2>
             <div className="grid gap-8 text-left">
                {meusRadares.map(radar => (
                  <div key={radar.id} className="bg-white p-10 rounded-[4rem] shadow-xl border border-slate-200 relative overflow-hidden text-left">
                     <div className="absolute top-0 left-0 w-3 h-full bg-emerald-500 shadow-xl"></div>
                     <div className="grid md:grid-cols-2 gap-12 text-left">
                        <div className="space-y-6 text-left">
                           <input className="text-3xl font-black text-slate-800 outline-none w-full bg-transparent text-left font-black" defaultValue={radar.name} />
                           <textarea className="w-full p-8 bg-slate-50 border-2 border-slate-100 rounded-[3rem] h-40 font-bold text-lg outline-none focus:border-emerald-400 text-left" defaultValue={radar.terms} />
                        </div>
                        <div className="space-y-8 flex flex-col justify-between text-left">
                           <div className="grid gap-4 text-left">
                              <div className="bg-blue-50/50 p-6 rounded-[2.5rem] border-2 border-blue-100 space-y-2 text-left">
                                 <label className="text-[10px] font-black text-blue-400 uppercase tracking-widest ml-4 flex items-center gap-2 text-left font-black"><Mail size={16}/> Notificar E-mail:</label>
                                 <input className="w-full bg-transparent border-none outline-none font-black text-xl text-blue-900 text-left" defaultValue={radar.email} />
                              </div>
                              <div className="bg-slate-50 p-6 rounded-[2.5rem] border-2 border-slate-100 flex justify-between items-center text-left">
                                 <div className="flex items-center gap-3 text-left font-black">
                                    <Clock size={20} className="text-emerald-500"/>
                                    <span className="text-[10px] font-black text-slate-400 uppercase tracking-widest text-left">Frequência:</span>
                                 </div>
                                 <select className="bg-transparent font-black text-emerald-700 outline-none text-left" defaultValue={radar.freq}>
                                    <option value="8h">8 em 8 horas</option><option value="12h">12 em 12 horas</option><option value="24h">Diário</option>
                                 </select>
                              </div>
                           </div>
                           <button className="bg-slate-900 text-white px-10 py-5 rounded-[2rem] font-black uppercase text-xs tracking-widest shadow-xl hover:bg-black transition-all">Salvar Radar</button>
                        </div>
                     </div>
                  </div>
                ))}
             </div>
        </div>

        {/* VIEW: DAMA IA (INTEGRADO v10) */}
        <div className={activeTab === 'dama' ? 'block space-y-12 animate-in fade-in duration-700 text-left' : 'hidden'} id="tab-dama">
            {damaStep === 'upload' && (
               <div className="grid lg:grid-cols-2 gap-12 text-left">
                  <div className="space-y-8 bg-white p-12 rounded-[5rem] shadow-2xl border border-slate-100 text-left text-left">
                     <div className="space-y-5 text-left text-left text-left">
                        <label className="text-xs font-black text-slate-400 uppercase tracking-widest ml-6 flex items-center gap-2 text-left font-black text-left"><FileArchive size={20}/> 1. Subir PDF do Edital Oficial</label>
                        <div className="border-4 border-dashed border-indigo-100 bg-slate-50 p-14 rounded-[4rem] text-center space-y-5 cursor-pointer hover:bg-indigo-50 transition-all group shadow-inner">
                           <Upload size={60} className="mx-auto text-indigo-400 group-hover:scale-110 transition-transform"/>
                           <p className="text-lg font-black text-slate-700 uppercase leading-none text-left text-center">Arraste o Edital oficial aqui</p>
                        </div>
                     </div>
                     <div className="space-y-5 pt-8 border-t border-slate-100 text-left text-left text-left">
                        <label className="text-xs font-black text-slate-400 uppercase tracking-widest ml-6 flex items-center gap-2 text-left font-black text-left text-left"><PenTool size={20}/> 2. Subir Word de Timbrado (.docx)</label>
                        <div className="border-4 border-dashed border-emerald-100 bg-emerald-50/30 p-14 rounded-[4rem] text-center space-y-5 cursor-pointer hover:bg-emerald-50 transition-all group shadow-inner">
                           <FileDown size={60} className="mx-auto text-emerald-400 hover:scale-110 transition-transform"/>
                           <p className="text-sm font-black text-slate-700 uppercase italic text-left leading-none text-center text-left">Injeção na tag {"{{TEXTO_DAMA}}"}</p>
                        </div>
                     </div>
                     <button onClick={() => setDamaStep('success')} className="w-full bg-slate-900 text-white py-10 rounded-[4rem] font-black uppercase text-xl shadow-2xl hover:bg-black transition-all flex items-center justify-center gap-6 border-b-[15px] border-slate-700 active:translate-y-4">GERAR KIT v30.0</button>
                  </div>
                  <div className="bg-slate-900 text-white p-16 rounded-[6rem] shadow-3xl relative overflow-hidden flex flex-col justify-center border-2 border-indigo-500/30 text-left"><div className="absolute -top-16 -right-16 opacity-10"><Scale size={320}/></div><h3 className="text-sm font-black text-indigo-400 uppercase mb-10 tracking-[0.4em] text-left font-black">Motor de Inteligência</h3><p className="text-3xl font-black uppercase leading-tight text-indigo-100 text-left text-left">Geração automática de propostas em Word sobre o papel timbrado da Smart Medical.</p></div>
               </div>
            )}
            {damaStep === 'success' && (
               <div className="bg-white p-20 rounded-[6rem] shadow-3xl border-4 border-emerald-100 text-center space-y-12 animate-in zoom-in-95 duration-500 text-left text-center">
                  <CheckCircle size={120} className="mx-auto text-emerald-500 shadow-xl"/><h3 className="text-6xl font-black text-slate-800 uppercase tracking-tighter italic leading-none text-center text-left text-center text-left text-left">Kit Licitação Pronto!</h3>
                  <div className="flex gap-8 justify-center">
                     <button className="bg-emerald-600 text-white px-20 py-10 rounded-[4rem] font-black text-2xl uppercase shadow-2xl hover:bg-emerald-700 border-b-[15px] border-emerald-800 active:translate-y-4"><Download size={40}/> Baixar ZIP</button>
                     <button onClick={() => setDamaStep('upload')} className="bg-slate-100 text-slate-500 px-12 py-10 rounded-[4rem] font-black text-xl uppercase hover:bg-slate-200 transition-all flex items-center gap-6 text-center text-center"><X size={40}/> Fechar e Voltar</button>
                  </div>
               </div>
            )}
        </div>

        {/* VIEW: PREÇOS (HISTÓRICO 24 MESES) */}
        <div className={activeTab === 'precos' ? 'block space-y-10 animate-in fade-in duration-500' : 'hidden'} id="tab-precos">
             <div className="text-center space-y-4 mb-10 text-left leading-none text-left text-left">
                <h2 className="text-5xl font-black text-slate-800 uppercase tracking-tighter italic text-left leading-none text-left text-left text-left text-left">Central de Preços</h2>
                <p className="text-slate-500 text-xl font-medium uppercase tracking-widest text-left leading-none text-left text-left text-left text-left">Consulta histórica governamental (Últimos 24 meses)</p>
             </div>
             <div className="bg-white p-8 rounded-[3.5rem] shadow-xl border border-slate-100 flex gap-4 text-left shadow-inner text-left text-left">
                <div className="flex-grow relative text-left text-left">
                   <TrendingUp className="absolute left-6 top-1/2 -translate-y-1/2 text-emerald-500" size={32} />
                   <input type="text" placeholder="Pesquisar preço histórico..." className="w-full pl-20 pr-10 py-8 bg-slate-50 border-2 border-slate-100 rounded-[2.5rem] text-2xl font-bold outline-none focus:border-emerald-500 text-left text-left" />
                </div>
                <button className="bg-emerald-600 text-white px-14 rounded-[2.5rem] font-black uppercase text-sm shadow-xl hover:bg-emerald-700 transition-all active:scale-95 text-center">Pesquisar</button>
             </div>
        </div>
      </main>

      <footer className="p-16 bg-white border-t-2 border-slate-200 flex flex-col md:flex-row justify-between items-center gap-12 mt-auto text-left text-left text-left text-left text-left">
        <div className="flex items-center gap-10 text-left text-left text-left">
           <img src="LOGO-2-2048x828.png" alt="GSM" className="h-12 w-auto grayscale opacity-40 hover:opacity-100 transition-opacity transform hover:scale-110 text-left text-left text-left" />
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
