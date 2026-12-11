"""Monitor Legislativo – Procuradoria-Geral do Município de Novo Hamburgo.

Uso:
  python coletor/coletor.py                    coleta completa (Câmara de NH, CESPRO e federal)
  python coletor/coletor.py --so-reclassificar reaplica regras e remonta o painel, sem acessar a internet
  opções: --sem-camara --sem-cespro --sem-federal --limite-textos N
"""
import argparse
import os
import re
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cespro  # noqa: E402
import federal  # noqa: E402
import sapl  # noqa: E402
import textos  # noqa: E402
from comum import (CONFIG, DADOS, PAINEL, agora, contadores, dias_atras, gravar_json, hoje,  # noqa: E402
                   ler_json, log, norm, paralelo)
from regras import Regras  # noqa: E402

ARQ_ESTADO = os.path.join(DADOS, 'estado.json')

# documentos cujo texto integral é lido (pareceres e ofícios não)
TIPOS_COM_TEXTO = {'Projeto', 'Emenda / Subemenda', 'Substitutivo', 'Veto', 'Redação final', 'Mensagem do Executivo',
                   'Autógrafo'}


class Orcamento:
    """Limite de textos integrais extraídos por execução."""

    def __init__(self, n):
        self.n = n
        self.pendentes = 0

    def pode(self):
        if self.n > 0:
            self.n -= 1
            return True
        self.pendentes += 1
        return False


def novo_estado():
    return {'versao': 1, 'inicioMonitoramento': '', 'ultimaColeta': '', 'execucoes': [],
            'camara': {'materias': {}}, 'cespro': {'normas': {}},
            'federal': {'props': {}, 'cdVarreduraAte': ''}, 'eventos': []}


def evento(estado, casa, tipo, iid, desc, data=None, hist=False):
    e = {'casa': casa, 'tipo': tipo, 'id': iid, 'data': data or hoje(), 'desc': desc, 'coleta': hoje()}
    if hist:
        e['hist'] = True
    estado['eventos'].append(e)


# ============================================================================ Câmara Municipal (SAPL)

def classificar_doc(d):
    """Classifica um documento acessório do SAPL."""
    t, tipo, autor = norm(d['t']), norm(d.get('tipoSapl')), norm(d.get('autor'))
    if 'OFICIO' in tipo:
        return 'Ofício'
    if 'PROCURADORIA' in autor or 'PROGER' in t or ('JURIDIC' in t and 'PARECER' in t):
        return 'Parecer jurídico (Procuradoria da Câmara)'
    if 'PARECER' in tipo or t.startswith('PARECER'):
        sig = re.match(r'(CO[A-Z]{2,6})\b', autor)
        if sig:
            return 'Parecer de comissão – ' + sig.group(1)
        return 'Parecer – ' + d['autor'].strip() if d.get('autor') else 'Parecer'
    if 'VETO' in t or 'VETO' in tipo:
        return 'Veto'
    if 'SUBSTITUTIVO' in t:
        return 'Substitutivo'
    if 'EMENDA' in t or 'EMENDA' in tipo:
        return 'Emenda / Subemenda'
    if 'REDACAO FINAL' in t or 'REDACAO FINAL' in tipo:
        return 'Redação final'
    if 'AUTOGRAFO' in t or 'AUTOGRAFO' in tipo:
        return 'Autógrafo'
    if 'MENSAGEM' in t or 'MENSAGEM' in tipo:
        return 'Mensagem do Executivo'
    if 'OFICIO' in tipo or t.startswith('OF'):
        return 'Ofício'
    if 'PRONUNCIAMENTO' in tipo:
        return 'Pronunciamento'
    return d.get('tipoSapl') or 'Documento'


def categoria_evento(tipo_doc):
    if tipo_doc.startswith('Parecer jurídico'):
        return 'doc_previo'
    if tipo_doc.startswith('Parecer'):
        return 'doc_comissao'
    if tipo_doc in ('Emenda / Subemenda', 'Substitutivo'):
        return 'doc_emenda'
    if tipo_doc == 'Veto':
        return 'doc_veto'
    return 'doc'


