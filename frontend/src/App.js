import React, { useState, useEffect } from 'react';
import '@/App.css';
import axios from 'axios';
import { Search, AlertCircle, Loader2 } from 'lucide-react';
import ResultCard from './ResultCard';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [medicamento, setMedicamento] = useState('');
  const [loading, setLoading] = useState(false);
  const [resultados, setResultados] = useState([]);
  const [totalResultados, setTotalResultados] = useState(0);
  const [tagsFiltro, setTagsFiltro] = useState([]);
  const [apenasReais, setApenasReais] = useState(false);
  const [stats, setStats] = useState(null);
  const [refreshingState, setRefreshingState] = useState(null);
  const [searchKey, setSearchKey] = useState(0);

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    try {
      const response = await axios.get(`${API}/stats`);
      setStats(response.data);
    } catch (error) {
      console.error('Erro ao buscar estatísticas:', error);
    }
  };

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!medicamento.trim()) return;

    setLoading(true);
    setResultados([]);
    setTotalResultados(0);
    
    try {
      const response = await axios.post(`${API}/search`, {
        medicamento: medicamento.trim(),
        tags: tagsFiltro.length > 0 ? tagsFiltro : null,
        apenas_reais: apenasReais
      });

      const novosResultados = response.data.resultados.map((r, idx) => ({
        ...r,
        _id: `${Date.now()}-${idx}-${r.estado}-${r.numero_processo}`
      }));

      setTimeout(() => {
        setResultados(novosResultados);
        setTotalResultados(response.data.total);
        setSearchKey(prev => prev + 1);
        fetchStats();
      }, 100);
    } catch (error) {
      console.error('Erro na busca:', error);
      alert('Erro ao buscar medicamento. Tente novamente.');
    } finally {
      setLoading(false);
    }
  };

  const handleRefresh = async (estado) => {
    if (!medicamento.trim()) {
      alert('Digite um medicamento antes de atualizar');
      return;
    }

    setRefreshingState(estado);
    try {
      const response = await axios.post(`${API}/refresh/${estado}?medicamento=${medicamento}`);
      alert(`Atualizado ${response.data.total} resultados para ${estado}`);
      handleSearch({ preventDefault: () => {} });
    } catch (error) {
      console.error('Erro ao atualizar:', error);
      alert('Erro ao atualizar dados do estado.');
    } finally {
      setRefreshingState(null);
    }
  };

  const toggleTag = (tag) => {
    setTagsFiltro(prev => 
      prev.includes(tag) ? prev.filter(t => t !== tag) : [...prev, tag]
    );
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-green-50">
      {/* Header */}
      <header className="bg-white shadow-md border-b-4 border-blue-600">
        <div className="max-w-7xl mx-auto px-4 py-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-4xl font-bold text-blue-900">BEM 🏥</h1>
              <p className="text-sm text-gray-600 mt-1">Buscador Estadual de Medicamentos</p>
            </div>
            {stats && (
              <div className="text-right">
                <p className="text-sm text-gray-600">Total de Licitações</p>
                <p className="text-2xl font-bold text-blue-900">{stats.total_licitacoes}</p>
                <p className="text-xs text-gray-500">
                  {stats.licitacoes_reais} reais | {stats.licitacoes_mock} mockadas
                </p>
              </div>
            )}
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 py-8">
        {/* Search Section */}
        <div className="bg-white rounded-lg shadow-lg p-6 mb-8">
          <form onSubmit={handleSearch} className="space-y-4">
            <div className="flex gap-4">
              <div className="flex-1">
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Nome do Medicamento ou Princípio Ativo
                </label>
                <div className="relative">
                  <input
                    type="text"
                    value={medicamento}
                    onChange={(e) => setMedicamento(e.target.value)}
                    placeholder="Ex: Adalimumabe, Pembrolizumabe..."
                    className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    data-testid="search-input"
                  />
                  <Search className="absolute right-3 top-3 text-gray-400" size={20} />
                </div>
              </div>
              <div className="flex items-end">
                <button
                  type="submit"
                  disabled={loading || !medicamento.trim()}
                  className="px-8 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed font-medium transition-colors flex items-center gap-2"
                  data-testid="search-button"
                >
                  {loading ? (
                    <>
                      <Loader2 className="animate-spin" size={20} />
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
            </div>

            {/* Filters */}
            <div className="flex flex-wrap gap-4 items-center pt-4 border-t border-gray-200">
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => toggleTag('alto_custo')}
                  className={`px-4 py-2 rounded-full text-sm font-medium transition-colors ${
                    tagsFiltro.includes('alto_custo')
                      ? 'bg-blue-600 text-white'
                      : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                  }`}
                  data-testid="filter-alto-custo"
                >
                  💰 Alto Custo
                </button>
                <button
                  type="button"
                  onClick={() => toggleTag('importado')}
                  className={`px-4 py-2 rounded-full text-sm font-medium transition-colors ${
                    tagsFiltro.includes('importado')
                      ? 'bg-blue-600 text-white'
                      : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                  }`}
                  data-testid="filter-importado"
                >
                  🌍 Importado
                </button>
                <button
                  type="button"
                  onClick={() => toggleTag('judicial')}
                  className={`px-4 py-2 rounded-full text-sm font-medium transition-colors ${
                    tagsFiltro.includes('judicial')
                      ? 'bg-blue-600 text-white'
                      : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                  }`}
                  data-testid="filter-judicial"
                >
                  ⚖️ Judicial
                </button>
              </div>

              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={apenasReais}
                  onChange={(e) => setApenasReais(e.target.checked)}
                  className="w-4 h-4 text-blue-600 rounded focus:ring-blue-500"
                  data-testid="filter-apenas-reais"
                />
                <span className="text-sm text-gray-700">Apenas dados reais (CE, ES, SP)</span>
              </label>
            </div>
          </form>
        </div>

        {/* Results Count */}
        {totalResultados > 0 && (
          <div className="mb-6 flex items-center justify-between">
            <p className="text-lg text-gray-700" data-testid="results-count">
              <span className="font-bold text-blue-900">{totalResultados}</span> resultados encontrados
              {medicamento && ` para "${medicamento}"`}
            </p>
          </div>
        )}

        {/* Results Grid */}
        {resultados.length > 0 ? (
          <div key={searchKey} className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6" data-testid="results-grid">
            {resultados.map((resultado, index) => (
              <ResultCard
                key={resultado._id}
                resultado={resultado}
                index={index}
                onRefresh={handleRefresh}
                isRefreshing={refreshingState === resultado.estado}
              />
            ))}
          </div>
        ) : !loading && medicamento && (
          <div className="text-center py-12" data-testid="no-results">
            <AlertCircle size={48} className="mx-auto text-gray-400 mb-4" />
            <p className="text-gray-600">Nenhum resultado encontrado para "{medicamento}"</p>
            <p className="text-sm text-gray-500 mt-2">Tente outro medicamento ou ajuste os filtros</p>
          </div>
        )}

        {/* Info Footer */}
        <div className="mt-12 bg-blue-50 border border-blue-200 rounded-lg p-6">
          <div className="flex items-start gap-3">
            <AlertCircle className="text-blue-600 flex-shrink-0 mt-1" size={24} />
            <div>
              <h3 className="font-semibold text-blue-900 mb-2">Sobre os Dados</h3>
              <p className="text-sm text-gray-700 mb-2">
                <strong>Estados com scraping real:</strong> Ceará (CE), Espírito Santo (ES) e São Paulo (SP)
              </p>
              <p className="text-sm text-gray-600">
                Os demais estados apresentam dados de exemplo para demonstração da estrutura.
                Use o filtro "Apenas dados reais" para visualizar apenas informações verificadas.
              </p>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;
