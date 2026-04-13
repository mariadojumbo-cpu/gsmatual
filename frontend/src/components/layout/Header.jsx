import React from 'react';
import { Search, ListChecks, Radar, TrendingUp, Pill, Zap, Settings, ShieldCheck, BriefcaseBusiness, Target } from 'lucide-react';

const TABS = [
  { id: 'search', label: 'Pesquisa', icon: Search, color: 'blue' },
  { id: 'lists', label: 'Minhas Listas', icon: ListChecks, color: 'indigo' },
  { id: 'radar', label: 'Radares', icon: Radar, color: 'emerald' },
  { id: 'precos', label: 'Precos', icon: TrendingUp, color: 'amber' },
  { id: 'anvisa', label: 'Janela ANVISA', icon: Pill, color: 'red' },
  { id: 'radar-lmr', label: 'Radar LMR', icon: Target, color: 'teal' },
  { id: 'dama', label: 'DAMA IA', icon: Zap, color: 'purple' },
];

export function Header({ activeTab, setActiveTab, onAnvisaLoad }) {
  return (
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
              <ShieldCheck size={16}/> v73.1 - Sistema Proprietario GSM Intelligence
            </p>
          </div>
        </div>
        
        <nav className="flex bg-slate-800 p-1.5 rounded-2xl border border-slate-700">
          {TABS.map(tab => (
            <button 
              key={tab.id}
              onClick={() => {
                setActiveTab(tab.id);
                if (tab.id === 'anvisa' && onAnvisaLoad) onAnvisaLoad();
              }}
              data-testid={`tab-${tab.id}`}
              className={`px-5 py-3 rounded-xl text-xs font-black uppercase flex items-center gap-2 transition-all ${
                activeTab === tab.id 
                  ? `bg-${tab.color}-600 text-white shadow-lg` 
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              <tab.icon size={20}/> {tab.label}
            </button>
          ))}
          <button 
            onClick={() => setActiveTab('settings')} 
            className={`px-4 py-3 transition-all ${activeTab === 'settings' ? 'text-white bg-slate-700 rounded-xl' : 'text-slate-400 hover:text-white'}`}
          >
            <Settings size={24}/>
          </button>
        </nav>
      </div>
    </header>
  );
}