def desfecho(m):
    """Situação final de uma matéria que saiu de tramitação."""
    st, res = norm(m.get('status')), norm(m.get('resultado'))
    if m.get('norma'):
        return 'aprovado', 'Aprovado – ' + m['norma']['t']
    if re.search(r'SANCIONAD|PROMULGAD|AUTOGRAFO', st) or res.startswith('APROVAD'):
        return 'aprovado', 'Aprovado' + (' – ' + m['status'] if m.get('status') else '')
    return 'arquivado', (m.get('status') or m.get('resultado') or 'Encerrado')


def assinatura(m):
    return '|'.join([m.get('ultTram') or '', m.get('status') or '', m.get('resultado') or '', str(m.get('nDocs')),
                     ','.join(m.get('anexadas') or []), str(len(m.get('vot') or [])), str(bool(m.get('norma'))),
                     str(m.get('emTramitacao'))])


def coletar_camara(estado, cfg, primeira):
    log('Câmara Municipal de Novo Hamburgo (SAPL)…')
    scfg = dict(cfg['sapl'])
    scfg['ano_inicio'] = cfg['ano_inicio']
    scfg['ano_atual'] = agora().year
    lista = sapl.coletar(scfg)
    acess = {str(c) for c in scfg['acessorios']}
    antigos = estado['camara']['materias']
    principais = {i: m for i, m in lista.items() if m['tipoCod'] not in acess}
    pai = {}
    for i, m in principais.items():
        for a in m['anexadas']:
            pai[a] = i
    # acessórios sem principal conhecido entram como itens próprios
    for i, m in lista.items():
        if m['tipoCod'] in acess and i not in pai:
            principais[i] = m
    log(f'  {len(principais)} matérias principais, {len(lista) - len(principais)} anexadas')

    def ler_detalhe(i):
        return (sapl.documentos(i) if principais[i]['nDocs'] else []), sapl.tramitacoes(i)
    pend = [i for i, m in principais.items()
            if not antigos.get(i) or antigos[i].get('_assin') != assinatura(m) or not antigos[i].get('_detalhado')]
    log(f'  lendo documentos e tramitação de {len(pend)} matérias…')
    detalhes = {i: (d, e) for i, d, e in paralelo(ler_detalhe, pend, 4)}
    novos = {}
    for i, m in principais.items():
        ant = antigos.get(i)
        precisa = i in detalhes
        r = dict(ant or {})
        r.update({k: v for k, v in m.items() if k not in ('anexadas',)})
        r['_assin'] = assinatura(m)
        r['primeiroVisto'] = (ant or {}).get('primeiroVisto') or hoje()
        r['anexadas'] = [{'id': a, 'sigla': lista[a]['sigla'], 'tipoDesc': lista[a]['tipoDesc'], 'numero': lista[a]['numero'], 'ano': lista[a]['ano'],
                          'ementa': lista[a]['ementa'], 'autores': lista[a]['autores'],
                          'data': lista[a]['apresentacao'], 'u': lista[a]['textoOriginal'] or lista[a]['url'],
                          'pagina': lista[a]['url']}
                         for a in m['anexadas'] if a in lista]
        if precisa:
            res, e = detalhes[i]
            if not e:
                docs, tram = res
                r['_detalhado'] = True
            else:
                log(f'  falha ao ler {m["sigla"]} {m["numero"]}/{m["ano"]}: {e}')
                docs = None
                tram = (ant or {}).get('tram') or []
                estado['_falhas'].append(f'SAPL {m["sigla"]} {m["numero"]}/{m["ano"]}: {e}')
            r['tram'] = tram
            r['_docsSapl'] = docs if docs is not None else (ant or {}).get('_docsSapl') or []
        montar_docs_materia(r, ant)
        if not primeira:
            eventos_materia(estado, r, ant)
        elif r.get('tram'):
            for t in r['tram']:
                if t['d'] >= dias_atras(30):
                    evento(estado, 'cmnh', 'nova_tramitacao', i, f"{t['de']} → {t['para']} – {t['status']}",
                           data=t['d'], hist=True)
        for d in r['docs']:
            d.pop('_novo', None)
        novos[i] = r

    # matérias que já não aparecem nas pesquisas (ex.: anexadas a outra matéria depois)
    for i, ant in antigos.items():
        if i not in novos:
            ant = dict(ant)
            ant['oculto'] = True
            novos[i] = ant
    estado['camara']['materias'] = novos
    log(f'  ok – {sum(1 for r in novos.values() if r.get("emTramitacao"))} em tramitação')


