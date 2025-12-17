import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Search, Activity, Bell, BarChart3, Monitor } from 'lucide-react';
import NotificacaoBadge from '../NotificacaoBadge';

const Header = ({ stats, onShowListas }) => {
  const location = useLocation();
  const isSearchPage = location.pathname === '/';
  const isDashboardPage = location.pathname === '/dashboard';
  const isMetricsPage = location.pathname === '/metrics';
  const isNotificacoesPage = location.pathname === '/notificacoes';
  const isMonitoringPage = location.pathname === '/monitoring';

  return (
    <header className="bg-gradient-to-r from-blue-700 to-blue-900 text-white shadow-lg">
      <div className="max-w-7xl mx-auto px-4 py-4 md:py-6">
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <h1 className="text-2xl md:text-4xl font-bold">GSM - Buscador de Editais</h1>
            <p className="text-blue-200 text-xs md:text-sm mt-1">
              Sistema de busca inteligente de licitações públicas
            </p>
          </div>
          
          <div className="flex flex-wrap items-center gap-2 md:gap-4">
            <Link
              to="/"
              className={`px-4 py-2 rounded-lg font-medium transition-all flex items-center gap-2 ${
                isSearchPage
                  ? 'bg-white text-blue-900 shadow-md'
                  : 'bg-blue-600 text-white hover:bg-blue-500'
              }`}
            >
              <Search className="w-4 h-4" />
              Busca
            </Link>
            
            <Link
              to="/dashboard"
              className={`px-4 py-2 rounded-lg font-medium transition-all flex items-center gap-2 ${
                isDashboardPage
                  ? 'bg-white text-blue-900 shadow-md'
                  : 'bg-blue-600 text-white hover:bg-blue-500'
              }`}
            >
              <Activity className="w-4 h-4" />
              Saúde
            </Link>
            
            <Link
              to="/metrics"
              className={`px-4 py-2 rounded-lg font-medium transition-all flex items-center gap-2 ${
                isMetricsPage
                  ? 'bg-white text-blue-900 shadow-md'
                  : 'bg-blue-600 text-white hover:bg-blue-500'
              }`}
            >
              <BarChart3 className="w-4 h-4" />
              Métricas
            </Link>
            
            <Link
              to="/notificacoes"
              className={`px-4 py-2 rounded-lg font-medium transition-all flex items-center gap-2 ${
                isNotificacoesPage
                  ? 'bg-white text-blue-900 shadow-md'
                  : 'bg-blue-600 text-white hover:bg-blue-500'
              }`}
            >
              <Bell className="w-4 h-4" />
              Alertas
            </Link>
            
            <Link
              to="/monitoring"
              className={`px-4 py-2 rounded-lg font-medium transition-all flex items-center gap-2 ${
                isMonitoringPage
                  ? 'bg-white text-blue-900 shadow-md'
                  : 'bg-purple-600 text-white hover:bg-purple-500'
              }`}
            >
              <Monitor className="w-4 h-4" />
              Monitor
            </Link>
            
            {/* Sino de notificações */}
            <NotificacaoBadge />
            
            {isSearchPage && (
              <button
                onClick={onShowListas}
                className="px-4 md:px-6 py-2 md:py-3 bg-gradient-to-r from-green-600 to-green-700 text-white rounded-lg hover:from-green-700 hover:to-green-800 transition-all shadow-md font-medium flex items-center gap-2 text-sm md:text-base"
              >
                📋 Minhas Listas
              </button>
            )}
            
            {stats && (
              <div className="text-right hidden md:block">
                <p className="text-sm text-blue-200">Total de Licitações</p>
                <p className="text-2xl font-bold text-white">{stats.total_licitacoes}</p>
                <p className="text-xs text-blue-300">
                  {stats.licitacoes_reais} reais | {stats.licitacoes_mock} mockadas
                </p>
              </div>
            )}
          </div>
        </div>
      </div>
    </header>
  );
};

export default Header;