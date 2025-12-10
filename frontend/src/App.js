import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import './App.css';
import axios from 'axios';

// Layout
import Header from './components/layout/Header';

// Pages
import SearchPage from './pages/SearchPage';
import HealthDashboard from './pages/HealthDashboard';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [stats, setStats] = useState(null);
  const [showListas, setShowListas] = useState(false);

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

  return (
    <Router>
      <div className="min-h-screen bg-gradient-to-br from-gray-50 to-blue-50">
        <Header 
          stats={stats} 
          onShowListas={() => setShowListas(true)}
        />
        
        <Routes>
          <Route 
            path="/" 
            element={<SearchPage />} 
          />
          <Route 
            path="/dashboard" 
            element={<HealthDashboard />} 
          />
        </Routes>
      </div>
    </Router>
  );
}

export default App;