def montar_docs_materia(r, ant):
    """Lista única de documentos: texto original, matérias anexadas (emendas, substitutivos, vetos) e
    documentos acessórios. Preserva a data em que cada documento foi visto pela primeira vez."""
    vistos = {d['id']: d for d in (ant or {}).get('docs') or []}
    docs = []
    if r.get('textoOriginal'):
        docs.append({'id': 'orig', 't': 'Texto original', 'tipo': 'Projeto', 'data': r.get('apresentacao') or '',
                     'u': r['textoOriginal']})
    for a in r.get('anexadas') or []:
        td = norm(a.get('tipoDesc') or a['sigla'])
        tipo = 'Veto' if 'VETO' in td else 'Substitutivo' if 'SUBSTITUTIVO' in td else 'Emenda / Subemenda' if 'EMENDA' in td else (a.get('tipoDesc') or a['sigla'])
        nome = a.get('tipoDesc') or a['sigla']
        docs.append({'id': 'm' + a['id'], 't': f"{nome} nº {a['numero']}/{a['ano']}" + (f" – {a['autores']}" if a['autores'] else ''),
                     'tipo': tipo, 'data': a['data'], 'u': a['u'], 'pagina': a['pagina'], 'ementa': a['ementa']})
    for d in r.get('_docsSapl') or []:
        docs.append({'id': d['id'], 't': d['t'], 'tipo': classificar_doc(d), 'data': d['data'], 'autor': d['autor'],
                      'u': d['u']})
    for d in docs:
        a = vistos.get(d['id'])
        d['visto'] = a.get('visto', '') if a else ('' if not ant else hoje())
        if ant and not a:
            d['_novo'] = True  # visto pela primeira vez nesta coleta
        if a and a.get('txt') and a.get('u') == d['u']:
            d['txt'] = a['txt']
    r['docs'] = docs


def eventos_materia(estado, r, ant):
    i, nome = r['id'], f"{r['sigla']} {r['numero']}/{r['ano']}"
    if not ant or ant.get('oculto'):
        evento(estado, 'cmnh', 'novo_processo', i, r.get('ementa') or nome, data=r.get('apresentacao') or None)
        return
    for d in r['docs']:
        if d.pop('_novo', False):
            evento(estado, 'cmnh', categoria_evento(d['tipo']), i, f"{d['tipo']}: {d['t']}", data=d.get('data') or None)
    vistos = {t['id'] for t in ant.get('tram') or []}
    for t in r.get('tram') or []:
        if t['id'] not in vistos:
            evento(estado, 'cmnh', 'nova_tramitacao', i, f"{t['de']} → {t['para']} – {t['status']}", data=t['d'] or None)
    if (ant.get('status') or '') != (r.get('status') or '') and r.get('status'):
        evento(estado, 'cmnh', 'mudanca_situacao', i, f"{ant.get('status') or '—'} → {r['status']}")
    votos_ant = {v['d'] for v in ant.get('vot') or []}
    for v in r.get('vot') or []:
        if v['d'] not in votos_ant:
            evento(estado, 'cmnh', 'nova_votacao', i, f"Votação em {v['d'][8:10]}/{v['d'][5:7]}/{v['d'][:4]}"
                   + (f" – {r['resultado']}" if r.get('resultado') else ''), data=v['d'])
    if r.get('norma') and not ant.get('norma'):
        evento(estado, 'cmnh', 'norma_gerada', i, 'Norma vinculada: ' + r['norma']['t'])
    if ant.get('emTramitacao') and not r.get('emTramitacao'):
        evento(estado, 'cmnh', 'saiu_tramitacao', i, desfecho(r)[1])


