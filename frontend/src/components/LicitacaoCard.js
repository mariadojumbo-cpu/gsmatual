import React, { useState } from 'react';
import { ChevronDown, ChevronUp, FileText, ExternalLink, Calendar, Building2, MapPin, Tag } from 'lucide-react';

export default function LicitacaoCard({ licitacao }) {
  const [expandido, setExpandido] = useState(false);

  /**
   * 🔗 RESOLUÇÃO DE LINK (Padrão Effecti - OBRIGATÓRIO)
   * 
   * Prioridade:
   * 1. link_edital (já resolvido pelo backend)
   * 2. link_pncp (PNCP direto)
   * 3. link_origem (portal do órgão)
   * 4. Fallback: busca no PNCP
   * 
   * Regra de Ouro: Link útil ou nada
   * - Nunca retorna links para datasets ou páginas genéricas
   */
  const getLinkEdital = (lic) => {
    // 1. Link já resolvido pelo backend (preferencial)
    if (lic.link_edital && lic.link_edital.startsWith('http') && !lic.link_edital.endsWith('=')) {
      return lic.link_edital;
    }
    
    // 2. Link PNCP direto
    if (lic.link_pncp && lic.link_pncp.startsWith('http')) {
      return lic.link_pncp;
    }
    
    // 3. Link de origem (portal do órgão)
    const url = lic.link_origem || '';
    if (url && url.startsWith('http') && !url.endsWith('chave=') && !url.endsWith('=')) {
      // Verificar se não é um dataset/portal de dados
      if (!url.includes('dados.gov.br') && !url.includes('conjunto-de-dados')) {
        return url;
      }
    }
    
    // 4. Link de documento PDF
    if (lic.link_documento && lic.link_documento.startsWith('http')) {
      return lic.link_documento;
    }
    
    // 5. Fallback: construir busca no PNCP
    const query = lic.numero_processo || lic.fonte_id || lic.id_externo || '';
    if (query) {
      return `https://pncp.gov.br/app/editais?q=${encodeURIComponent(query)}`;
    }
    
    // 6. Último fallback: página inicial do PNCP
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

  // Emoji do status (otimizado para prospecção)
  const getStatusEmoji = (status) => {
    const statusLower = (status || '').toLowerCase();
    
    if (statusLower.includes('agendado')) return '📅';
    if (statusLower.includes('publicado')) return '📢';
    if (statusLower.includes('aberto') || statusLower.includes('proposta')) return '🟢';
    if (statusLower.includes('andamento')) return '⏳';
    if (statusLower.includes('ativa') || statusLower.includes('futura')) return '🔵';
    if (statusLower.includes('licitação')) return '🟡';
    if (statusLower.includes('encerrad') || statusLower.includes('concluíd')) return '⚪';
    if (statusLower.includes('cancelad') || statusLower.includes('revogad')) return '🔴';
    
    return '⚪';
  };

  // Determinar cor do status (otimizado para prospecção)
  const getStatusColor = (status) => {
    const statusLower = (status || '').toLowerCase();
    
    // Status de PROSPECÇÃO (processos futuros/abertos) - ALTA PRIORIDADE
    if (statusLower.includes('agendado')) 
      return 'bg-blue-100 text-blue-800 border-blue-400';
    if (statusLower.includes('publicado')) 
      return 'bg-cyan-100 text-cyan-800 border-cyan-400';
    if (statusLower.includes('aberto') || statusLower.includes('proposta')) 
      return 'bg-green-100 text-green-800 border-green-400';
    if (statusLower.includes('andamento')) 
      return 'bg-lime-100 text-lime-800 border-lime-400';
    
    // Status de ATIVO
    if (statusLower.includes('ativa') || statusLower.includes('ativo') || statusLower.includes('futura')) 
      return 'bg-emerald-100 text-emerald-800 border-emerald-400';
    if (statusLower.includes('licitação')) 
      return 'bg-yellow-100 text-yellow-800 border-yellow-400';
    
    // Status de ENCERRADO
    if (statusLower.includes('encerrad') || statusLower.includes('concluíd') || statusLower.includes('homolog')) 
      return 'bg-gray-100 text-gray-600 border-gray-300';
    
    // Status de CANCELADO
    if (statusLower.includes('cancelad') || statusLower.includes('revogad') || statusLower.includes('anulad')) 
      return 'bg-red-100 text-red-800 border-red-400';
    
    return 'bg-gray-100 text-gray-800 border-gray-300';
  };

  // Badge de fonte
  const getFonteBadge = (fonte) => {
    const badges = {
      'PNCP': { cor: 'bg-purple-600', texto: 'PNCP' },
      'ComprasNet': { cor: 'bg-blue-600', texto: 'ComprasNet' },
      'estadual': { cor: 'bg-green-600', texto: 'Estadual' }
    };
    const badge = badges[fonte] || { cor: 'bg-gray-600', texto: fonte };
    return (
      <span className={`${badge.cor} text-white text-xs px-2 py-1 rounded-full font-medium`}>
        {badge.texto}
      </span>
    );
  };

  // Calcular urgência (usa campo iminencia do backend se disponível)
  const calcularUrgencia = () => {
    // PRIORIDADE 1: Usar iminencia do backend (já calculado)
    if (licitacao.iminencia !== undefined && licitacao.iminencia !== null) {
      const dias = licitacao.iminencia;
      
      if (dias < 0) return { 
        texto: 'Encerrada', 
        cor: 'text-gray-500', 
        bgCor: 'bg-gray-100',
        emoji: '⚪'
      };
      if (dias === 0) return { 
        texto: 'HOJE!', 
        cor: 'text-white', 
        bgCor: 'bg-red-600 animate-pulse',
        emoji: '🔴'
      };
      if (dias === 1) return { 
        texto: 'Amanhã!', 
        cor: 'text-white', 
        bgCor: 'bg-red-500',
        emoji: '🔴'
      };
      if (dias <= 3) return { 
        texto: `${dias} dias`, 
        cor: 'text-white', 
        bgCor: 'bg-red-500',
        emoji: '🔴'
      };
      if (dias <= 7) return { 
        texto: `${dias} dias`, 
        cor: 'text-white', 
        bgCor: 'bg-orange-500',
        emoji: '🟠'
      };
      if (dias <= 15) return { 
        texto: `${dias} dias`, 
        cor: 'text-white', 
        bgCor: 'bg-yellow-500',
        emoji: '🟡'
      };
      return { 
        texto: `${dias} dias`, 
        cor: 'text-gray-700', 
        bgCor: 'bg-gray-200',
        emoji: '🟢'
      };
    }
    
    // FALLBACK: Calcular localmente a partir de data_final
    if (!licitacao.data_final) return null;
    try {
      const dataFinal = new Date(licitacao.data_final);
      const hoje = new Date();
      const diffDias = Math.ceil((dataFinal - hoje) / (1000 * 60 * 60 * 24));
      
      if (diffDias < 0) return { texto: 'Encerrada', cor: 'text-gray-500', bgCor: 'bg-gray-100', emoji: '⚪' };
      if (diffDias === 0) return { texto: 'HOJE!', cor: 'text-white', bgCor: 'bg-red-600 animate-pulse', emoji: '🔴' };
      if (diffDias === 1) return { texto: 'Amanhã!', cor: 'text-white', bgCor: 'bg-red-500', emoji: '🔴' };
      if (diffDias <= 3) return { texto: `${diffDias} dias`, cor: 'text-white', bgCor: 'bg-red-500', emoji: '🔴' };
      if (diffDias <= 7) return { texto: `${diffDias} dias`, cor: 'text-white', bgCor: 'bg-orange-500', emoji: '🟠' };
      if (diffDias <= 15) return { texto: `${diffDias} dias`, cor: 'text-white', bgCor: 'bg-yellow-500', emoji: '🟡' };
      return { texto: `${diffDias} dias`, cor: 'text-gray-700', bgCor: 'bg-gray-200', emoji: '🟢' };
    } catch {
      return null;
    }
  };

  const urgencia = calcularUrgencia();

  return (
    <div className="bg-white border border-gray-200 rounded-lg shadow-sm hover:shadow-md transition-shadow mb-4">
      {/* CABEÇALHO COMPACTO (sempre visível) */}
      <div 
        className="p-4 cursor-pointer"
        onClick={() => setExpandido(!expandido)}
      >
        <div className="flex items-start justify-between gap-4">
          {/* Coluna esquerda: Info principal */}
          <div className="flex-1 min-w-0">
            {/* Linha 1: Status + Fonte + Badges de Saúde/Urgente */}
            <div className="flex items-center gap-2 mb-2 flex-wrap">
              <span className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-medium border ${getStatusColor(licitacao.status)}`}>
                {getStatusEmoji(licitacao.status)}
                <span className="ml-1">{licitacao.status}</span>
              </span>
              {getFonteBadge(licitacao.fonte)}
              {licitacao.esfera && (
                <span className="text-xs text-gray-600 bg-gray-100 px-2 py-1 rounded">
                  {licitacao.esfera}
                </span>
              )}
              {/* Badge de Saúde (Enriquecimento) */}
              {licitacao.is_saude && (
                <span className="inline-flex items-center px-2 py-0.5 bg-emerald-100 text-emerald-800 text-xs rounded-full border border-emerald-300 font-semibold">
                  🏥 Saúde
                </span>
              )}
              {/* Badge de Urgente (Enriquecimento) */}
              {licitacao.is_urgente && (
                <span className="inline-flex items-center px-2 py-0.5 bg-red-100 text-red-800 text-xs rounded-full border border-red-300 font-semibold animate-pulse">
                  🚨 URGENTE
                </span>
              )}
            </div>

            {/* Linha 2: Órgão + Estado */}
            <div className="flex items-center gap-2 mb-2 text-sm">
              <Building2 size={16} className="text-gray-500 flex-shrink-0" />
              <span className="font-semibold text-gray-900 truncate">
                {licitacao.orgao_licitante}
              </span>
              <MapPin size={14} className="text-gray-400 flex-shrink-0" />
              <span className="text-gray-600">{licitacao.estado}</span>
            </div>

            {/* Linha 3: Medicamento */}
            <div className="mb-2">
              <span className="text-lg font-bold text-blue-900">
                💊 {licitacao.medicamento}
              </span>
              {licitacao.itens && licitacao.itens.length > 0 && (
                <span className="ml-2 text-sm text-gray-600">
                  ({licitacao.itens.length} {licitacao.itens.length === 1 ? 'item' : 'itens'})
                </span>
              )}
            </div>

            {/* Linha 4: Modalidade + Número + Processo */}
            <div className="flex items-center gap-3 text-sm text-gray-600 flex-wrap">
              <span className="font-medium">{licitacao.modalidade}</span>
              {licitacao.numero_pregao && (
                <span>• Nº {licitacao.numero_pregao}</span>
              )}
              {licitacao.numero_processo && (
                <span>• Proc: {licitacao.numero_processo}</span>
              )}
              {licitacao.uasg && (
                <span>• UASG: {licitacao.uasg}</span>
              )}
            </div>
            
            {/* Linha 5: Datas (OBRIGATÓRIO - sempre visível) */}
            <div className="flex items-center gap-4 text-xs text-gray-500 mt-2 flex-wrap">
              {licitacao.data_publicacao && (
                <span className="flex items-center gap-1">
                  📅 Publicação: <span className="font-medium text-gray-700">{formatarData(licitacao.data_publicacao)}</span>
                </span>
              )}
              {licitacao.data_abertura && (
                <span className="flex items-center gap-1">
                  ⏳ Abertura: <span className="font-medium text-gray-700">{formatarData(licitacao.data_abertura)}</span>
                </span>
              )}
              {!licitacao.data_publicacao && !licitacao.data_abertura && licitacao.data_inicial && (
                <span className="flex items-center gap-1">
                  📅 Data: <span className="font-medium text-gray-700">{formatarData(licitacao.data_inicial)}</span>
                </span>
              )}
            </div>
          </div>

          {/* Coluna direita: Score + Iminência + Botão expandir */}
          <div className="flex flex-col items-end gap-2">
            {/* Score de Relevância (quando disponível) */}
            {licitacao.score_relevancia > 0 && (
              <div className="bg-gradient-to-r from-purple-500 to-indigo-600 text-white px-3 py-1 rounded-lg text-sm font-bold shadow">
                Score: {licitacao.score_relevancia}
              </div>
            )}
            
            {/* Badge de Iminência/Urgência (usa display do backend se disponível) */}
            {(licitacao.iminencia_display || urgencia) && (
              <div className="text-right">
                {licitacao.iminencia_display ? (
                  <div className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-bold shadow-sm ${
                    licitacao.iminencia_badge === '🔴' ? 'bg-red-600 text-white animate-pulse' :
                    licitacao.iminencia_badge === '🟠' ? 'bg-orange-500 text-white' :
                    licitacao.iminencia_badge === '🟡' ? 'bg-yellow-500 text-white' :
                    licitacao.iminencia_badge === '🟢' ? 'bg-green-500 text-white' :
                    licitacao.iminencia_badge === '🔵' ? 'bg-blue-400 text-white' :
                    licitacao.iminencia_badge === '❌' ? 'bg-gray-400 text-white' :
                    'bg-gray-200 text-gray-700'
                  }`}>
                    <span>{licitacao.iminencia_display}</span>
                  </div>
                ) : urgencia && (
                  <div className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg ${urgencia.bgCor} ${urgencia.cor} text-sm font-bold shadow-sm`}>
                    <span>{urgencia.emoji}</span>
                    <span>{urgencia.texto}</span>
                  </div>
                )}
                {licitacao.data_final && (
                  <div className="text-xs text-gray-500 mt-1.5 flex items-center justify-end gap-1">
                    <Calendar size={12} />
                    {formatarData(licitacao.data_final)}
                  </div>
                )}
              </div>
            )}

            {/* 📥 BOTÃO VER EDITAL (Padrão Effecti) - Só exibe se link é VÁLIDO */}
            {licitacao.link_status === 'VALIDO' && licitacao.link_edital ? (
              <a
                href={licitacao.link_edital}
                target="_blank"
                rel="noopener noreferrer"
                onClick={(e) => e.stopPropagation()}
                className="flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-green-600 to-emerald-600 text-white rounded-lg hover:from-green-700 hover:to-emerald-700 transition-all font-semibold shadow-md text-sm whitespace-nowrap"
              >
                <FileText size={16} />
                Ver Edital
              </a>
            ) : licitacao.link_edital && !licitacao.link_edital.includes('?q=') ? (
              // Fallback: link existe mas não foi marcado como válido - tentar usar
              <a
                href={licitacao.link_edital}
                target="_blank"
                rel="noopener noreferrer"
                onClick={(e) => e.stopPropagation()}
                className="flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-green-600 to-emerald-600 text-white rounded-lg hover:from-green-700 hover:to-emerald-700 transition-all font-semibold shadow-md text-sm whitespace-nowrap"
              >
                <FileText size={16} />
                Ver Edital
              </a>
            ) : (
              // Link inválido - mostrar número do processo
              <div className="flex items-center gap-2 px-4 py-2 bg-gray-100 text-gray-600 rounded-lg text-sm whitespace-nowrap border border-gray-300">
                <FileText size={16} />
                <span>Buscar: {licitacao.numero_processo || 'N/A'}</span>
              </div>
            )}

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

        {/* Tags de Saúde Enriquecidas (Inteligência de Negócios) */}
        {(() => {
          // 🛡️ PROTEÇÃO DEFENSIVA: Garantir que tags_saude é sempre array
          const tagsSaude = Array.isArray(licitacao.tags_saude) ? licitacao.tags_saude : [];
          return tagsSaude.length > 0 && (
            <div className="flex gap-2 mt-3 flex-wrap">
              {tagsSaude.map((tag, idx) => (
                <span
                  key={idx}
                  className="inline-flex items-center gap-1 px-2.5 py-1 bg-emerald-50 text-emerald-700 text-xs rounded-full border border-emerald-200 font-medium"
                >
                  {tag}
                </span>
              ))}
              {/* Score de Relevância */}
              {licitacao.score_relevancia > 0 && (
                <span className="inline-flex items-center gap-1 px-2.5 py-1 bg-purple-100 text-purple-800 text-xs rounded-full border border-purple-200 font-bold">
                  📊 Score: {licitacao.score_relevancia}
                </span>
              )}
            </div>
          );
        })()}
        
        {/* Tags legadas (fallback) */}
        {(() => {
          // 🛡️ PROTEÇÃO DEFENSIVA: Garantir que tags é sempre array
          const tags = Array.isArray(licitacao.tags) ? licitacao.tags : [];
          const tagsSaude = Array.isArray(licitacao.tags_saude) ? licitacao.tags_saude : [];
          return tagsSaude.length === 0 && tags.length > 0 && (
            <div className="flex gap-2 mt-3 flex-wrap">
              {tags.map((tag, idx) => (
                <span
                  key={idx}
                  className="inline-flex items-center gap-1 px-2 py-1 bg-indigo-50 text-indigo-700 text-xs rounded-full"
                >
                  <Tag size={12} />
                  {String(tag).replace('_', ' ').toUpperCase()}
                </span>
              ))}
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
                {licitacao.fonte_nome && (
                  <div>
                    <span className="text-gray-600">Fonte:</span>
                    <span className="ml-2 font-medium text-gray-900">{licitacao.fonte_nome}</span>
                  </div>
                )}
                
                {licitacao.numero_processo && (
                  <div>
                    <span className="text-gray-600">Processo:</span>
                    <span className="ml-2 font-medium text-gray-900">{licitacao.numero_processo}</span>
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

            {/* Seção: Itens */}
            {licitacao.itens && licitacao.itens.length > 0 && (
              <div className="bg-white rounded-lg p-4 border border-gray-200">
                <h4 className="font-semibold text-gray-900 mb-3">💊 Itens da Licitação</h4>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead className="bg-gray-50 border-b border-gray-200">
                      <tr>
                        <th className="px-3 py-2 text-left text-xs font-semibold text-gray-700">Item</th>
                        <th className="px-3 py-2 text-left text-xs font-semibold text-gray-700">Descrição</th>
                        <th className="px-3 py-2 text-right text-xs font-semibold text-gray-700">Qtd</th>
                        {licitacao.itens.some(item => item.unidade) && (
                          <th className="px-3 py-2 text-left text-xs font-semibold text-gray-700">Un.</th>
                        )}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {licitacao.itens.slice(0, 5).map((item, idx) => (
                        <tr key={idx} className="hover:bg-gray-50">
                          <td className="px-3 py-2 text-gray-900 font-medium">{item.numero}</td>
                          <td className="px-3 py-2 text-gray-700">{item.descricao}</td>
                          <td className="px-3 py-2 text-right text-gray-900 font-medium">
                            {item.quantidade || 'N/A'}
                          </td>
                          {licitacao.itens.some(item => item.unidade) && (
                            <td className="px-3 py-2 text-gray-600">{item.unidade || '-'}</td>
                          )}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  {licitacao.itens.length > 5 && (
                    <p className="text-xs text-gray-500 mt-2 text-center">
                      + {licitacao.itens.length - 5} itens adicionais
                    </p>
                  )}
                </div>
              </div>
            )}

            {/* Seção: Ações (Botões) */}
            <div className="flex gap-3 flex-wrap">
              {licitacao.link_documento && (
                <a
                  href={licitacao.link_documento}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex-1 min-w-[200px] inline-flex items-center justify-center gap-2 px-4 py-3 bg-green-600 text-white rounded-lg hover:bg-green-700 transition-colors font-medium shadow-sm"
                >
                  <FileText size={18} />
                  Baixar Edital (PDF)
                </a>
              )}
              
              {/* Link secundário para portal de origem (se diferente do principal) */}
              {licitacao.link_origem && licitacao.link_origem !== getLinkEdital(licitacao) && (
                <a
                  href={licitacao.link_origem}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex-1 min-w-[200px] inline-flex items-center justify-center gap-2 px-4 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors font-medium shadow-sm"
                >
                  <ExternalLink size={18} />
                  Ver no Portal Origem
                </a>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
