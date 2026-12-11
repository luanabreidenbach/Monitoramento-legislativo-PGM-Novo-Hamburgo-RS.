"""Proposições federais que possam ter relação com a PGM (Câmara dos Deputados e Senado Federal).

Câmara dos Deputados (dadosabertos.camara.leg.br/api/v2):
  - varredura das ementas de todas as proposições das espécies configuradas que tiveram
    movimentação desde a última coleta (na primeira coleta: últimos `varredura_inicial_dias` dias);
  - buscas por palavras-chave (ementa e indexação) desde `busca_desde`;
  - a lista `acompanhar`.
  Só entram as que atendem às regras (ou estão na lista). Para essas, lê situação, autores e tramitação.
Senado Federal (legis.senado.leg.br/dadosabertos):
  - lista completa das proposições em tramitação de cada espécie, filtrada pelas regras
    (ementa + indexação), e a lista `acompanhar`.
"""
import json
import re
import urllib.parse
from datetime import date, timedelta

from comum import http, norm, paralelo

CD = 'https://dadosabertos.camara.leg.br/api/v2'
SF = 'https://legis.senado.leg.br/dadosabertos'


def _json(url):
    return json.loads(http(url, cabecalhos={'Accept': 'application/json'}, timeout=180, pausa=0.1))


# ----------------------------------------------------------------------------- Câmara dos Deputados

def _cd_paginas(params):
    q = dict(params)
    q.setdefault('itens', 100)
    q.setdefault('ordem', 'ASC')
    q.setdefault('ordenarPor', 'id')
    pagina, res = 1, []
    while True:
        q['pagina'] = pagina
        d = _json(f'{CD}/proposicoes?' + urllib.parse.urlencode(q))
        res.extend(d.get('dados') or [])
        if not any(l.get('rel') == 'next' for l in d.get('links') or []):
            break
        pagina += 1
    return res


def cd_movimentadas(tipos, inicio, fim):
    """Proposições com movimentação entre inicio e fim (janelas de 10 dias lidas em paralelo)."""
    janelas = []
    a = date.fromisoformat(inicio)
    f = date.fromisoformat(fim)
    while a <= f:
        b = min(f, a + timedelta(days=9))
        janelas.append((a.isoformat(), b.isoformat()))
        a = b + timedelta(days=1)
    res = {}
    for jan, itens, erro in paralelo(lambda j: _cd_paginas({'siglaTipo': ','.join(tipos), 'dataInicio': j[0],
                                                            'dataFim': j[1]}), janelas, 4):
        if erro:
            raise erro
        for p in itens:
            res[str(p['id'])] = p
    return res


def cd_busca(tipos, termo, desde):
    return {str(p['id']): p for p in _cd_paginas({'siglaTipo': ','.join(tipos), 'keywords': termo,
                                                  'dataApresentacaoInicio': desde})}


def cd_localizar(sigla, numero, ano):
    d = _json(f'{CD}/proposicoes?' + urllib.parse.urlencode({'siglaTipo': sigla, 'numero': numero, 'ano': ano}))
    return d['dados'][0] if d.get('dados') else None