def textos_camara(estado, orc):
    """Extrai (uma única vez) o texto integral dos projetos, emendas, vetos etc. – até o limite por coleta."""
    pend = []
    for r in estado['camara']['materias'].values():
        for d in r.get('docs') or []:
            if d['tipo'] in TIPOS_COM_TEXTO and d.get('u') and d.get('txt') not in ('ok', 'vazio'):
                if textos.ler('cmnh', d['u']) is not None or orc.pode():
                    pend.append(d)
    if pend:
        log(f'Textos integrais: {len(pend)} documentos da Câmara…')
    for d, res, e in paralelo(lambda d: textos.obter('cmnh', d['u'])[0], pend, 4):
        d['txt'] = res if not e else 'falha'


# ============================================================================ CESPRO

def coletar_cespro(estado, cfg, primeira, orc_detalhes=2500):
    log('Legislação de Novo Hamburgo (CESPRO)…')
    anos = list(range(cfg['ano_inicio'], agora().year + 1))
    lista = cespro.coletar(cfg['cespro'], anos)
    antigas = estado['cespro']['normas']
    mun = cfg['cespro']['municipio']
    pend = [i for i, n in lista.items() if not (antigas.get(i) or {}).get('_detalhado')][:orc_detalhes]
    if pend:
        log(f'  lendo {len(pend)} normas novas…')
    detalhes = {i: (d, e) for i, d, e in paralelo(lambda i: cespro.detalhe(mun, i), pend)}
    novas = {}
    for i, n in lista.items():
        ant = antigas.get(i)
        r = dict(ant or {})
        r.update(n)
        r['primeiroVisto'] = (ant or {}).get('primeiroVisto') or hoje()
        if i in detalhes:
            d, e = detalhes[i]
            if e:
                estado['_falhas'].append(f'CESPRO {n["titulo"]}: {e}')
            else:
                r['publicado'], r['pdf'], r['assuntos'] = d['publicado'], d['pdf'], d['assuntos']
                textos.gravar('cespro', r['u'], d['texto'])
                r['txt'] = 'ok' if d['texto'].strip() else 'vazio'
                r['_detalhado'] = True
        if ant:
            if (ant.get('status') or '') != r['status']:
                evento(estado, 'cespro', 'norma_status', i, f"{ant.get('status') or '—'} → {r['status']}")
        elif not primeira:
            evento(estado, 'cespro', 'nova_norma', i, r['titulo'] + ' – ' + r['ementa'])
        elif (r.get('publicado') or r.get('data') or '') >= dias_atras(30):
            evento(estado, 'cespro', 'nova_norma', i, r['titulo'] + ' – ' + r['ementa'],
                   data=r.get('publicado') or r.get('data'), hist=True)
        novas[i] = r
    for i, ant in antigas.items():
        if i not in novas:  # retirada do portal ou reclassificada em tipo excluído
            ant = dict(ant)
            ant['oculto'] = True
            novas[i] = ant
    estado['cespro']['normas'] = novas
    log(f'  ok – {len(lista)} normas desde {anos[0]}')


# ============================================================================ Federal

