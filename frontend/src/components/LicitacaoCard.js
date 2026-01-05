import React, { useState } from 'react';
import { ChevronDown, ChevronUp, FileText, ExternalLink, Calendar, Building2, MapPin, Tag, Clock, Hash, Package, List } from 'lucide-react';

/**
 * 🎯 PADRÃO EFFECTI - CARD DE LICITAÇÃO
 * 
 * Este componente exibe informações de uma licitação seguindo o padrão Effecti:
 * - Badge de STATUS_OPORTUNIDADE proeminente (🟢 ATIVA | 🟡 FUTURA | 🔴 ENCERRADA)
 * - Número do Edital destacado
 * - Modalidade visível
 * - 📦 ITENS CORRESPONDENTES À BUSCA (NOVO!)
 * - Link direto para edital (quando válido)
 */
export default function LicitacaoCard({ licitacao }) {
  const [expandido, setExpandido] = useState(false);
  const [mostrarTodosItens, setMostrarTodosItens] = useState(false);

  // 🎯 BADGE DE STATUS DE OPORTUNIDADE V3 (PADRÃO EFFECTI)
  const getStatusOportunidadeBadge = () => {
    const status = licitacao.status_oportunidade || 'ENCERRADA';
    const badgeData = licitacao.badge_status || {};
    const isCredenciamento = licitacao.is_credenciamento || badgeData.is_credenciamento || false;
    
    // V3: Credenciamentos ATIVOS têm badge diferenciado mas são ATIVA!
    const configs = {
      'ATIVA': {
        bg: isCredenciamento ? 'bg-blue-500' : 'bg-green-500',
        text: 'text-white',
        border: isCredenciamento ? 'border-blue-600' : 'border-green-600',
        icon: isCredenciamento ? '🔵' : '🟢',
        label: isCredenciamento ? 'ATIVA - Credenciamento' : 'ATIVA',
        subtexto: badgeData.subtexto || (licitacao.dias_ate_abertura !== null ? 
          (isCredenciamento ? `Vigente (${licitacao.dias_ate_abertura} dias)` : `Em ${licitacao.dias_ate_abertura} dias`) : ''),
        pulse: !isCredenciamento && licitacao.dias_ate_abertura !== null && licitacao.dias_ate_abertura <= 3
      },
      'FUTURA': {
        bg: 'bg-yellow-500',
        text: 'text-white',
        border: 'border-yellow-600',
        icon: '🟡',
        label: 'FUTURA',
        subtexto: badgeData.subtexto || '',
        pulse: false
      },
      'ENCERRADA': {
        bg: 'bg-gray-400',
        text: 'text-white',
        border: 'border-gray-500',
        icon: '🔴',
        label: 'ENCERRADA',
        subtexto: badgeData.subtexto || '',
        pulse: false
      }
    };

    const config = configs[status] || configs['ENCERRADA'];
    
    return (
      <div className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg ${config.bg} ${config.text} border ${config.border} font-bold shadow-md ${config.pulse ? 'animate-pulse' : ''}`}>
        <span className="text-sm">{config.icon}</span>
        <span className="text-sm">{config.label}</span>
        {config.subtexto && (
          <span className="text-xs opacity-90 ml-1">• {config.subtexto}</span>
        )}
      </div>
    );
  };

  // Extrair número do edital
  const getNumeroEdital = () => {
    return licitacao.numero_edital || 
           licitacao.numero_processo || 
           licitacao.numero_pregao || 
           licitacao.id_externo || 
           'N/A';
  };

  // Extrair modalidade
  const getModalidade = () => {
    return licitacao.tipo_modalidade || 
           licitacao.modalidade || 
           'Não informada';
  };

  /**
   * 🔗 RESOLUÇÃO DE LINK (Padrão Effecti - OBRIGATÓRIO)
   */
  const getLinkEdital = (lic) => {
    if (lic.link_edital && lic.link_edital.startsWith('http') && !lic.link_edital.endsWith('=')) {
      return lic.link_edital;
    }
    if (lic.link_pncp && lic.link_pncp.startsWith('http')) {
      return lic.link_pncp;
    }
    const url = lic.link_origem || '';
    if (url && url.startsWith('http') && !url.endsWith('chave=') && !url.endsWith('=')) {
      if (!url.includes('dados.gov.br') && !url.includes('conjunto-de-dados')) {
        return url;
      }
    }
    if (lic.link_documento && lic.link_documento.startsWith('http')) {
      return lic.link_documento;
    }
    const query = lic.numero_processo || lic.fonte_id || lic.id_externo || '';
    if (query) {
      return `https://pncp.gov.br/app/editais?q=${encodeURIComponent(query)}`;
    }
    return 'https://pncp.gov.br/app/editais';
  };

  // Formatar data
  const formatarData = (data) => {
    if (!data) return 'N/A';
    try {
      const date = new Date(data);
      return date.toLocaleDateString('pt-BR', { 
        day: '2-digit', 
        month: '2-digit', 
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      });
    } catch {
      return 'N/A';
    }
  };

  // Badge de fonte
  const getFonteBadge = (fonte) => {
    const f = (fonte || '').toLowerCase();
    let cor = 'bg-gray-500';
    let texto = fonte || 'Portal';
    
    if (f.includes('pncp')) { cor = 'bg-purple-600'; texto = 'PNCP'; }
    else if (f.includes('comprasnet')) { cor = 'bg-blue-600'; texto = 'ComprasNet'; }
    else if (f.includes('municipal')) { cor = 'bg-teal-600'; texto = 'Municipal'; }
    else if (f.includes('estadual')) { cor = 'bg-emerald-600'; texto = 'Estadual'; }
    
    return (
      <span className={`${cor} text-white text-xs px-2 py-0.5 rounded font-medium`}>
        {texto}
      </span>
    );
  };

  // Verificar se link é válido
  const isLinkValido = licitacao.link_status === 'VALIDO' || 
                       (licitacao.link_edital && !licitacao.link_edital.includes('?q='));

  return (
    <div className="bg-white border border-gray-200 rounded-lg shadow-sm hover:shadow-md transition-shadow mb-4 overflow-hidden">
      {/* 🎯 BARRA SUPERIOR - STATUS DE OPORTUNIDADE V3 */}
      <div className={`px-4 py-2 flex items-center justify-between ${
        licitacao.status_oportunidade === 'ATIVA' && licitacao.is_credenciamento ? 'bg-blue-50 border-b border-blue-200' :
        licitacao.status_oportunidade === 'ATIVA' ? 'bg-green-50 border-b border-green-200' :
        licitacao.status_oportunidade === 'FUTURA' ? 'bg-yellow-50 border-b border-yellow-200' :
        'bg-gray-50 border-b border-gray-200'
      }`}>
        {/* Badge de status */}
        {getStatusOportunidadeBadge()}
        
        {/* Info adicional */}
        <div className="flex items-center gap-3 flex-wrap">
          {/* 🔒 P3: AVISO DE AUDITORIA (Datas Atípicas ou Planejamento Longo) */}
          {licitacao.audit_warning && (
            <div className={`flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-medium ${
              licitacao.audit_warning.cor === 'yellow' 
                ? 'bg-amber-100 text-amber-800 border border-amber-300' 
                : licitacao.audit_warning.cor === 'blue'
                ? 'bg-blue-100 text-blue-800 border border-blue-300'
                : licitacao.audit_warning.cor === 'red'
                ? 'bg-red-100 text-red-800 border border-red-300'
                : 'bg-gray-100 text-gray-700 border border-gray-300'
            }`}>
              <span>{licitacao.audit_warning.emoji}</span>
              <span>{licitacao.audit_warning.texto}</span>
            </div>
          )}
          
          {/* 🔒 P3: QUALITY SCORE */}
          {licitacao.quality_score !== undefined && (
            <div className={`flex items-center gap-1.5 px-2.5 py-1 rounded-lg font-bold text-xs ${
              licitacao.quality_level === 'ALTA' 
                ? 'bg-emerald-500 text-white' 
                : licitacao.quality_level === 'MEDIA'
                ? 'bg-amber-400 text-amber-900'
                : 'bg-red-300 text-red-900'
            }`}>
              <span>🔒</span>
              <span>Q: {licitacao.quality_score}</span>
            </div>
          )}
          
          {/* 📊 SCORE DE RELEVÂNCIA (P2) */}
          {licitacao.relevance_score !== undefined && (
            <div className={`flex items-center gap-1.5 px-2.5 py-1 rounded-lg font-bold text-sm ${
              licitacao.relevance_level === 'ALTA' 
                ? 'bg-orange-500 text-white' 
                : licitacao.relevance_level === 'MEDIA'
                ? 'bg-yellow-400 text-yellow-900'
                : 'bg-gray-300 text-gray-700'
            }`}>
              <span>{licitacao.relevance_emoji || '📊'}</span>
              <span>{licitacao.relevance_score}/100</span>
            </div>
          )}
          
          {/* Dias até abertura/vigência */}
          {licitacao.dias_ate_abertura !== null && licitacao.status_oportunidade !== 'ENCERRADA' && (
            <div className="flex items-center gap-1 text-sm text-gray-600">
              <Clock size={14} />
              <span className="font-medium">
                {licitacao.is_credenciamento ? (
                  licitacao.dias_ate_abertura > 0 ? `Vigente` : 'Último dia!'
                ) : (
                  licitacao.dias_ate_abertura === 0 ? 'Hoje!' :
                  licitacao.dias_ate_abertura === 1 ? 'Amanhã' :
                  `${licitacao.dias_ate_abertura} dias`
                )}
              </span>
            </div>
          )}
        </div>
      </div>

      {/* CONTEÚDO PRINCIPAL */}
      <div 
        className="p-4 cursor-pointer"
        onClick={() => setExpandido(!expandido)}
      >
        <div className="flex items-start justify-between gap-4">
          {/* Coluna esquerda: Info principal */}
          <div className="flex-1 min-w-0">
            {/* 🎯 LINHA 1: NÚMERO DO EDITAL + MODALIDADE (PROEMINENTE) */}
            <div className="flex items-center gap-3 mb-3 flex-wrap">
              <div className="flex items-center gap-1.5 bg-indigo-100 text-indigo-800 px-3 py-1.5 rounded-lg border border-indigo-200">
                <Hash size={16} className="text-indigo-600" />
                <span className="font-bold text-sm">{getNumeroEdital()}</span>
              </div>
              
              <div className="flex items-center gap-1.5 bg-blue-100 text-blue-800 px-3 py-1.5 rounded-lg border border-blue-200">
                <FileText size={14} className="text-blue-600" />
                <span className="font-semibold text-sm">{getModalidade()}</span>
              </div>

              {getFonteBadge(licitacao.fonte)}
              
              {licitacao.esfera && (
                <span className="text-xs text-gray-600 bg-gray-100 px-2 py-1 rounded">
                  {licitacao.esfera}
                </span>
              )}
            </div>

            {/* Linha 2: Órgão + Estado */}
            <div className="flex items-center gap-2 mb-2 text-sm">
              <Building2 size={16} className="text-gray-500 flex-shrink-0" />
              <span className="font-semibold text-gray-900 truncate">
                {licitacao.orgao || licitacao.orgao_licitante || 'Órgão não informado'}
              </span>
              <MapPin size={14} className="text-gray-400 flex-shrink-0 ml-2" />
              <span className="text-gray-600">{licitacao.uf || licitacao.estado}</span>
              {licitacao.municipio && (
                <span className="text-gray-500 text-xs">• {licitacao.municipio}</span>
              )}
            </div>

            {/* Linha 3: Objeto (truncado) */}
            <div className="mb-3">
              <p className="text-sm text-gray-700 line-clamp-2">
                {licitacao.objeto || licitacao.medicamento || 'Objeto não informado'}
              </p>
            </div>

            {/* 🎯 LINHA 4: DATA DE ABERTURA EM DESTAQUE (PADRÃO EFFECTI) */}
            {licitacao.data_abertura && (
              <div className="mb-3 p-3 bg-amber-50 border-l-4 border-amber-500 rounded-r-lg">
                <div className="flex items-center gap-2">
                  <Calendar size={18} className="text-amber-600" />
                  <span className="text-sm font-bold text-amber-800">
                    📅 Data de Abertura: {formatarData(licitacao.data_abertura)}
                  </span>
                </div>
              </div>
            )}
            
            {/* Datas secundárias */}
            <div className="flex items-center gap-4 text-xs text-gray-500 flex-wrap mb-3">
              {licitacao.data_publicacao && (
                <span className="flex items-center gap-1 bg-gray-100 px-2 py-1 rounded">
                  📋 Publicação: <span className="font-medium text-gray-700">{formatarData(licitacao.data_publicacao)}</span>
                </span>
              )}
            </div>
            
            {/* 📦 ITENS CORRESPONDENTES À BUSCA (PADRÃO EFFECTI) */}
            {/* Prioridade: itens_correspondentes > itens_edital */}
            {((licitacao.itens_correspondentes && licitacao.itens_correspondentes.length > 0) || 
              (licitacao.itens_edital && licitacao.itens_edital.length > 0)) ? (
              <div className="mt-3 p-3 bg-blue-50 border-l-4 border-blue-500 rounded-r-lg">
                <div className="flex items-center gap-2 mb-2">
                  <Package size={16} className="text-blue-600" />
                  <span className="text-sm font-bold text-blue-800">
                    🎯 Itens do Edital ({(licitacao.itens_correspondentes || licitacao.itens_edital || []).length})
                  </span>
                </div>
                <p className="text-xs text-blue-600 mb-2 italic">* Dados extraídos diretamente do edital oficial</p>
                <ul className="space-y-2">
                  {(mostrarTodosItens 
                    ? (licitacao.itens_correspondentes || licitacao.itens_edital || [])
                    : (licitacao.itens_correspondentes || licitacao.itens_edital || []).slice(0, 3)
                  ).map((item, idx) => {
                    const numItem = item.numero_item || 'NA';
                    const qtd = item.quantidade || 'NA';
                    const unidade = item.unidade || '';
                    const valorUn = item.valor_unitario;
                    const valorTotal = item.valor_total;
                    
                    return (
                      <li key={idx} className="flex flex-col gap-1 text-sm bg-white p-3 rounded border border-blue-100">
                        <div className="flex items-start gap-2">
                          <span className={`px-2 py-1 rounded text-xs font-bold flex-shrink-0 ${numItem === 'NA' ? 'bg-red-500 text-white' : 'bg-blue-600 text-white'}`}>
                            Item {numItem}
                          </span>
                          <span className="text-gray-800 font-medium flex-1">
                            {item.descricao?.substring(0, 150) || 'Descrição não disponível'}
                            {item.descricao?.length > 150 ? '...' : ''}
                          </span>
                          {item.termo_match && (
                            <span className="bg-green-500 text-white px-2 py-0.5 rounded text-xs flex-shrink-0">
                              ✓ {item.termo_match}
                            </span>
                          )}
                        </div>
                        <div className="flex items-center gap-3 text-xs ml-16">
                          <span className={qtd === 'NA' ? 'text-red-600 font-semibold' : 'text-gray-600'}>
                            Qtd: {qtd === 'NA' ? <span className="bg-red-100 px-1 rounded">NA</span> : `${qtd} ${unidade}`}
                          </span>
                          <span className={!valorUn || valorUn === 'NA' ? 'text-red-600 font-semibold' : 'text-gray-600'}>
                            Valor unit.: {!valorUn || valorUn === 'NA' ? <span className="bg-red-100 px-1 rounded">NA</span> : `R$ ${parseFloat(valorUn).toLocaleString('pt-BR', {minimumFractionDigits: 2})}`}
                          </span>
                          <span className={!valorTotal || valorTotal === 'NA' ? 'text-red-600 font-semibold' : 'text-green-700 font-bold'}>
                            Total: {!valorTotal || valorTotal === 'NA' ? <span className="bg-red-100 px-1 rounded">NA</span> : `R$ ${parseFloat(valorTotal).toLocaleString('pt-BR', {minimumFractionDigits: 2})}`}
                          </span>
                        </div>
                      </li>
                    );
                  })}
                </ul>
                {(licitacao.itens_correspondentes || licitacao.itens_edital || []).length > 3 && (
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      setMostrarTodosItens(!mostrarTodosItens);
                    }}
                    className="mt-2 text-xs text-blue-700 hover:text-blue-900 font-medium flex items-center gap-1"
                  >
                    <List size={12} />
                    {mostrarTodosItens 
                      ? 'Mostrar menos' 
                      : `Ver todos os ${(licitacao.itens_correspondentes || licitacao.itens_edital || []).length} itens`}
                  </button>
                )}
              </div>
            ) : (
              <div className="mt-3 p-3 bg-amber-50 border-l-4 border-amber-500 rounded-r-lg">
                <span className="text-sm text-amber-800">
                  ⚠️ <strong>Itens não estruturados:</strong> Este edital não possui itens extraídos automaticamente. 
                  Consulte o PDF do edital para detalhes.
                </span>
              </div>
            )}
          </div>

          {/* Coluna direita: Botão Ver Edital + Expandir */}
          <div className="flex flex-col items-end gap-2">
            {/* 📥 BOTÃO VER EDITAL (Padrão Effecti) */}
            {isLinkValido ? (
              <a
                href={getLinkEdital(licitacao)}
                target="_blank"
                rel="noopener noreferrer"
                onClick={(e) => e.stopPropagation()}
                className="flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-green-600 to-emerald-600 text-white rounded-lg hover:from-green-700 hover:to-emerald-700 transition-all font-semibold shadow-md text-sm whitespace-nowrap"
              >
                <ExternalLink size={16} />
                Ver Edital
              </a>
            ) : (
              <div className="flex items-center gap-2 px-4 py-2 bg-gray-100 text-gray-600 rounded-lg text-sm whitespace-nowrap border border-gray-300">
                <FileText size={16} />
                <span className="truncate max-w-[120px]">Buscar: {getNumeroEdital()}</span>
              </div>
            )}

            {/* Badges adicionais */}
            <div className="flex gap-1 flex-wrap justify-end">
              {licitacao.is_saude && (
                <span className="inline-flex items-center px-2 py-0.5 bg-emerald-100 text-emerald-800 text-xs rounded-full border border-emerald-300">
                  🏥 Saúde
                </span>
              )}
              {licitacao.is_acionavel && (
                <span className="inline-flex items-center px-2 py-0.5 bg-green-100 text-green-800 text-xs rounded-full border border-green-300">
                  ✅ Acionável
                </span>
              )}
            </div>

            {/* Botão expandir/recolher */}
            <button
              className="p-2 hover:bg-gray-100 rounded-full transition-colors"
              onClick={(e) => {
                e.stopPropagation();
                setExpandido(!expandido);
              }}
            >
              {expandido ? <ChevronUp size={20} /> : <ChevronDown size={20} />}
            </button>
          </div>
        </div>

        {/* Tags */}
        {(() => {
          const tags = Array.isArray(licitacao.tags) ? licitacao.tags : [];
          return tags.length > 0 && (
            <div className="flex gap-2 mt-3 flex-wrap">
              {tags.slice(0, 5).map((tag, idx) => (
                <span
                  key={idx}
                  className="inline-flex items-center gap-1 px-2 py-1 bg-indigo-50 text-indigo-700 text-xs rounded-full"
                >
                  <Tag size={10} />
                  {String(tag).replace('_', ' ')}
                </span>
              ))}
              {tags.length > 5 && (
                <span className="text-xs text-gray-400">+{tags.length - 5}</span>
              )}
            </div>
          );
        })()}
      </div>

      {/* DETALHES EXPANDIDOS */}
      {expandido && (
        <div className="border-t border-gray-200 bg-gray-50">
          <div className="p-4 space-y-4">
            {/* Seção: Informações Detalhadas */}
            <div className="bg-white rounded-lg p-4 border border-gray-200">
              <h4 className="font-semibold text-gray-900 mb-3 flex items-center gap-2">
                <Building2 size={18} className="text-blue-600" />
                Informações da Licitação
              </h4>
              
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
                <div>
                  <span className="text-gray-600">Número do Edital:</span>
                  <span className="ml-2 font-bold text-gray-900">{getNumeroEdital()}</span>
                </div>
                
                <div>
                  <span className="text-gray-600">Modalidade:</span>
                  <span className="ml-2 font-semibold text-gray-900">{getModalidade()}</span>
                </div>
                
                <div>
                  <span className="text-gray-600">Status:</span>
                  <span className={`ml-2 font-semibold ${
                    licitacao.status_oportunidade === 'ATIVA' ? 'text-green-600' :
                    licitacao.status_oportunidade === 'FUTURA' ? 'text-yellow-600' :
                    'text-gray-600'
                  }`}>
                    {licitacao.status_oportunidade || 'N/A'}
                  </span>
                </div>
                
                {licitacao.fonte && (
                  <div>
                    <span className="text-gray-600">Fonte:</span>
                    <span className="ml-2 font-medium text-gray-900">{licitacao.fonte}</span>
                  </div>
                )}

                {licitacao.data_publicacao && (
                  <div>
                    <span className="text-gray-600">Publicação:</span>
                    <span className="ml-2 font-medium text-gray-900">{formatarData(licitacao.data_publicacao)}</span>
                  </div>
                )}

                {licitacao.data_abertura && (
                  <div>
                    <span className="text-gray-600">Abertura:</span>
                    <span className="ml-2 font-medium text-gray-900">{formatarData(licitacao.data_abertura)}</span>
                  </div>
                )}
                
                {licitacao.cnpj_orgao && (
                  <div>
                    <span className="text-gray-600">CNPJ Órgão:</span>
                    <span className="ml-2 font-medium text-gray-900">{licitacao.cnpj_orgao}</span>
                  </div>
                )}
              </div>
            </div>

            {/* Seção: Objeto */}
            {licitacao.objeto && (
              <div className="bg-white rounded-lg p-4 border border-gray-200">
                <h4 className="font-semibold text-gray-900 mb-2">📄 Objeto da Licitação</h4>
                <p className="text-sm text-gray-700 leading-relaxed">
                  {licitacao.objeto}
                </p>
              </div>
            )}

            {/* Seção: Ações (Botões) */}
            <div className="flex gap-3 flex-wrap">
              {isLinkValido && (
                <a
                  href={getLinkEdital(licitacao)}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex-1 min-w-[200px] inline-flex items-center justify-center gap-2 px-4 py-3 bg-green-600 text-white rounded-lg hover:bg-green-700 transition-colors font-medium shadow-sm"
                >
                  <ExternalLink size={18} />
                  Acessar Edital Completo
                </a>
              )}
              
              {licitacao.link_documento && (
                <a
                  href={licitacao.link_documento}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex-1 min-w-[200px] inline-flex items-center justify-center gap-2 px-4 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors font-medium shadow-sm"
                >
                  <FileText size={18} />
                  Baixar Documento (PDF)
                </a>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
