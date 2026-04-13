import React, { useState } from 'react';
import { Toaster } from 'sonner';

import ErrorBoundary from './components/common/ErrorBoundary';
import { Header } from './components/layout/Header';
import { Footer } from './components/layout/Footer';
import { SearchTab } from './components/tabs/SearchTab';
import { ListasTab } from './components/tabs/ListasTab';
import { RadaresTab } from './components/tabs/RadaresTab';
import { DamaTab } from './components/tabs/DamaTab';
import { PrecosTab } from './components/tabs/PrecosTab';
import { AnvisaTab } from './components/tabs/AnvisaTab';
import { SettingsTab } from './components/tabs/SettingsTab';
import { EsclarecimentoModal } from './components/modals/EsclarecimentoModal';

import { useSearch } from './hooks/useSearch';
import { usePrecos } from './hooks/usePrecos';
import { useAnvisa } from './hooks/useAnvisa';
import { useDama } from './hooks/useDama';
import { useCompanies } from './hooks/useCompanies';
import { useEsclarecimento } from './hooks/useEsclarecimento';
import { useListasRadares } from './hooks/useListasRadares';

function AppContent() {
  const [activeTab, setActiveTab] = useState('search');

  const search = useSearch();
  const precos = usePrecos();
  const anvisa = useAnvisa();
  const companiesHook = useCompanies();
  const dama = useDama(companiesHook.companies);
  const esclarecimento = useEsclarecimento();
  const listasRadares = useListasRadares();

  const handleSearchFromRadar = (id, keywords) => {
    search.handleSelectRadar(id, keywords);
    setActiveTab('search');
  };

  return (
    <div className="min-h-screen bg-slate-100 flex flex-col">
      <Toaster position="top-right" richColors expand />

      <Header
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        onAnvisaLoad={anvisa.carregarAnvisa}
      />

      <main className="flex-grow max-w-7xl mx-auto w-full py-8 px-6">
        {/* Pesquisa */}
        <div style={{ display: activeTab === 'search' ? 'block' : 'none' }}>
          <SearchTab
            {...search}
            radaresAtalho={listasRadares.radaresAtalho}
          />
        </div>

        {/* Minhas Listas */}
        <div style={{ display: activeTab === 'lists' ? 'block' : 'none' }}>
          <ListasTab
            minhasListas={listasRadares.minhasListas}
            setMinhasListas={listasRadares.setMinhasListas}
            onSearch={handleSearchFromRadar}
          />
        </div>

        {/* Radares */}
        <div style={{ display: activeTab === 'radar' ? 'block' : 'none' }}>
          <RadaresTab
            meusRadares={listasRadares.meusRadares}
            setMeusRadares={listasRadares.setMeusRadares}
            onSearch={handleSearchFromRadar}
          />
        </div>

        {/* DAMA IA */}
        <div style={{ display: activeTab === 'dama' ? 'block' : 'none' }}>
          <DamaTab
            {...dama}
            companies={companiesHook.companies}
            showEmpresaModal={companiesHook.showEmpresaModal}
            setShowEmpresaModal={companiesHook.setShowEmpresaModal}
            editingCompanyId={companiesHook.editingCompanyId}
            setEditingCompanyId={companiesHook.setEditingCompanyId}
            editCompanyForm={companiesHook.editCompanyForm}
            setEditCompanyForm={companiesHook.setEditCompanyForm}
            saveCompany={companiesHook.saveCompany}
          />
        </div>

        {/* Precos */}
        <div data-testid="precos-tab" style={{ display: activeTab === 'precos' ? 'block' : 'none' }}>
          <PrecosTab {...precos} />
        </div>

        {/* Janela ANVISA */}
        <div data-testid="anvisa-dashboard" style={{ display: activeTab === 'anvisa' ? 'block' : 'none' }}>
          <AnvisaTab
            {...anvisa}
            companies={companiesHook.companies}
            openEsclarecimento={(alerta, med, comps) => esclarecimento.openEsclarecimento(alerta, med, comps)}
            setSearchTerm={search.setSearchTerm}
            setActiveTab={setActiveTab}
            executarBusca={search.executarBusca}
          />
        </div>

        {/* Configuracoes */}
        <div style={{ display: activeTab === 'settings' ? 'block' : 'none' }}>
          <SettingsTab
            companies={companiesHook.companies}
            editingCompanyId={companiesHook.editingCompanyId}
            editCompanyForm={companiesHook.editCompanyForm}
            setEditCompanyForm={companiesHook.setEditCompanyForm}
            startEditCompany={companiesHook.startEditCompany}
            cancelEditCompany={companiesHook.cancelEditCompany}
            saveCompany={companiesHook.saveCompany}
          />
        </div>

        {/* Modal Esclarecimento */}
        <EsclarecimentoModal
          {...esclarecimento}
          companies={companiesHook.companies}
        />
      </main>

      <Footer />
    </div>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <AppContent />
    </ErrorBoundary>
  );
}