def coletar_federal(estado, primeira):
    log('Proposições federais (Câmara dos Deputados e Senado Federal)…')
    fcfg = ler_json(os.path.join(CONFIG, 'federal.json'), {})
    reg = Regras('federal.json')
    props = estado['federal']['props']
    acomp = {}
    for a in fcfg.get('acompanhar', []):
        acomp[(a['casa'], a['sigla'].upper(), int(a['numero']), int(a['ano']))] = a.get('nota', '')

    minimo = {'alta': 3, 'media': 2, 'baixa': 1}.get(fcfg.get('inclusao_minima', 'media'), 2)
    NV = {'alta': 3, 'media': 2, 'baixa': 1, 'nenhuma': 0}

    def relevante(texto):
        return NV[reg.classificar(texto)['nivel']] >= minimo

    # ---- Câmara dos Deputados
    inicio = estado['federal'].get('cdVarreduraAte') or dias_atras(fcfg.get('varredura_inicial_dias', 180))
    try:
        mov = federal.cd_movimentadas(fcfg['tipos_cd'], inicio, hoje())
        log(f'  Câmara dos Deputados: {len(mov)} proposições movimentadas desde {inicio}')
        cand = {i: p for i, p in mov.items() if relevante(p.get('ementa'))}
        for termo in fcfg.get('buscas_cd', []):
            for i, p in federal.cd_busca(fcfg['tipos_cd'], termo, fcfg['busca_desde']).items():
                if i not in cand and relevante(p.get('ementa')) and ('cd-' + i not in props or i in mov or primeira):
                    cand[i] = p
        for (casa, sig, num, ano), nota in acomp.items():
            if casa == 'cd':
                p = federal.cd_localizar(sig, num, ano)
                if p:
                    cand[str(p['id'])] = p
        # já monitoradas que se movimentaram
        for i in mov:
            if 'cd-' + i in props:
                cand[i] = mov[i]
        log(f'  Câmara dos Deputados: {len(cand)} para leitura detalhada')
        for i, det, e in paralelo(federal.cd_detalhe, list(cand), 4):
            if e:
                estado['_falhas'].append(f'Câmara dos Deputados {i}: {e}')
            else:
                processar_federal(estado, 'cd-' + i, det, reg, acomp, primeira, minimo)
        estado['federal']['cdVarreduraAte'] = hoje()
    except Exception as e:
        log('  falha na Câmara dos Deputados:', e)
        estado['_falhas'].append(f'Câmara dos Deputados: {e}')

    # ---- Senado Federal
    try:
        vistos = set()
        for sig in fcfg['tipos_sf']:
            lst = federal.sf_tramitando(sig)
            n = 0
            for p in lst:
                r = federal.sf_registro(p)
                vistos.add(r['id'])
                chave = ('sf', r['sigla'].upper(), r['numero'], r['ano'])
                ant = props.get(r['id'])
                if not (ant or relevante(r['ementa']) or chave in acomp):
                    continue
                if not ant or ant.get('atualizado') != r['atualizado']:
                    try:
                        r.update({k: v for k, v in federal.sf_detalhe(r['id']).items() if v not in ('', None)})
                    except Exception as e:
                        log('  detalhe do Senado indisponível:', r['id'], e)
                else:
                    r['indexacao'] = ant.get('indexacao', '')
                processar_federal(estado, r['id'], r, reg, acomp, primeira, minimo)
                n += 1
            log(f'  Senado {sig}: {len(lst)} em tramitação, {n} monitoradas')
        for (casa, sig, num, ano), nota in acomp.items():
            if casa == 'sf':
                p = federal.sf_localizar(sig, num, ano)
                if p and 'sf-' + str(p['id']) not in vistos:
                    r = federal.sf_registro(p)
                    vistos.add(r['id'])
                    processar_federal(estado, r['id'], r, reg, acomp, primeira, minimo)
        # saíram da lista de tramitação
        for pid, ant in list(props.items()):
            if ant['casa'] == 'sf' and ant.get('emTramitacao') and pid not in vistos:
                r = dict(ant)
                try:
                    r.update({k: v for k, v in federal.sf_detalhe(pid).items() if v not in ('', None)})
                except Exception:
                    pass
                r['emTramitacao'] = False
                processar_federal(estado, pid, r, reg, acomp, primeira, minimo)
    except Exception as e:
        log('  falha no Senado Federal:', e)
        estado['_falhas'].append(f'Senado Federal: {e}')
    log(f'  ok – {len(props)} proposições federais monitoradas')


