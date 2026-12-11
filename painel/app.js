/* Monitor Legislativo – PGM Novo Hamburgo: painel */
(function () {
  'use strict';
  var D = window.DADOS || { casas: {} };
  var $ = function (id) { return document.getElementById(id); };

  // ------------------------------------------------------------------ fontes
  var CASAS = {
    cmnh: { nome: 'Câmara Municipal de Novo Hamburgo', curto: 'Câmara Municipal', tipo: 'proj', integral: true,
      fonte: 'Dados extraídos do SAPL da Câmara Municipal de Novo Hamburgo (<a href="https://sapl.camaranh.rs.gov.br/materia/pesquisar-materia" target="_blank" rel="noopener">sapl.camaranh.rs.gov.br</a>).',
      escopoIntegral: '(projetos, emendas, substitutivos, vetos, redação final, mensagens)' },
    cespro: { nome: 'Normas de Novo Hamburgo publicadas no CESPRO', curto: 'CESPRO', tipo: 'norma', integral: true,
      fonte: 'Dados extraídos do portal de legislação do Município no CESPRO (<a href="https://www.cespro.com.br/visualizarLegislacao.php?cdMunicipio=7707" target="_blank" rel="noopener">cespro.com.br</a>).',
      escopoIntegral: '(texto compilado das normas)' },
    cd: { nome: 'Câmara dos Deputados', curto: 'Câmara dos Deputados', tipo: 'fed',
      fonte: 'Dados abertos da Câmara dos Deputados (<a href="https://dadosabertos.camara.leg.br" target="_blank" rel="noopener">dadosabertos.camara.leg.br</a>). Somente proposições com possível relação com a PGM.' },
    sf: { nome: 'Senado Federal', curto: 'Senado Federal', tipo: 'fed',
      fonte: 'Dados abertos do Senado Federal (<a href="https://legis.senado.leg.br/dadosabertos" target="_blank" rel="noopener">legis.senado.leg.br/dadosabertos</a>). Somente proposições com possível relação com a PGM.' }
  };

  var ABAS = {
    proj: [['alteracoes', 'Alterações no período'], ['pgm', 'Relevantes à PGM'], ['todos', 'Todos em tramitação'],
      ['aprovados', 'Aprovados'], ['arquivados', 'Arquivados'], ['seguidos', '★ Acompanhando']],
    norma: [['alteracoes', 'Novas e alteradas no período'], ['pgm', 'Relevantes à PGM'], ['todos', 'Todas as normas'],
      ['seguidos', '★ Acompanhando']],
    fed: [['alteracoes', 'Alterações no período'], ['todos', 'Em tramitação'], ['encerradas', 'Encerradas'],
      ['seguidos', '★ Acompanhando']]
  };

  var ESCOPOS = {
    proj: [['todos', 'Todos em tramitação'], ['aprovados', 'Só aprovados'], ['arquivados', 'Só arquivados'],
      ['tudo', 'Tudo (em tramitação, aprovados e arquivados)'], ['seguidos', 'Só os que acompanho (★)']],
    norma: [['tudo', 'Todas as normas'], ['seguidos', 'Só as que acompanho (★)']],
    fed: [['tudo', 'Todas (em tramitação e encerradas)'], ['todos', 'Só em tramitação'], ['encerradas', 'Só encerradas'],
      ['seguidos', 'Só as que acompanho (★)']]
  };

  var EVT = {
    novo_processo: 'Novo projeto', doc: 'Novo documento', doc_previo: 'Parecer jurídico (Procuradoria da Câmara)',
    doc_comissao: 'Parecer de comissão', doc_emenda: 'Emenda / substitutivo', doc_veto: 'Veto',
    nova_tramitacao: 'Tramitação', mudanca_situacao: 'Mudança de situação', nova_votacao: 'Votação',
    norma_gerada: 'Norma gerada', saiu_tramitacao: 'Saiu de tramitação', nova_norma: 'Nova norma publicada',
    norma_status: 'Mudança de vigência'
  };
  var ALTS = {
    proj: [['', 'Todas'], ['novo_processo', 'Novos projetos'], ['doc*', 'Qualquer novo documento'],
      ['doc_previo', 'Parecer jurídico (Procuradoria da Câmara)'], ['doc_comissao', 'Pareceres de comissão'],
      ['doc_emenda', 'Emendas / substitutivos'], ['doc_veto', 'Vetos'], ['nova_tramitacao', 'Tramitação'],
      ['mudanca_situacao', 'Mudança de situação'], ['nova_votacao', 'Votações'], ['norma_gerada', 'Norma gerada'],
      ['saiu_tramitacao', 'Saíram de tramitação']],
    norma: [['', 'Todas'], ['nova_norma', 'Novas normas publicadas'], ['norma_status', 'Mudança de vigência (revogação etc.)']],
    fed: [['', 'Todas'], ['novo_processo', 'Novas proposições'], ['nova_tramitacao', 'Tramitação'],
      ['mudanca_situacao', 'Mudança de situação'], ['saiu_tramitacao', 'Saíram de tramitação']]
  };
  var ORDENS = {
    proj: [['alteracao', 'Alteração mais recente'], ['relevancia', 'Relevância PGM'], ['tramitacao', 'Última tramitação'], ['numero', 'Número (mais recente)']],
    norma: [['alteracao', 'Alteração mais recente'], ['data', 'Data da norma'], ['relevancia', 'Relevância PGM'], ['numero', 'Tipo e número']],
    fed: [['alteracao', 'Alteração mais recente'], ['relevancia', 'Relevância PGM'], ['tramitacao', 'Último andamento'], ['numero', 'Número (mais recente)']]
  };
  var NIVEL = { alta: 3, media: 2, baixa: 1, nenhuma: 0 };
  var NOME_NIVEL = { alta: 'PGM: relação direta', media: 'PGM: relação indireta (média)', baixa: 'PGM: relação indireta (baixa)' };

  // ------------------------------------------------------------------ utilitários
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function norm(s) { return String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[º°]/g, 'O').replace(/ª/g, 'A').replace(/["“”']/g, '').replace(/\s+/g, ' ').toUpperCase(); }
  function br(d) { return d && d.length >= 10 ? d.slice(8, 10) + '/' + d.slice(5, 7) + '/' + d.slice(0, 4) : (d || ''); }
  function hojeISO() { var d = new Date(); d.setMinutes(d.getMinutes() - d.getTimezoneOffset()); return d.toISOString().slice(0, 10); }
  function diasAtras(n) { var d = new Date(); d.setDate(d.getDate() - n); d.setMinutes(d.getMinutes() - d.getTimezoneOffset()); return d.toISOString().slice(0, 10); }
  function nivelDe(it) { return (it.relev && it.relev.nivel) || 'nenhuma'; }
  var ultimaColetaDia = (D.ultimaColeta || '').slice(0, 10);

  // ------------------------------------------------------------------ estado
  var params = new URLSearchParams(location.search);
  var casa = params.get('casa');
  try { casa = casa || localStorage.getItem('monitorNH.casa'); } catch (e) { /* sem armazenamento */ }
  if (!CASAS[casa]) casa = 'cmnh';
  var aba = 'alteracoes';
  var limite = 50;
  var consulta = { texto: '', escopo: '' };
  var textosCarregados = {};

  function dadosCasa(c) { return (D.casas && D.casas[c]) || { itens: [], eventos: [] }; }

  // eventos por item
  var EVS = {};
  Object.keys(CASAS).forEach(function (c) {
    var m = {};
    dadosCasa(c).eventos.forEach(function (e) { (m[e.id] = m[e.id] || []).push(e); });
    Object.keys(m).forEach(function (k) { m[k].sort(function (a, b) { return (b.coleta + b.data).localeCompare(a.coleta + a.data); }); });
    EVS[c] = m;
  });

  // ------------------------------------------------------------------ acompanhamento (★)
  function chaveSeg(c) { return 'monitorNH.seg.' + c; }
  function lerSeg(c) { try { return JSON.parse(localStorage.getItem(chaveSeg(c)) || '[]'); } catch (e) { return []; } }
  function gravarSeg(c, l) { try { localStorage.setItem(chaveSeg(c), JSON.stringify(l)); } catch (e) { /* ignora */ } }
  var SEG = {};
  Object.keys(CASAS).forEach(function (c) { SEG[c] = new Set(lerSeg(c)); });
  (function importarDoLink() {
    var s = params.get('seg');
    if (!s) return;
    var n = 0;
    s.split('|').forEach(function (parte) {
      var p = parte.split(':');
      if (!CASAS[p[0]] || !p[1]) return;
      p[1].split(',').forEach(function (id) { if (id && !SEG[p[0]].has(id)) { SEG[p[0]].add(id); n++; } });
      gravarSeg(p[0], Array.from(SEG[p[0]]));
    });
    if (n) setTimeout(function () { alert(n + ' item(ns) do link foram acrescentados à sua lista "Acompanhando".'); }, 300);
    params.delete('seg');
    history.replaceState(null, '', location.pathname + (params.toString() ? '?' + params : ''));
  })();

  // ------------------------------------------------------------------ descrição dos itens
  function rotulo(c, it) {
    if (CASAS[c].tipo === 'norma') return it.titulo;
    return it.sigla + ' ' + it.numero + '/' + it.ano;
  }
  function especie(c, it) { return CASAS[c].tipo === 'norma' ? it.tipo : it.sigla; }
  function situacaoTexto(c, it) {
    var t = CASAS[c].tipo;
    if (t === 'norma') return it.status || '';
    if (t === 'proj') return it.emTramitacao ? (it.status || 'Em tramitação') : (it.desfecho || '');
    return it.situacao || '';
  }
  function dataRef(c, it) {
    var t = CASAS[c].tipo;
    if (t === 'proj') return it.ultTram || it.apresentacao || '';
    if (t === 'norma') return it.publicado || it.data || '';
    return (it.ultAndamento && it.ultAndamento.d) || it.apresentacao || '';
  }
  function anoRef(c, it) {
    var t = CASAS[c].tipo;
    if (t === 'norma') return (it.data || it.publicado || '').slice(0, 4) || String(it.ano || '');
    if (t === 'proj' && !it.emTramitacao) return (it.ultTram || '').slice(0, 4);
    return String(it.ano || '');
  }

  // ------------------------------------------------------------------ período e eventos
  function inicioPeriodo() {
    var p = $('fPeriodo').value;
    if (p === 'tudo') return '0000';
    if (p === 'ultima') return ultimaColetaDia || hojeISO();
    return diasAtras(+p);
  }
  function eventosPeriodo(c, it) {
    var ini = inicioPeriodo(), f = $('fAlteracao').value;
    return (EVS[c][it.id] || []).filter(function (e) {
      if (e.coleta < ini) return false;
      if (!f) return true;
      if (f === 'doc*') return e.tipo.indexOf('doc') === 0;
      return e.tipo === f;
    });
  }

  // ------------------------------------------------------------------ busca
  function termos(q) {
    var out = [], re = /"([^"]+)"|(\S+)/g, m;
    q = q.replace(/[“”]/g, '"');
    while ((m = re.exec(q))) { var t = norm(m[1] || m[2]).trim(); if (t) out.push(t); }
    return out;
  }
  function palheiro(c, it) {
    if (it._p) return it._p;
    var partes = [rotulo(c, it), it.ementa, it.autores, it.tipoDesc, it.tipo, it.status, it.situacao, it.localizacao,
      it.numero, it.nota, it.titulo];
    if (it.numero) partes.push(String(it.numero).replace(/\./g, ''), it.numero + '/' + it.ano);
    (it.assuntos || []).forEach(function (a) { partes.push(a); });
    (it.docs || []).forEach(function (d) { partes.push(d.t, d.autor); });
    if (it.norma) partes.push(it.norma.t);
    if (it.origem) partes.push(it.origem.t);
    it._p = norm(partes.filter(Boolean).join(' | '));
    return it._p;
  }
  function casaBusca(c, it, ts) {
    var p = palheiro(c, it), integral = $('fIntegral').checked && window['TEXTOS_' + c] ? (window['TEXTOS_' + c][it.id] || '') : '';
    return ts.every(function (t) {
      if (p.indexOf(t) >= 0 || (integral && integral.indexOf(t) >= 0)) return true;
      if (/^\d[\d.]*$/.test(t)) { var n = t.replace(/\./g, ''); return p.indexOf(n) >= 0; }
      return false;
    });
  }
  function realce(texto, ts) {
    texto = String(texto || '');
    if (!ts.length) return esc(texto);
    var n = '', i;
    for (i = 0; i < texto.length; i++) n += (norm(texto[i]) || ' ')[0];
    var marcas = new Array(texto.length).fill(false);
    ts.forEach(function (t) {
      if (t.length < 2) return;
      var p = n.indexOf(t);
      while (p >= 0) { for (var k = p; k < p + t.length; k++) marcas[k] = true; p = n.indexOf(t, p + t.length); }
    });
    var out = '', aberto = false;
    for (i = 0; i < texto.length; i++) {
      if (marcas[i] && !aberto) { out += '<mark>'; aberto = true; }
      if (!marcas[i] && aberto) { out += '</mark>'; aberto = false; }
      out += esc(texto[i]);
    }
    return out + (aberto ? '</mark>' : '');
  }

  // ------------------------------------------------------------------ filtragem
  function noConjunto(c, it, conj) {
    var t = CASAS[c].tipo;
    switch (conj) {
      case 'todos': return t === 'norma' ? true : !!it.emTramitacao;
      case 'aprovados': return !it.emTramitacao && it.situacaoFinal === 'aprovado';
      case 'arquivados': return !it.emTramitacao && it.situacaoFinal === 'arquivado';
      case 'encerradas': return !it.emTramitacao;
      case 'seguidos': return SEG[c].has(it.id);
      case 'pgm': return nivelDe(it) !== 'nenhuma' && (t !== 'proj' || it.emTramitacao);
      case 'tudo': return true;
      case 'alteracoes': return true;
    }
    return true;
  }
  function filtrar() {
    var c = casa, itens = dadosCasa(c).itens, ts = termos(consulta.texto);
    var conj = ts.length ? consulta.escopo : aba;
    var fTipo = $('fTipo').value, fRel = $('fRelev').value, fTema = $('fTema').value, fAno = $('fAno').value,
      fVig = $('fVigencia').value;
    var res = [];
    itens.forEach(function (it) {
      if (!noConjunto(c, it, conj)) return;
      var evs = eventosPeriodo(c, it);
      if (!ts.length && aba === 'alteracoes' && !evs.length) return;
      if (fTipo && especie(c, it) !== fTipo) return;
      if (fTema && (it.temas || []).indexOf(fTema) < 0) return;
      if (fAno && anoRef(c, it) !== fAno) return;
      if (fVig && (it.status || '') !== fVig) return;
      if (fRel) {
        var nv = NIVEL[nivelDe(it)];
        if (fRel === 'alta' && nv < 3) return;
        if (fRel === 'media' && nv < 2) return;
        if (fRel === 'baixa' && nv < 1) return;
        if (fRel === 'docs' && !(it.docs || []).some(function (d) { return d.pgm; }) && !(it.relev && it.relev.trechos)) return;
      }
      if (ts.length && !casaBusca(c, it, ts)) return;
      res.push({ it: it, evs: evs });
    });
    var ordem = $('fOrdem').value;
    res.sort(function (a, b) {
      var x = a.it, y = b.it;
      if (ordem === 'relevancia') return ((y.relev || {}).score || 0) - ((x.relev || {}).score || 0) || dataRef(c, y).localeCompare(dataRef(c, x));
      if (ordem === 'tramitacao' || ordem === 'data') return dataRef(c, y).localeCompare(dataRef(c, x));
      if (ordem === 'numero') {
        if (CASAS[c].tipo === 'norma') return (x.tipo || '').localeCompare(y.tipo || '') || (y.data || '').localeCompare(x.data || '') || (+String(y.numero).replace(/\D/g, '') - +String(x.numero).replace(/\D/g, ''));
        return (y.ano - x.ano) || (y.numero - x.numero);
      }
      var ea = a.evs[0] ? a.evs[0].coleta + a.evs[0].data : '', eb = b.evs[0] ? b.evs[0].coleta + b.evs[0].data : '';
      return eb.localeCompare(ea) || dataRef(c, y).localeCompare(dataRef(c, x));
    });
    return { lista: res, termos: ts, conj: conj };
  }

  // ------------------------------------------------------------------ cartões
  function seloRelev(it) {
    var n = nivelDe(it);
    return n === 'nenhuma' ? '' : '<span class="selo ' + n + '" title="' + esc((it.relev.motivos || []).join('; ')) + '">' + NOME_NIVEL[n] + '</span>';
  }
  function seloSituacao(c, it) {
    var t = CASAS[c].tipo;
    if (t === 'norma') {
      var s = it.status || '';
      return s ? '<span class="selo vig-' + norm(s).toLowerCase().replace(/\s+/g, '-') + '">' + esc(s) + '</span>' : '';
    }
    if (t === 'proj') {
      if (it.emTramitacao) return '<span class="selo">Em tramitação</span>';
      return '<span class="selo ' + (it.situacaoFinal === 'aprovado' ? 'apr' : 'arq') + '">' + esc(it.situacaoFinal === 'aprovado' ? 'Aprovado' : 'Arquivado / encerrado') + '</span>';
    }
    return '<span class="selo ' + (it.emTramitacao ? '' : 'arq') + '">' + (it.emTramitacao ? 'Em tramitação' : 'Encerrada') + '</span>';
  }
  function blocoAlteracoes(evs) {
    if (!evs.length) return '';
    var li = evs.slice(0, 12).map(function (e) {
      return '<li' + (e.hist ? ' class="hist" title="Registrado na linha de base (histórico informado pela fonte)"' : '') + '><b>' + br(e.data) + '</b> · ' + esc(EVT[e.tipo] || e.tipo) + ': ' + esc(e.desc) + (e.hist ? ' (histórico)' : '') + '</li>';
    }).join('');
    return '<div class="alts"><b>Alterações no período</b><ul>' + li + (evs.length > 12 ? '<li>… e mais ' + (evs.length - 12) + '</li>' : '') + '</ul></div>';
  }
  function blocoPgm(it) {
    var r = it.relev || {}, n = nivelDe(it), h = '';
    if (n !== 'nenhuma' && r.motivos && r.motivos.length) h += '<div class="motivos ' + n + '">⚖ ' + esc(r.motivos.join(' · ')) + '</div>';
    (r.trechos || []).forEach(function (t) {
      h += '<div class="trecho">Trecho em <a href="' + esc(t.u) + '" target="_blank" rel="noopener">' + esc(t.doc) + '</a>: ' + esc(t.trecho) + '</div>';
    });
    var dp = (it.docs || []).filter(function (d) { return d.pgm; });
    if (dp.length) h += '<div class="docs-pgm"><b>Documentos de interesse da PGM:</b> ' + dp.map(function (d) { return '<a href="' + esc(d.u) + '" target="_blank" rel="noopener">' + esc(d.t) + '</a>'; }).join(' · ') + '</div>';
    return h;
  }
  function tabelaDocs(it, ini) {
    if (!it.docs || !it.docs.length) return '';
    var linhas = it.docs.slice().sort(function (a, b) { return (b.data || '').localeCompare(a.data || ''); }).map(function (d) {
      var novo = d.visto && d.visto >= ini;
      var txt = d.txt === 'vazio' ? ' <span class="txt-falha" title="PDF digitalizado (imagem): sem texto legível">sem texto legível</span>' : d.txt === 'falha' ? ' <span class="txt-falha">texto não lido</span>' : '';
      return '<tr' + (novo ? ' class="doc-novo" title="Documento novo no período"' : '') + '><td>' + br(d.data) + '</td><td>' + esc(d.tipo) + '</td><td>' + (d.pgm ? '<span class="marca-pgm" title="Interesse da PGM">⚖ </span>' : '') + '<a href="' + esc(d.u) + '" target="_blank" rel="noopener">' + esc(d.t) + '</a>' + (d.pagina ? ' (<a href="' + esc(d.pagina) + '" target="_blank" rel="noopener">ficha</a>)' : '') + txt + '</td><td>' + esc(d.autor || '') + '</td></tr>';
    }).join('');
    return '<details class="mais-info"><summary>Documentos (' + it.docs.length + ')</summary><table class="tab-docs"><tr><th>Data</th><th>Tipo</th><th>Documento</th><th>Autor</th></tr>' + linhas + '</table></details>';
  }
  function tabelaTram(c, it) {
    if (!it.tram || !it.tram.length) return '';
    var fed = CASAS[c].tipo === 'fed';
    var linhas = it.tram.map(function (t) {
      return fed ? '<tr><td>' + br(t.d) + '</td><td>' + esc(t.orgao || '') + '</td><td>' + (t.u ? '<a href="' + esc(t.u) + '" target="_blank" rel="noopener">' + esc(t.desc) + '</a>' : esc(t.desc)) + '</td></tr>'
        : '<tr><td>' + br(t.d) + '</td><td>' + esc(t.de) + '</td><td>' + esc(t.para) + '</td><td>' + esc(t.status) + '</td></tr>';
    }).join('');
    var cab = fed ? '<tr><th>Data</th><th>Órgão</th><th>Andamento</th></tr>' : '<tr><th>Data</th><th>De</th><th>Para</th><th>Situação</th></tr>';
    return '<details class="mais-info"><summary>Tramitação (' + it.tram.length + (it.tram.length >= 30 ? ' mais recentes' : '') + ')</summary><table class="tab-docs">' + cab + linhas + '</table></details>';
  }
  function meta(pares) {
    return '<div class="meta">' + pares.filter(function (p) { return p[1]; }).map(function (p) { return '<span>' + p[0] + ': <b>' + p[1] + '</b></span>'; }).join('') + '</div>';
  }
  function cartao(c, r, ts) {
    var it = r.it, t = CASAS[c].tipo, ini = inicioPeriodo();
    var seg = SEG[c].has(it.id);
    var h = '<article class="card r-' + nivelDe(it) + '"><div class="card-topo">';
    h += '<button type="button" class="estrela' + (seg ? ' on' : '') + '" data-seg="' + esc(it.id) + '" title="' + (seg ? 'Deixar de acompanhar' : 'Acompanhar') + '">' + (seg ? '★' : '☆') + '</button>';
    var link = t === 'norma' ? it.u : it.url;
    h += '<a class="num" href="' + esc(link) + '" target="_blank" rel="noopener" title="Abrir na fonte">' + realce(rotulo(c, it), ts) + '</a> ';
    if (t !== 'norma') h += '<span class="selo">' + esc(t === 'proj' ? it.tipoDesc : it.sigla) + '</span> ';
    else h += '<span class="selo">' + esc(it.tipo) + '</span> ';
    h += seloSituacao(c, it) + ' ' + seloRelev(it);
    if (it.primeiroVisto && it.primeiroVisto > (D.inicioMonitoramento || '') && it.primeiroVisto >= ini) h += ' <span class="selo novo">novo</span>';
    h += '</div><div class="ementa">' + realce(it.ementa, ts) + '</div>';
    if (t === 'proj') {
      h += meta([['Autoria', realce(it.autores, ts)], ['Apresentação', br(it.apresentacao)],
        [it.emTramitacao ? 'Situação' : 'Desfecho', esc(situacaoTexto(c, it))], ['Localização', esc(it.localizacao)],
        ['Última tramitação', br(it.ultTram)], ['Prazo', br(it.prazo)], ['Resultado', esc(it.resultado)],
        ['Última ação', esc(it.ultimaAcao)],
        ['Votações', (it.vot || []).map(function (v) { return '<a href="' + esc(v.u) + '" target="_blank" rel="noopener">' + br(v.d) + '</a>'; }).join(', ')],
        ['Norma', it.norma ? '<a href="' + esc(it.norma.u) + '" target="_blank" rel="noopener">' + esc(it.norma.t) + '</a>' + (it.cespro ? ' · <a href="' + esc(it.cespro) + '" target="_blank" rel="noopener">texto no CESPRO</a>' : '') : '']]);
    } else if (t === 'norma') {
      h += meta([['Data', br(it.data)], ['Publicada no portal', br(it.publicado)],
        ['Assuntos', esc((it.assuntos || []).join(', '))],
        ['Original', it.pdf ? '<a href="' + esc(it.pdf) + '" target="_blank" rel="noopener">PDF</a>' : ''],
        ['Origem', it.origem ? '<a href="' + esc(it.origem.u) + '" target="_blank" rel="noopener">' + esc(it.origem.t) + ' (Câmara)</a>' : '']]);
    } else {
      var ua = it.ultAndamento || {};
      h += meta([['Autoria', realce(it.autores, ts)], ['Apresentação', br(it.apresentacao)], ['Situação', esc(it.situacao)],
        ['Órgão', esc(it.orgao)], ['Último andamento', ua.d ? br(ua.d) + ' – ' + esc(ua.desc) : ''],
        ['Inteiro teor', it.inteiroTeor ? '<a href="' + esc(it.inteiroTeor) + '" target="_blank" rel="noopener">abrir</a>' : '']]);
      if (it.nota) h += '<div class="meta"><span>Acompanhamento fixo: <b>' + esc(it.nota) + '</b></span></div>';
    }
    h += blocoAlteracoes(r.evs) + blocoPgm(it);
    if (t === 'proj') h += tabelaDocs(it, ini);
    if (t !== 'norma') h += tabelaTram(c, it);
    return h + '</article>';
  }

  // ------------------------------------------------------------------ montagem da tela
  var ultimo = null;
  function render() {
    var r = filtrar();
    ultimo = r;
    var c = casa, html = r.lista.slice(0, limite).map(function (x) { return cartao(c, x, r.termos); }).join('');
    if (!r.lista.length) {
      html = '<div class="vazio">' + (aba === 'seguidos' && !SEG[c].size ? 'Você ainda não acompanha nenhum item desta fonte. Clique na estrela ☆ ao lado do número para acompanhar.' : 'Nada encontrado com os filtros escolhidos.' + (aba === 'alteracoes' ? ' Experimente ampliar o período.' : '')) + '</div>';
    }
    $('lista').innerHTML = html;
    $('btnMais').hidden = r.lista.length <= limite;
    $('btnMais').textContent = 'Mostrar mais (' + (r.lista.length - limite) + ' restantes)';
    var nome = { proj: ['projeto', 'projetos'], norma: ['norma', 'normas'], fed: ['proposição', 'proposições'] }[CASAS[c].tipo];
    $('contagem').textContent = r.lista.length + ' ' + (r.lista.length === 1 ? nome[0] : nome[1]);
    var rb = $('resumoBusca');
    if (r.termos.length) {
      var esco = (ESCOPOS[CASAS[c].tipo].filter(function (e) { return e[0] === r.conj; })[0] || ['', ''])[1];
      rb.hidden = false;
      rb.innerHTML = 'Pesquisa por <b>' + esc(consulta.texto) + '</b> em <b>' + esc(CASAS[c].nome) + '</b> – ' + esc(esco.toLowerCase()) + ($('fIntegral').checked ? ', incluindo o texto integral' : '') + ': <b>' + r.lista.length + '</b> resultado(s). <button type="button" class="btn-link escuro" id="btnLimparBusca">limpar pesquisa</button>';
      $('btnLimparBusca').onclick = function () { $('fBusca').value = ''; consulta.texto = ''; limite = 50; render(); };
    } else rb.hidden = true;
    $('acoesSeguidos').hidden = aba !== 'seguidos';
    $('avisoLista').hidden = aba !== 'seguidos' || !SEG[c].size;
    var periodoAtivo = aba === 'alteracoes' || r.termos.length === 0;
    $('lblPeriodo').hidden = !periodoAtivo;
    $('lblAlteracao').hidden = aba !== 'alteracoes' || r.termos.length > 0;
  }

  function contarKpis() {
    var c = casa, t = CASAS[c].tipo, itens = dadosCasa(c).itens, ini = inicioPeriodo();
    var comAlt = function (it) { return (EVS[c][it.id] || []).some(function (e) { return e.coleta >= ini; }); };
    var k = [];
    var segAlt = itens.filter(function (it) { return SEG[c].has(it.id) && comAlt(it); }).length;
    var rotPer = $('fPeriodo').selectedOptions[0].textContent.toLowerCase();
    if (t === 'proj') {
      var tram = itens.filter(function (i) { return i.emTramitacao; });
      var docsNovos = 0;
      itens.forEach(function (it) { (EVS[c][it.id] || []).forEach(function (e) { if (e.coleta >= ini && e.tipo.indexOf('doc') === 0) docsNovos++; }); });
      k = [[tram.length, 'em tramitação', { aba: 'todos' }],
        [itens.filter(comAlt).length, 'com alterações (' + rotPer + ')', { aba: 'alteracoes' }],
        [docsNovos, 'novos documentos (' + rotPer + ')', { aba: 'alteracoes', alt: 'doc*' }],
        [tram.filter(function (i) { return nivelDe(i) === 'alta'; }).length, 'em tramitação com relação direta com a PGM', { aba: 'pgm', rel: 'alta' }, 'alta'],
        [itens.filter(function (i) { return !i.emTramitacao && i.situacaoFinal === 'aprovado'; }).length, 'aprovados desde ' + (D.anoInicio || ''), { aba: 'aprovados' }, 'verde'],
        [itens.filter(function (i) { return !i.emTramitacao && i.situacaoFinal === 'arquivado'; }).length, 'arquivados / encerrados', { aba: 'arquivados' }],
        [SEG[c].size, 'acompanhando' + (SEG[c].size ? ' · ' + segAlt + ' com alteração' : ''), { aba: 'seguidos' }]];
    } else if (t === 'norma') {
      var novas = itens.filter(function (it) { return (EVS[c][it.id] || []).some(function (e) { return e.coleta >= ini && e.tipo === 'nova_norma'; }); }).length;
      k = [[itens.length, 'normas publicadas desde ' + (D.anoInicio || ''), { aba: 'todos' }],
        [novas, 'novas publicações (' + rotPer + ')', { aba: 'alteracoes', alt: 'nova_norma' }],
        [itens.filter(function (i) { return nivelDe(i) === 'alta'; }).length, 'com relação direta com a PGM', { aba: 'pgm', rel: 'alta' }, 'alta'],
        [itens.filter(function (i) { return nivelDe(i) !== 'nenhuma'; }).length, 'com alguma relação com a PGM', { aba: 'pgm' }],
        [itens.filter(function (i) { return i.status === 'EM VIGOR'; }).length, 'em vigor', { aba: 'todos', vig: 'EM VIGOR' }, 'verde'],
        [SEG[c].size, 'acompanhando' + (SEG[c].size ? ' · ' + segAlt + ' com alteração' : ''), { aba: 'seguidos' }]];
    } else {
      var tr = itens.filter(function (i) { return i.emTramitacao; });
      k = [[tr.length, 'em tramitação com possível relação com a PGM', { aba: 'todos' }],
        [itens.filter(comAlt).length, 'com alterações (' + rotPer + ')', { aba: 'alteracoes' }],
        [tr.filter(function (i) { return nivelDe(i) === 'alta'; }).length, 'com relação direta (em tramitação)', { aba: 'todos', rel: 'alta' }, 'alta'],
        [itens.filter(function (i) { return !i.emTramitacao; }).length, 'encerradas', { aba: 'encerradas' }],
        [SEG[c].size, 'acompanhando' + (SEG[c].size ? ' · ' + segAlt + ' com alteração' : ''), { aba: 'seguidos' }]];
    }
    $('kpis').innerHTML = k.map(function (x, i) { return '<button type="button" class="kpi ' + (x[3] || '') + '" data-k="' + i + '"><div class="v">' + x[0].toLocaleString('pt-BR') + '</div><div class="r">' + esc(x[1]) + '</div></button>'; }).join('');
    Array.prototype.forEach.call($('kpis').querySelectorAll('.kpi'), function (b) {
      b.onclick = function () {
        var a = k[+b.dataset.k][2];
        limparFiltros(true);
        if (a.rel) $('fRelev').value = a.rel;
        if (a.alt) $('fAlteracao').value = a.alt;
        if (a.vig) $('fVigencia').value = a.vig;
        mudarAba(a.aba);
      };
    });
  }

  function opcoes(sel, lista, manter) {
    var v = sel.value;
    sel.innerHTML = lista.map(function (o) { return '<option value="' + esc(o[0]) + '">' + esc(o[1]) + '</option>'; }).join('');
    if (manter && lista.some(function (o) { return o[0] === v; })) sel.value = v;
  }

  function montarCasa() {
    var c = casa, t = CASAS[c].tipo, itens = dadosCasa(c).itens;
    try { localStorage.setItem('monitorNH.casa', c); } catch (e) { /* ignora */ }
    Array.prototype.forEach.call(document.querySelectorAll('.casas a'), function (a) { a.classList.toggle('ativa', a.dataset.casa === c); });
    Object.keys(CASAS).forEach(function (k) {
      var its = dadosCasa(k).itens, n = CASAS[k].tipo === 'norma' ? its.length : its.filter(function (i) { return i.emTramitacao; }).length;
      $('nCasa-' + k).textContent = '(' + n.toLocaleString('pt-BR') + ')';
    });
    $('abas').innerHTML = ABAS[t].map(function (a) { return '<button role="tab" data-aba="' + a[0] + '">' + a[1] + (a[0] === 'seguidos' ? ' <span class="n-aba" id="nSeg"></span>' : '') + '</button>'; }).join('');
    Array.prototype.forEach.call($('abas').querySelectorAll('button'), function (b) { b.onclick = function () { mudarAba(b.dataset.aba); }; });
    opcoes($('fEscopo'), ESCOPOS[t]);
    opcoes($('fAlteracao'), ALTS[t]);
    opcoes($('fOrdem'), ORDENS[t]);
    var esp = {};
    itens.forEach(function (i) { var e = especie(c, i); if (e) esp[e] = (esp[e] || 0) + 1; });
    opcoes($('fTipo'), [['', 'Todas']].concat(Object.keys(esp).sort().map(function (e) { return [e, e + ' (' + esp[e] + ')']; })));
    $('rotTipo').textContent = t === 'norma' ? 'Tipo de norma' : 'Espécie';
    var temas = {};
    itens.forEach(function (i) { (i.temas || []).forEach(function (x) { temas[x] = 1; }); });
    opcoes($('fTema'), [['', 'Todos']].concat(Object.keys(temas).sort().map(function (x) { return [x, x]; })));
    $('lblTema').hidden = t === 'fed';
    var vig = {};
    if (t === 'norma') itens.forEach(function (i) { if (i.status) vig[i.status] = (vig[i.status] || 0) + 1; });
    opcoes($('fVigencia'), [['', 'Todas']].concat(Object.keys(vig).sort().map(function (x) { return [x, x + ' (' + vig[x] + ')']; })));
    $('lblVigencia').hidden = t !== 'norma';
    $('lblIntegral').hidden = !CASAS[c].integral;
    $('escopoIntegral').textContent = CASAS[c].escopoIntegral || '';
    $('fIntegral').checked = false;
    $('statusTexto').textContent = '';
    $('optDocsPgm').hidden = t !== 'proj';
    $('fonteDados').innerHTML = CASAS[c].fonte;
    atualizarNSeg();
    mudarAba(aba && ABAS[t].some(function (a) { return a[0] === aba; }) ? aba : 'alteracoes');
  }

  function atualizarAnos() {
    var c = casa, t = CASAS[c].tipo, mostrar = t === 'norma' || aba === 'aprovados' || aba === 'arquivados' || aba === 'encerradas';
    $('lblAno').hidden = !mostrar;
    if (!mostrar) { $('fAno').value = ''; return; }
    var anos = {};
    dadosCasa(c).itens.forEach(function (i) { if (noConjunto(c, i, aba === 'alteracoes' || aba === 'pgm' ? 'tudo' : aba)) { var a = anoRef(c, i); if (a) anos[a] = 1; } });
    opcoes($('fAno'), [['', 'Todos']].concat(Object.keys(anos).sort().reverse().map(function (a) { return [a, a]; })), true);
    $('lblAno').firstChild.textContent = t === 'norma' ? 'Ano da norma' : t === 'proj' ? 'Ano do desfecho' : 'Ano';
  }

  function mudarAba(a) {
    aba = a;
    limite = 50;
    Array.prototype.forEach.call($('abas').querySelectorAll('button'), function (b) { b.classList.toggle('ativa', b.dataset.aba === a); });
    // a pesquisa sempre parte do conjunto da aba aberta, quando ele existe no "Pesquisar em"
    var t = CASAS[casa].tipo, map = { alteracoes: t === 'proj' ? 'todos' : 'tudo', pgm: t === 'proj' ? 'todos' : 'tudo' };
    var esco = map[a] || a;
    if (ESCOPOS[t].some(function (e) { return e[0] === esco; })) $('fEscopo').value = esco;
    consulta.escopo = $('fEscopo').value;
    if (a !== 'alteracoes') $('fAlteracao').value = $('fAlteracao').value; // mantém
    if ($('fOrdem').value === 'alteracao' && a !== 'alteracoes' && a !== 'seguidos') $('fOrdem').value = CASAS[casa].tipo === 'norma' ? 'data' : 'tramitacao';
    if (a === 'alteracoes' || a === 'seguidos') $('fOrdem').value = 'alteracao';
    if (a === 'pgm' && CASAS[casa].tipo !== 'fed') $('fOrdem').value = 'relevancia';
    atualizarAnos();
    contarKpis();
    render();
  }

  function limparFiltros(manterBusca) {
    ['fTipo', 'fRelev', 'fTema', 'fAno', 'fVigencia', 'fAlteracao'].forEach(function (id) { $(id).value = ''; });
    $('fPeriodo').value = '7';
    if (!manterBusca) { $('fBusca').value = ''; consulta.texto = ''; $('fIntegral').checked = false; }
  }

  function atualizarNSeg() { var n = SEG[casa].size; var e = $('nSeg'); if (e) e.textContent = n ? '(' + n + ')' : ''; }

  // ------------------------------------------------------------------ texto integral
  function carregarTextos(c, pronto) {
    if (textosCarregados[c] === true) return pronto();
    $('statusTexto').textContent = 'carregando textos…';
    if (textosCarregados[c]) return;
    textosCarregados[c] = 'carregando';
    var s = document.createElement('script');
    s.src = 'textos-' + c + '.js' + (D.geradoEm ? '?v=' + encodeURIComponent(D.geradoEm) : '');
    s.onload = function () { textosCarregados[c] = true; $('statusTexto').textContent = ''; if (c === casa) pronto(); };
    s.onerror = function () { textosCarregados[c] = false; $('statusTexto').textContent = 'não foi possível carregar os textos integrais'; };
    document.head.appendChild(s);
  }

  // ------------------------------------------------------------------ situação da atualização
  function diasUteisDesde(d) {
    if (!d) return 99;
    var a = new Date(d.slice(0, 10) + 'T12:00:00'), h = new Date(), n = 0;
    h.setHours(12, 0, 0, 0);
    while (a < h) { a.setDate(a.getDate() + 1); if (a.getDay() !== 0 && a.getDay() !== 6 && a <= h) n++; }
    return n;
  }
  function montarStatus() {
    var ex = D.execucoes || [], ult = ex[ex.length - 1] || {};
    var atraso = diasUteisDesde(D.ultimaColeta);
    var cls = 'ok', txt = 'Atualizado';
    if (atraso > 1) { cls = 'erro'; txt = atraso + ' dias úteis sem coleta'; }
    else if (ult.falhas && ult.falhas.length) { cls = 'aviso'; txt = 'Última coleta incompleta'; }
    var b = $('btnStatus');
    b.className = 'pill-status ' + cls;
    b.textContent = '● ' + txt;
    $('infoColeta').textContent = 'Última coleta: ' + (D.ultimaColeta ? br(D.ultimaColeta.slice(0, 10)) + ' ' + D.ultimaColeta.slice(11) : '—');
    var linhas = ex.slice().reverse().map(function (e) {
      return '<tr><td>' + esc(e.inicio) + '</td><td>' + esc(e.tipo) + '</td><td>' + (e.eventos == null ? '' : e.eventos) + '</td><td>' + (e.textosPendentes || 0) + '</td><td>' + (e.falhas && e.falhas.length ? '<span style="color:#b3261e">' + esc(e.falhas.slice(0, 3).join(' | ')) + (e.falhas.length > 3 ? ' …' : '') + '</span>' : 'ok') + '</td></tr>';
    }).join('');
    $('statusCorpo').innerHTML = '<p>Última coleta completa: <b>' + esc(D.ultimaColeta || '—') + '</b> · painel gerado em ' + esc(D.geradoEm || '—') + ' · monitoramento desde ' + br(D.inicioMonitoramento) + '.</p>' +
      (ult.textosPendentes ? '<p>Textos integrais ainda não lidos: <b>' + ult.textosPendentes + '</b> (serão lidos nas próximas coletas).</p>' : '') +
      '<table class="tab-exec"><tr><th>Execução</th><th>Tipo</th><th>Alterações</th><th>Textos pendentes</th><th>Resultado</th></tr>' + linhas + '</table>';
  }

  // ------------------------------------------------------------------ exportação
  function linhasExport() {
    var c = casa, t = CASAS[c].tipo, ini = inicioPeriodo();
    return ultimo.lista.map(function (x) {
      var it = x.it, ev = x.evs.map(function (e) { return br(e.data) + ' ' + (EVT[e.tipo] || e.tipo) + ': ' + e.desc; }).join('\n');
      var rel = nivelDe(it) === 'nenhuma' ? '' : NOME_NIVEL[nivelDe(it)] + ' – ' + (it.relev.motivos || []).join('; ');
      if (t === 'proj') return { 'Matéria': rotulo(c, it), 'Espécie': it.tipoDesc, 'Ementa': it.ementa, 'Autoria': it.autores, 'Apresentação': br(it.apresentacao), 'Situação': situacaoTexto(c, it), 'Localização': it.localizacao || '', 'Última tramitação': br(it.ultTram), 'Relevância PGM': rel, 'Temas': (it.temas || []).join(', '), 'Alterações no período': ev, 'Link': it.url };
      if (t === 'norma') return { 'Norma': it.titulo, 'Tipo': it.tipo, 'Ementa': it.ementa, 'Data': br(it.data), 'Publicada no portal': br(it.publicado), 'Situação': it.status, 'Relevância PGM': rel, 'Temas': (it.temas || []).join(', '), 'Alterações no período': ev, 'Origem': it.origem ? it.origem.t : '', 'Link': it.u };
      var ua = it.ultAndamento || {};
      return { 'Proposição': rotulo(c, it), 'Ementa': it.ementa, 'Autoria': it.autores, 'Apresentação': br(it.apresentacao), 'Situação': it.situacao, 'Último andamento': (ua.d ? br(ua.d) + ' – ' : '') + (ua.desc || ''), 'Relevância PGM': rel, 'Nota': it.nota || '', 'Alterações no período': ev, 'Link': it.url };
    });
    // ini é usado apenas para manter a assinatura simétrica com o painel
  }
  function tituloExport() {
    var a = (ABAS[CASAS[casa].tipo].filter(function (x) { return x[0] === aba; })[0] || ['', ''])[1].replace('★ ', '');
    return CASAS[casa].nome + ' – ' + a + (consulta.texto ? ' – pesquisa: ' + consulta.texto : '');
  }

  // ------------------------------------------------------------------ eventos da página
  Array.prototype.forEach.call(document.querySelectorAll('.casas a'), function (a) {
    a.onclick = function (ev) {
      ev.preventDefault();
      casa = a.dataset.casa;
      params.set('casa', casa);
      history.replaceState(null, '', '?' + params);
      limparFiltros();
      montarCasa();
    };
  });
  $('formBusca').onsubmit = function (ev) {
    ev.preventDefault();
    consulta.texto = $('fBusca').value.trim();
    consulta.escopo = $('fEscopo').value;
    limite = 50;
    if ($('fIntegral').checked && consulta.texto) carregarTextos(casa, render); else render();
  };
  $('fIntegral').onchange = function () { if (this.checked) carregarTextos(casa, function () { if (consulta.texto) render(); }); else if (consulta.texto) render(); };
  ['fPeriodo', 'fAlteracao', 'fTipo', 'fRelev', 'fTema', 'fOrdem', 'fAno', 'fVigencia'].forEach(function (id) {
    $(id).onchange = function () { limite = 50; if (id === 'fPeriodo') contarKpis(); render(); };
  });
  $('fEscopo').onchange = function () { consulta.escopo = this.value; if (consulta.texto) render(); };
  $('btnLimpar').onclick = function () { limparFiltros(); mudarAba(aba); };
  $('btnMais').onclick = function () { limite += 50; render(); };
  $('lista').addEventListener('click', function (ev) {
    var b = ev.target.closest('.estrela');
    if (!b) return;
    var id = b.dataset.seg, s = SEG[casa];
    if (s.has(id)) s.delete(id); else s.add(id);
    gravarSeg(casa, Array.from(s));
    atualizarNSeg();
    if (aba === 'seguidos') render(); else { b.classList.toggle('on', s.has(id)); b.textContent = s.has(id) ? '★' : '☆'; }
    contarKpis();
  });
  $('btnLinkSeg').onclick = function () {
    var partes = Object.keys(SEG).filter(function (c) { return SEG[c].size; }).map(function (c) { return c + ':' + Array.from(SEG[c]).join(','); });
    var url = location.origin + location.pathname + '?casa=' + casa + '&seg=' + encodeURIComponent(partes.join('|'));
    var ok = function () { alert('Link copiado. Abra-o em outro computador ou salve-o nos favoritos.'); };
    if (navigator.clipboard) navigator.clipboard.writeText(url).then(ok, function () { prompt('Copie o link:', url); });
    else prompt('Copie o link:', url);
  };
  $('btnExpSeg').onclick = function () {
    var obj = {};
    Object.keys(SEG).forEach(function (c) { obj[c] = Array.from(SEG[c]); });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([JSON.stringify(obj, null, 1)], { type: 'application/json' }));
    a.download = 'monitor-pgm-nh-acompanhando.json';
    a.click();
  };
  $('btnImpSeg').onclick = function () { $('arqSeg').click(); };
  $('arqSeg').onchange = function () {
    var f = this.files[0];
    if (!f) return;
    f.text().then(function (t) {
      var obj = JSON.parse(t), n = 0;
      Object.keys(obj).forEach(function (c) { if (SEG[c]) { obj[c].forEach(function (id) { if (!SEG[c].has(id)) { SEG[c].add(id); n++; } }); gravarSeg(c, Array.from(SEG[c])); } });
      alert(n + ' item(ns) acrescentado(s) à lista.');
      atualizarNSeg(); contarKpis(); render();
    }).catch(function () { alert('Arquivo inválido.'); });
    this.value = '';
  };
  $('btnExcel').onclick = function () { window.Exportar.excel(linhasExport(), tituloExport(), 'monitor-pgm-nh-' + casa + '-' + hojeISO() + '.xlsx'); };
  $('btnWord').onclick = function () {
    window.Exportar.word(linhasExport(), tituloExport(), 'Gerado em ' + new Date().toLocaleString('pt-BR') + ' · última coleta ' + (D.ultimaColeta || '—') + ' · ' + ultimo.lista.length + ' item(ns)', 'monitor-pgm-nh-' + casa + '-' + hojeISO() + '.docx');
  };
  $('btnStatus').onclick = function () { $('dlgStatus').showModal(); };
  $('btnAjuda').onclick = function () { $('dlgAjuda').showModal(); };

  if (!window.DADOS) {
    $('lista').innerHTML = '<div class="vazio">Os dados ainda não foram gerados. Rode a coleta (Atualizar-agora.bat ou python coletor/coletor.py).</div>';
    return;
  }
  montarStatus();
  montarCasa();
})();
