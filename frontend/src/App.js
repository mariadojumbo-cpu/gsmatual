import React, { useState, useEffect } from 'react';
import './App.css';
import axios from 'axios';
import ListasManager from './components/ListasManager';
import LicitacaoCard from './components/LicitacaoCard';
import HealthDashboard from './pages/HealthDashboard';
import { Search, Filter, X, Activity } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  // Navegação
  const [currentPage, setCurrentPage] = useState('search'); // 'search' ou 'dashboard'
  
  // Estados básicos
  const [medicamento, setMedicamento] = useState('');
  const [loading, setLoading] = useState(false);
  const [resultados, setResultados] = useState([]);
  const [totalResultados, setTotalResultados] = useState(0);
  
  // Filtros básicos (existentes)
  const [tagsFiltro, setTagsFiltro] = useState([]);
  const [apenasReais, setApenasReais] = useState(false);
  const [apenasFuturas, setApenasFuturas] = useState(false);
  
  // NOVOS FILTROS AVANÇADOS
  const [statusFiltro, setStatusFiltro] = useState('Todas');
  const [modalidadeFiltro, setModalidadeFiltro] = useState([]);
  const [esferaFiltro, setEsferaFiltro] = useState('');
  const [mostrarFiltros, setMostrarFiltros] = useState(false);
  
  // Listas e stats
  const [stats, setStats] = useState(null);
  const [mostrarListas, setMostrarListas] = useState(false);
  const [listaSelecionada, setListaSelecionada] = useState(null);

  const fetchStats = async () => {
    try {
      const response = await axios.get(`${API}/stats`);
      setStats(response.data);
    } catch (error) {
      console.error('Erro ao buscar estatísticas:', error);
    }
  };

  useEffect(() => {
    fetchStats();
  }, []);

  const handleSearch = async (e) => {
    e.preventDefault();
    
    if (!medicamento.trim() && tagsFiltro.length === 0 && !listaSelecionada) {
      alert('Digite um medicamento OU selecione um filtro OU use uma lista');
      return;
    }

    setLoading(true);
    setResultados([]);
    
    try {
      const payload = {
        medicamento: medicamento.trim() || null,
        tags: tagsFiltro.length > 0 ? tagsFiltro : null,
        apenas_reais: apenasReais,
        apenas_futuras: apenasFuturas,
        lista_id: listaSelecionada?.id || null,
        // NOVOS FILTROS
        status_filtro: statusFiltro !== 'Todas' ? statusFiltro : null,
        modalidade_filtro: modalidadeFiltro.length > 0 ? modalidadeFiltro : null,
        esfera_filtro: esferaFiltro || null
      };

      console.log('Payload de busca:', payload);

      const response = await axios.post(`${API}/search`, payload);

      setTimeout(() => {
        setResultados(response.data.resultados || []);
        setTotalResultados(response.data.total || 0);
        setLoading(false);
        fetchStats();
      }, 200);
    } catch (error) {
      console.error('Erro na busca:', error);
      alert('Erro ao buscar. Tente novamente.');
      setLoading(false);
    }
  };

  const handleExport = async (formato) => {
    try {
      // Construir query string com os filtros atuais
      const params = new URLSearchParams();
      params.append('formato', formato);
      
      if (medicamento.trim()) {
        params.append('medicamento', medicamento.trim());
      }
      
      if (statusFiltro && statusFiltro !== 'Todas') {
        params.append('status', statusFiltro);
      }
      
      if (modalidadeFiltro.length > 0) {
        modalidadeFiltro.forEach(mod => params.append('modalidade', mod));
      }
      
      if (esferaFiltro) {
        params.append('esfera', esferaFiltro);
      }
      
      if (listaSelecionada?.id) {
        params.append('lista_id', listaSelecionada.id);
      }
      
      // Fazer download do arquivo
      const url = `${API}/export?${params.toString()}`;
      console.log('Exportando:', url);
      
      // Abrir em nova aba para download
      window.open(url, '_blank');
      
    } catch (error) {
      console.error('Erro ao exportar:', error);
      alert('Erro ao exportar dados. Tente novamente.');
    }
  };


  const handleListaSelecionada = (lista) => {
    setListaSelecionada(lista);
    setMedicamento('');
    setTimeout(() => {
      const event = new Event('submit', { cancelable: true, bubbles: true });
      document.querySelector('form')?.dispatchEvent(event);
    }, 100);
  };

  const limparListaSelecionada = () => {
    setListaSelecionada(null);
  };

  const toggleTag = (tag) => {
    setTagsFiltro(prev =>
      prev.includes(tag) ? prev.filter(t => t !== tag) : [...prev, tag]
    );
  };

  const toggleModalidade = (modalidade) => {
    setModalidadeFiltro(prev =>
      prev.includes(modalidade) ? prev.filter(m => m !== modalidade) : [...prev, modalidade]
    );
  };

  const limparFiltros = () => {
    setTagsFiltro([]);
    setApenasReais(false);
    setApenasFuturas(false);
    setStatusFiltro('Todas');
    setModalidadeFiltro([]);
    setEsferaFiltro('');
  };

  const contadorFiltrosAtivos = () => {
    let count = 0;
    if (tagsFiltro.length > 0) count += tagsFiltro.length;
    if (apenasReais) count++;
    if (apenasFuturas) count++;
    if (statusFiltro !== 'Todas') count++;
    if (modalidadeFiltro.length > 0) count += modalidadeFiltro.length;
    if (esferaFiltro) count++;
    return count;
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-purple-50">
      {/* Header */}
      <header className="bg-white shadow-md border-b-4 border-blue-600">
        <div className="max-w-7xl mx-auto px-4 py-6">
          <div className="flex items-center justify-between flex-wrap gap-4">
            <div>
              <h1 className="text-3xl md:text-4xl font-bold text-blue-900">GSM 📋</h1>
              <p className="text-sm text-gray-600 mt-1">Buscador de Editais</p>
            </div>
            <div className="flex items-center gap-4">
              {/* Navegação */}
              <button
                onClick={() => setCurrentPage('search')}
                className={`px-4 py-2 rounded-lg font-medium transition-all flex items-center gap-2 ${
                  currentPage === 'search'
                    ? 'bg-blue-600 text-white shadow-md'
                    : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                }`}
              >
                <Search className="w-4 h-4" />
                Buscar
              </button>
              <button
                onClick={() => setCurrentPage('dashboard')}
                className={`px-4 py-2 rounded-lg font-medium transition-all flex items-center gap-2 ${
                  currentPage === 'dashboard'
                    ? 'bg-blue-600 text-white shadow-md'
                    : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                }`}
              >
                <Activity className="w-4 h-4" />
                Dashboard
              </button>
              <button
                onClick={() => setMostrarListas(true)}
                className="px-4 md:px-6 py-2 md:py-3 bg-gradient-to-r from-green-600 to-green-700 text-white rounded-lg hover:from-green-700 hover:to-green-800 transition-all shadow-md font-medium flex items-center gap-2 text-sm md:text-base"
              >
                📋 Minhas Listas
              </button>
              {stats && (
                <div className="text-right hidden md:block">
                  <p className="text-sm text-gray-600">Total de Licitações</p>
                  <p className="text-2xl font-bold text-blue-900">{stats.total_licitacoes}</p>
                  <p className="text-xs text-gray-500">
                    {stats.licitacoes_reais} reais | {stats.licitacoes_mock} mockadas
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
      </header>

      {/* Renderização Condicional */}
      {currentPage === 'dashboard' ? (
        <HealthDashboard />
      ) : (
        <>
          {/* Main Content - Busca */}
          <main className="max-w-7xl mx-auto px-4 py-6 md:py-8">
        {/* Lista Selecionada Banner */}
        {listaSelecionada && (
          <div className="bg-green-50 border-2 border-green-300 rounded-lg p-4 mb-6 flex items-center justify-between">
            <div>
              <p className="text-sm text-green-700 font-medium">📋 Buscando por lista:</p>
              <p className="text-lg font-bold text-green-900">{listaSelecionada.nome}</p>
              <p className="text-sm text-green-600 mt-1">
                {listaSelecionada.medicamentos.length} medicamento(s): {listaSelecionada.medicamentos.slice(0, 3).join(', ')}
                {listaSelecionada.medicamentos.length > 3 && '...'}
              </p>
            </div>
            <button
              onClick={limparListaSelecionada}
              className="px-4 py-2 bg-green-700 text-white rounded-lg hover:bg-green-800 transition-colors font-medium text-sm md:text-base"
            >
              Limpar Lista
            </button>
          </div>
        )}
        
        {/* Search Box */}
        <div className="bg-white rounded-lg shadow-lg p-4 md:p-6 mb-6 md:mb-8">
          <form onSubmit={handleSearch} className="space-y-4">
            {/* Campo de busca */}
            <div className="flex gap-2 md:gap-4">
              <div className="flex-1">
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Nome do Medicamento 
                  <span className="text-gray-400 font-normal ml-1">(opcional se usar filtros ou lista)</span>
                </label>
                <input
                  type="text"
                  value={medicamento}
                  onChange={(e) => setMedicamento(e.target.value)}
                  placeholder="Ex: Canabidiol, Insulina, Adalimumabe"
                  disabled={!!listaSelecionada}
                  className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 disabled:bg-gray-100 disabled:text-gray-500 text-sm md:text-base"
                />
              </div>
              <button
                type="submit"
                disabled={loading}
                className="px-6 md:px-8 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-blue-300 transition-colors font-semibold shadow-md flex items-center gap-2 text-sm md:text-base"
              >
                {loading ? (
                  <>
                    <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white"></div>
                    Buscando...
                  </>
                ) : (
                  <>
                    <Search size={20} />
                    Buscar
                  </>
                )}
              </button>
            </div>

            {/* Botão Filtros Avançados (Mobile/Tablet) */}
            <div className="flex items-center justify-between">
              <button
                type="button"
                onClick={() => setMostrarFiltros(!mostrarFiltros)}
                className="flex items-center gap-2 px-4 py-2 bg-gray-100 hover:bg-gray-200 rounded-lg transition-colors text-sm font-medium"
              >
                <Filter size={16} />
                Filtros Avançados
                {contadorFiltrosAtivos() > 0 && (
                  <span className="bg-blue-600 text-white text-xs rounded-full px-2 py-0.5 ml-1">
                    {contadorFiltrosAtivos()}
                  </span>
                )}
              </button>
              
              {contadorFiltrosAtivos() > 0 && (
                <button
                  type="button"
                  onClick={limparFiltros}
                  className="text-sm text-red-600 hover:text-red-700 font-medium flex items-center gap-1"
                >
                  <X size={16} />
                  Limpar Filtros
                </button>
              )}
            </div>

            {/* Painel de Filtros */}
            {mostrarFiltros && (
              <div className="border-t border-gray-200 pt-4 space-y-4">
                {/* Filtros Básicos (Tags) */}
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Categorias
                  </label>
                  <div className="flex gap-2 flex-wrap">
                    {['alto_custo', 'importado', 'judicial'].map(tag => (
                      <button
                        key={tag}
                        type="button"
                        onClick={() => toggleTag(tag)}
                        className={`px-4 py-2 rounded-lg font-medium text-sm transition-colors ${
                          tagsFiltro.includes(tag)
                            ? 'bg-purple-600 text-white shadow-md'
                            : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                        }`}
                      >
                        {tag === 'alto_custo' && '💰 Alto Custo'}
                        {tag === 'importado' && '🌍 Importado'}
                        {tag === 'judicial' && '⚖️ Judicial'}
                      </button>
                    ))}
                  </div>
                </div>

                {/* NOVO: Filtro de Status */}
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Status da Licitação
                  </label>
                  <select
                    value={statusFiltro}
                    onChange={(e) => setStatusFiltro(e.target.value)}
                    className="w-full md:w-auto px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 text-sm"
                  >
                    <option value="Todas">Todas</option>
                    <option value="Ativa">🟢 Ativa</option>
                    <option value="FUTURA">🔵 Futura</option>
                    <option value="Encerrada">⚪ Encerrada</option>
                  </select>
                </div>

                {/* NOVO: Filtro de Modalidade */}
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Modalidade
                  </label>
                  <div className="flex gap-2 flex-wrap">
                    {['Pregão Eletrônico', 'Concorrência', 'Tomada de Preços', 'Cotação'].map(mod => (
                      <button
                        key={mod}
                        type="button"
                        onClick={() => toggleModalidade(mod)}
                        className={`px-4 py-2 rounded-lg font-medium text-sm transition-colors ${
                          modalidadeFiltro.includes(mod)
                            ? 'bg-blue-600 text-white shadow-md'
                            : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                        }`}
                      >
                        {mod}
                      </button>
                    ))}
                  </div>
                </div>

                {/* NOVO: Filtro de Esfera */}
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Esfera Administrativa
                  </label>
                  <select
                    value={esferaFiltro}
                    onChange={(e) => setEsferaFiltro(e.target.value)}
                    className="w-full md:w-auto px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 text-sm"
                  >
                    <option value="">Todas</option>
                    <option value="Federal">🏛️ Federal</option>
                    <option value="Estadual">🗺️ Estadual</option>
                    <option value="Municipal">🏙️ Municipal</option>
                  </select>
                </div>

                {/* Switches */}
                <div className="flex gap-4 flex-wrap">
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={apenasReais}
                      onChange={(e) => setApenasReais(e.target.checked)}
                      className="w-4 h-4 text-blue-600 rounded focus:ring-2 focus:ring-blue-500"
                    />
                    <span className="text-sm font-medium text-gray-700">Apenas Dados Reais</span>
                  </label>
                  
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={apenasFuturas}
                      onChange={(e) => setApenasFuturas(e.target.checked)}
                      className="w-4 h-4 text-blue-600 rounded focus:ring-2 focus:ring-blue-500"
                    />
                    <span className="text-sm font-medium text-gray-700">⏰ Apenas Licitações Futuras</span>
                  </label>
                </div>
              </div>
            )}
          </form>
        </div>

        {/* Resultados */}
        {loading && (
          <div className="flex flex-col items-center justify-center py-12">
            <div className="animate-spin rounded-full h-16 w-16 border-b-4 border-blue-600 mb-4"></div>
            <p className="text-gray-600 font-medium">Buscando nas fontes nacionais...</p>
            <p className="text-sm text-gray-500 mt-2">PNCP • ComprasNet • Portais Estaduais</p>
          </div>
        )}

        {!loading && resultados.length > 0 && (
          <div>
            <div className="mb-4 flex items-center justify-between flex-wrap gap-2">
              <div>
                <h2 className="text-xl md:text-2xl font-bold text-gray-900">
                  {totalResultados} resultado{totalResultados !== 1 ? 's' : ''} encontrado{totalResultados !== 1 ? 's' : ''}
                  {medicamento && ` para "${medicamento}"`}
                </h2>
                {contadorFiltrosAtivos() > 0 && (
                  <span className="text-sm text-gray-600 bg-blue-50 px-3 py-1 rounded-full mt-2 inline-block">
                    {contadorFiltrosAtivos()} filtro{contadorFiltrosAtivos() !== 1 ? 's' : ''} ativo{contadorFiltrosAtivos() !== 1 ? 's' : ''}
                  </span>
                )}
              </div>
              
              {/* Botões de Exportação */}
              <div className="flex gap-2">
                <button
                  onClick={() => handleExport('csv')}
                  className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition text-sm font-medium"
                >
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                  Exportar CSV
                </button>
                <button
                  onClick={() => handleExport('json')}
                  className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition text-sm font-medium"
                >
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                  Exportar JSON
                </button>
              </div>
            </div>
            
            <div className="space-y-4">
              {resultados.map((resultado) => (
                <LicitacaoCard key={resultado.id} licitacao={resultado} />
              ))}
            </div>
          </div>
        )}

        {!loading && medicamento && resultados.length === 0 && (
          <div className="text-center py-12 bg-white rounded-lg shadow">
            <p className="text-gray-600 text-lg">Nenhum resultado encontrado para &quot;{medicamento}&quot;</p>
            <p className="text-sm text-gray-500 mt-2">Tente outro medicamento ou ajuste os filtros</p>
          </div>
        )}

        {/* Info */}
        <div className="mt-12 bg-blue-50 border border-blue-200 rounded-lg p-4 md:p-6">
          <h3 className="font-semibold text-blue-900 mb-2">💡 Novidades v2.0</h3>
          <ul className="text-sm text-gray-700 space-y-1">
            <li>✅ <strong>Busca Nacional:</strong> PNCP + ComprasNet/SIASG + Portais Estaduais</li>
            <li>✅ <strong>Campos Expandidos:</strong> UASG, Esfera, Data Limite, Itens da Licitação</li>
            <li>✅ <strong>Filtros Avançados:</strong> Status, Modalidade, Esfera Administrativa</li>
            <li>✅ <strong>Ordenação Inteligente:</strong> Por fonte, status e urgência</li>
            <li>✅ <strong>Links Diretos:</strong> Acesso direto a PDFs dos editais</li>
          </ul>
        </div>
      </main>
        </>
      )}

      {/* Modal de Listas */}
      {mostrarListas && (
        <ListasManager
          onClose={() => setMostrarListas(false)}
          onListaSelected={handleListaSelecionada}
        />
      )}
    </div>
  );
}

export default App;