def processar_federal(estado, pid, r, reg, acomp, primeira, minimo):
    props = estado['federal']['props']
    ant = props.get(pid)
    nota = acomp.get((r['casa'], r['sigla'].upper(), int(r['numero'] or 0), int(r['ano'] or 0)))
    rel = reg.classificar(' '.join([r.get('ementa') or '', r.get('indexacao') or '']))
    if rel['nivel'] == 'nenhuma' and nota is None and not ant:
        return
    r['relev'] = rel
    r['nota'] = nota or ''
    r['primeiroVisto'] = (ant or {}).get('primeiroVisto') or hoje()
    if r.get('dataSituacao'):
        r['ultAndamento'] = {'d': r['dataSituacao'][:10], 'desc': r.get('situacao') or ''}
        del r['dataSituacao']
    casa = r['casa']
    if r['casa'] == 'cd' and (not ant or ant.get('seq') != r.get('seq')):
        try:
            r['tram'] = federal.cd_tramitacoes(pid)
        except Exception:
            r['tram'] = (ant or {}).get('tram') or []
    elif ant:
        r['tram'] = ant.get('tram') or []
    if casa == 'sf':
        tr = r.get('tram') or []
        ua = r.get('ultAndamento') or {}
        if ua.get('d') and not any(t['d'] == ua['d'] and t['desc'] == ua['desc'] for t in tr):
            tr = [{'id': ua['d'] + ua['desc'][:20], 'd': ua['d'], 'desc': ua['desc']}] + tr
        r['tram'] = tr[:40]
    ua = r.get('ultAndamento') or {}
    if not ant:
        if not primeira:
            evento(estado, casa, 'novo_processo', pid, r.get('ementa') or '')
        elif ua.get('d', '') >= dias_atras(30):
            evento(estado, casa, 'nova_tramitacao', pid, ua.get('desc') or '', data=ua['d'], hist=True)
    else:
        aua = ant.get('ultAndamento') or {}
        if (aua.get('d'), aua.get('desc')) != (ua.get('d'), ua.get('desc')) and ua.get('d'):
            evento(estado, casa, 'nova_tramitacao', pid, ua.get('desc') or '', data=ua['d'])
        if (ant.get('situacao') or '') != (r.get('situacao') or '') and r.get('situacao'):
            evento(estado, casa, 'mudanca_situacao', pid, f"{ant.get('situacao') or '—'} → {r['situacao']}")
        if ant.get('emTramitacao') and not r.get('emTramitacao'):
            evento(estado, casa, 'saiu_tramitacao', pid, r.get('situacao') or 'Encerrada')
    props[pid] = r


# ============================================================================ Classificação

def classificar_tudo(estado, regras):
    for r in estado['camara']['materias'].values():
        partes = [r.get('ementa') or '', r.get('tipoDesc') or '']
        partes += [d['t'] for d in r.get('docs') or []]
        partes += [d.get('ementa') or '' for d in r.get('docs') or []]
        integrais = []
        for d in r.get('docs') or []:
            if d['tipo'] in TIPOS_COM_TEXTO and d.get('txt') == 'ok':
                t = textos.ler('cmnh', d['u'])
                if t:
                    integrais.append((d['t'], d['u'], t))
        r['relev'] = regras.classificar(' | '.join(partes), integrais)
        r['temas'] = regras.temas_de(r.get('ementa') or '')
        # documentos de interesse da PGM
        for d in r.get('docs') or []:
            rel = regras.classificar(d['t'] + ' | ' + (d.get('ementa') or ''))
            if rel['nivel'] != 'nenhuma':
                d['pgm'] = rel['nivel']
            else:
                d.pop('pgm', None)
        if r.get('emTramitacao'):
            r.pop('situacaoFinal', None)
            r.pop('desfecho', None)
        else:
            r['situacaoFinal'], r['desfecho'] = desfecho(r)
    for r in estado['cespro']['normas'].values():
        integrais = []
        if r.get('txt') == 'ok':
            t = textos.ler('cespro', r['u'])
            if t:
                integrais.append((r['titulo'], r['u'], t))
        texto = ' | '.join([r['titulo'], r.get('tipo') or '', r.get('ementa') or ''] + (r.get('assuntos') or []))
        r['relev'] = regras.classificar(texto, integrais)
        r['temas'] = regras.temas_de(r['titulo'] + ' ' + (r.get('ementa') or ''))
    reg_f = Regras('federal.json')
    for r in estado['federal']['props'].values():
        r['relev'] = reg_f.classificar(' '.join([r.get('ementa') or '', r.get('indexacao') or '']))