def cd_detalhe(pid):
    d = _json(f'{CD}/proposicoes/{pid}')['dados']
    st = d.get('statusProposicao') or {}
    try:
        autores = ', '.join(a['nome'] for a in _json(f'{CD}/proposicoes/{pid}/autores')['dados'][:6])
    except Exception:
        autores = ''
    situacao = st.get('descricaoSituacao') or ''
    encerrada = any(x in norm(situacao) for x in ('ARQUIVADA', 'TRANSFORMADO EM NORMA', 'TRANSFORMADA EM NORMA',
                                                     'RETIRADO PELO AUTOR', 'PERDEU A EFICACIA', 'VETADO TOTALMENTE',
                                                     'REJEITAD', 'PREJUDICAD', 'ENVIADA AO ARQUIVO'))
    return {
        'id': 'cd-' + str(pid), 'casa': 'cd', 'sigla': d['siglaTipo'], 'numero': d['numero'], 'ano': d['ano'],
        'ementa': d.get('ementa') or '', 'indexacao': (d.get('keywords') or '') + ' ' + (d.get('ementaDetalhada') or ''),
        'apresentacao': (d.get('dataApresentacao') or '')[:10], 'autores': autores,
        'situacao': situacao, 'orgao': st.get('siglaOrgao') or '',
        'ultAndamento': {'d': (st.get('dataHora') or '')[:10],
                         'desc': ' – '.join(x for x in (st.get('descricaoTramitacao'), st.get('despacho')) if x)},
        'seq': st.get('sequencia'),
        'emTramitacao': not encerrada,
        'url': f'https://www.camara.leg.br/proposicoesWeb/fichadetramitacao?idProposicao={pid}',
        'inteiroTeor': d.get('urlInteiroTeor') or '',
    }


def cd_tramitacoes(pid, limite=40):
    t = _json(f'{CD}/proposicoes/{str(pid).replace("cd-", "")}/tramitacoes')['dados']
    t.sort(key=lambda x: (x.get('dataHora') or '', x.get('sequencia') or 0), reverse=True)
    return [{'id': str(x.get('sequencia')), 'd': (x.get('dataHora') or '')[:10], 'orgao': x.get('siglaOrgao') or '',
             'desc': ' – '.join(y for y in (x.get('descricaoTramitacao'), x.get('despacho')) if y),
             'u': x.get('url') or ''} for x in t[:limite]]


# ----------------------------------------------------------------------------- Senado Federal

def sf_tramitando(sigla):
    return _json(f'{SF}/processo?' + urllib.parse.urlencode({'sigla': sigla, 'tramitando': 'S'}))


def sf_localizar(sigla, numero, ano):
    r = _json(f'{SF}/processo?' + urllib.parse.urlencode({'sigla': sigla, 'numero': numero, 'ano': ano}))
    return r[0] if r else None


def sf_registro(p):
    """Converte um item da lista do Senado no registro do painel."""
    ident = p.get('identificacao') or ''
    m = re.match(r'\s*(\S+)\s+(\d+)/(\d{4})', ident)
    sigla, numero, ano = (m.group(1), int(m.group(2)), int(m.group(3))) if m else (ident.split(' ')[0], 0, 0)
    return {
        'id': 'sf-' + str(p['id']), 'casa': 'sf', 'sigla': sigla, 'numero': numero, 'ano': ano,
        'identificacao': ident,
        'ementa': p.get('ementa') or '', 'indexacao': '',
        'apresentacao': (p.get('dataApresentacao') or '')[:10], 'autores': p.get('autoria') or '',
        'situacao': p.get('situacaoAtual') or '',
        'ultAndamento': {'d': (p.get('dataSituacaoAtual') or '')[:10], 'desc': p.get('situacaoAtual') or ''},
        'atualizado': p.get('dataUltimaAtualizacao') or '',
        'emTramitacao': (p.get('tramitando') or '') == 'Sim',
        'url': f'https://www25.senado.leg.br/web/atividade/materias/-/materia/{p.get("codigoMateria")}',
        'inteiroTeor': p.get('urlDocumento') or '',
    }


def sf_detalhe(pid):
    d = _json(f'{SF}/processo/{str(pid).replace("sf-", "")}')
    doc = d.get('documento') or {}
    return {
        'indexacao': (doc.get('indexacao') or '').strip(),
        'autores': doc.get('resumoAutoria') or '',
        'situacao': d.get('situacaoAtual') or '',
        'dataSituacao': d.get('dataSituacaoAtual') or '',
        'emTramitacao': (d.get('tramitando') or '') == 'Sim',
        'normaGerada': ((d.get('normaGerada') or {}).get('descricao') or ''),
    }