def vincular_normas(estado):
    """Liga matérias aprovadas às leis publicadas no CESPRO (e vice-versa) pelo número da lei."""
    por_num = {}
    for n in estado['cespro']['normas'].values():
        if re.search(r'LEI|EMENDA', norm(n.get('tipo'))) and n.get('numero'):
            por_num[(norm(n['tipo'])[:3], n['numero'].replace('.', ''))] = n
    for n in estado['cespro']['normas'].values():
        n.pop('origem', None)
    for m in estado['camara']['materias'].values():
        m.pop('cespro', None)
        if not m.get('norma'):
            continue
        t = norm(m['norma']['t'])
        mm = re.search(r'(LEI|EMENDA)[^0-9]*?([\d.]+)', t)
        if not mm:
            continue
        n = por_num.get(('LEI' if mm.group(1) == 'LEI' else 'EME', mm.group(2).replace('.', '')))
        if n:
            m['cespro'] = n['u']
            n['origem'] = {'id': m['id'], 't': f"{m['sigla']} {m['numero']}/{m['ano']}", 'u': m['url']}


# ============================================================================ Painel

def compacto(r, campos):
    return {k: r[k] for k in campos if r.get(k) not in (None, '', [], {})}


def gerar_painel(estado, cfg):
    hist_ini = dias_atras(cfg.get('historico_dias', 400))
    estado['eventos'] = [e for e in estado['eventos'] if e['coleta'] >= hist_ini]
    ev = {'cmnh': [], 'cespro': [], 'cd': [], 'sf': []}
    for e in estado['eventos']:
        ev[e['casa']].append({k: v for k, v in e.items() if k != 'casa'})

    camp_m = ['id', 'sigla', 'numero', 'ano', 'tipoDesc', 'ementa', 'apresentacao', 'autores', 'localizacao', 'status',
              'prazo', 'resultado', 'ultTram', 'ultimaAcao', 'vot', 'norma', 'url', 'emTramitacao', 'relev', 'temas',
              'situacaoFinal', 'desfecho', 'primeiroVisto', 'cespro']
    camara = []
    for r in estado['camara']['materias'].values():
        if r.get('oculto'):
            continue
        c = compacto(r, camp_m)
        c['docs'] = [compacto(d, ['id', 't', 'tipo', 'data', 'autor', 'u', 'pagina', 'visto', 'txt', 'pgm'])
                     for d in r.get('docs') or []]
        c['tram'] = [compacto(t, ['d', 'de', 'para', 'status']) for t in (r.get('tram') or [])[:30]]
        camara.append(c)
    normas = [compacto(r, ['id', 'titulo', 'tipo', 'numero', 'data', 'publicado', 'ementa', 'status', 'u', 'pdf',
                           'assuntos', 'relev', 'temas', 'primeiroVisto', 'origem', 'txt'])
              for r in estado['cespro']['normas'].values() if not r.get('oculto')]
    fed = {'cd': [], 'sf': []}
    for r in estado['federal']['props'].values():
        c = compacto(r, ['id', 'sigla', 'numero', 'ano', 'ementa', 'apresentacao', 'autores', 'situacao', 'orgao',
                         'ultAndamento', 'emTramitacao', 'url', 'inteiroTeor', 'relev', 'nota', 'primeiroVisto'])
        c['tram'] = [compacto(t, ['d', 'orgao', 'desc', 'u']) for t in (r.get('tram') or [])[:30]]
        fed[r['casa']].append(c)

    dados = {
        'geradoEm': agora().strftime('%Y-%m-%d %H:%M'),
        'ultimaColeta': estado.get('ultimaColeta'),
        'inicioMonitoramento': estado.get('inicioMonitoramento'),
        'anoInicio': cfg['ano_inicio'],
        'execucoes': estado['execucoes'][-15:],
        'casas': {
            'cmnh': {'itens': camara, 'eventos': ev['cmnh']},
            'cespro': {'itens': normas, 'eventos': ev['cespro']},
            'cd': {'itens': fed['cd'], 'eventos': ev['cd']},
            'sf': {'itens': fed['sf'], 'eventos': ev['sf']},
        },
    }
    escrever_js(os.path.join(PAINEL, 'dados.js'), 'DADOS', dados)

    # textos integrais para a busca (carregados pelo painel só quando a opção é marcada)
    tx_c = {}
    for r in estado['camara']['materias'].values():
        partes = []
        for d in r.get('docs') or []:
            if d.get('txt') == 'ok':
                t = textos.ler('cmnh', d['u'])
                if t:
                    partes.append(t[:150000])
        if partes:
            tx_c[r['id']] = norm(' '.join(partes))
    tx_n = {}
    for r in estado['cespro']['normas'].values():
        if r.get('txt') == 'ok':
            t = textos.ler('cespro', r['u'])
            if t:
                tx_n[r['id']] = norm(t[:150000])
    escrever_js(os.path.join(PAINEL, 'textos-cmnh.js'), 'TEXTOS_cmnh', tx_c)
    escrever_js(os.path.join(PAINEL, 'textos-cespro.js'), 'TEXTOS_cespro', tx_n)
    log(f'Painel gerado: {len(camara)} matérias, {len(normas)} normas, {len(fed["cd"])}+{len(fed["sf"])} federais')


def escrever_js(caminho, var, obj):
    import json
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'window.{var} = ')
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    os.replace(caminho + '.tmp', caminho)


# ============================================================================ Principal

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--so-reclassificar', action='store_true')
    ap.add_argument('--sem-camara', action='store_true')
    ap.add_argument('--sem-cespro', action='store_true')
    ap.add_argument('--sem-federal', action='store_true')
    ap.add_argument('--limite-textos', type=int)
    a = ap.parse_args()

    cfg = ler_json(os.path.join(CONFIG, 'config.json'))
    regras = Regras('regras-pgm.json')
    estado = ler_json(ARQ_ESTADO) or novo_estado()
    estado['_falhas'] = []
    inicio = agora()
    execucao = {'inicio': inicio.strftime('%Y-%m-%d %H:%M'), 'tipo': 'reclassificacao' if a.so_reclassificar else 'coleta'}

    if not a.so_reclassificar:
        partes = []
        if not a.sem_camara:
            partes.append(('camara', lambda p: coletar_camara(estado, cfg, p)))
        if not a.sem_cespro:
            partes.append(('cespro', lambda p: coletar_cespro(estado, cfg, p)))
        if not a.sem_federal:
            partes.append(('federal', lambda p: coletar_federal(estado, p)))
        for nome, fn in partes:
            # primeira coleta de cada fonte = linha de base (sem "alterações", só histórico recente)
            primeira = not estado.setdefault('_inicializadas', {}).get(nome)
            try:
                fn(primeira)
                estado['_inicializadas'][nome] = hoje()
                gravar_json(ARQ_ESTADO, {k: v for k, v in estado.items() if k != '_falhas'})  # salva o progresso
            except Exception as e:
                traceback.print_exc()
                estado['_falhas'].append(f'{nome}: {e}')
        orc = Orcamento(a.limite_textos if a.limite_textos is not None else cfg.get('textos_por_coleta', 400))
        textos_camara(estado, orc)
        execucao['textosPendentes'] = orc.pendentes
        estado['inicioMonitoramento'] = estado.get('inicioMonitoramento') or hoje()
        if not estado['_falhas']:
            estado['ultimaColeta'] = agora().strftime('%Y-%m-%d %H:%M')
        else:
            estado['ultimaColeta'] = estado.get('ultimaColeta') or ''
            estado['ultimaColetaParcial'] = agora().strftime('%Y-%m-%d %H:%M')

    classificar_tudo(estado, regras)
    vincular_normas(estado)
    execucao['fim'] = agora().strftime('%Y-%m-%d %H:%M')
    execucao['falhas'] = estado.pop('_falhas')
    execucao['acessos'] = contadores()['req']
    execucao['eventos'] = sum(1 for e in estado['eventos'] if e['coleta'] == hoje())
    estado['execucoes'] = (estado.get('execucoes') or [])[-59:] + [execucao]
    gravar_json(ARQ_ESTADO, estado)
    gerar_painel(estado, cfg)
    if execucao['falhas']:
        log('Concluído com falhas:', *execucao['falhas'][:10], sep='\n  ')
        # código 2 = coleta parcial (o painel foi gerado com o que foi possível ler)
        sys.exit(2)
    log('Concluído.')


if __name__ == '__main__':
    main()
