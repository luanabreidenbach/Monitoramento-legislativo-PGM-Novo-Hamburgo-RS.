"""Leitura do SAPL da Câmara Municipal de Novo Hamburgo (sapl.camaranh.rs.gov.br).

A API REST do SAPL está fechada ao público (HTTP 403); por isso são lidas as páginas públicas:
  /materia/pesquisar-materia   lista detalhada (50 por página) com situação, última tramitação,
                               votações, matérias anexadas, norma vinculada e texto original
  /materia/<id>/documentoacessorio   documentos acessórios (pareceres, ofícios…), 10 por página
  /materia/<id>/tramitacao           tramitações, 10 por página
"""
import re
import urllib.parse

from comum import absoluto, data_br, data_extenso, http, limpar, log

BASE = 'https://sapl.camaranh.rs.gov.br'


def _campo(b, rotulo):
    m = re.search(r'<strong>\s*' + rotulo + r'\s*:?\s*</strong>(.*?)(?:</br>|<br\s*/?>)', b, re.S)
    return limpar(m.group(1)) if m else ''


def _bloco_materia(b):
    m = re.match(r'(\d+)">([^<]+)</strong>', b)
    if not m:
        return None
    mid, titulo = m.group(1), limpar(m.group(2))
    # "PL 39/2026 - Projeto de Lei"
    mt = re.match(r'(\S+)\s+(\d+)/(\d{4})\s*-\s*(.*)', titulo)
    sigla, numero, ano, tipo_desc = (mt.groups() if mt else ('', '', '', titulo))
    em = re.search(r'<strong>Ementa:</strong>.*?<div[^>]*>(.*?)</div>', b, re.S)
    aut = re.search(r'<strong>Autor(?:es)?:</strong>(.*?)</br>\s*(?:<strong>|\s*</?\w)', b, re.S)
    autores = []
    if aut:
        autores = [limpar(x) for x in re.split(r'</br>|<br\s*/?>', aut.group(1)) if limpar(x)]
    vot = []
    mv = re.search(r'<strong>Data Votação:</strong>(.*?)</div>\s*</div>', b, re.S)
    if mv:
        for sess, d in re.findall(r'href="(/sessao/\d+/ordemdia)">([^<]+)</a>', mv.group(1)):
            vot.append({'d': data_extenso(d), 'u': BASE + sess})
    anex = []
    for am in re.finditer(r'<strong>Matéria Anexada: </strong>.*?<a href="/materia/(\d+)">\s*([^<]+?)\s*</a>', b, re.S):
        anex.append(am.group(1))
    to = re.search(r'<a href="([^"]+)">Texto Original</a>', b)
    nv = re.search(r'<strong>Norma Jurídica Vinculada: </strong>\s*<a href="(/norma/\d+)">\s*([^<]+?)\s*</a>', b, re.S)
    nd = re.search(r'<strong>Documentos Acessórios:</strong>\s*<a[^>]*>\s*(\d+)', b)
    return {
        'id': mid,
        'sigla': sigla, 'numero': int(numero) if numero else 0, 'ano': int(ano) if ano else 0,
        'tipoDesc': tipo_desc,
        'ementa': limpar(em.group(1)) if em else '',
        'apresentacao': data_extenso(_campo(b, 'Apresentação')),
        'autores': ', '.join(autores),
        'localizacao': _campo(b, 'Localização Atual'),
        'status': _campo(b, 'Status'),
        'prazo': data_br(_campo(b, r'Data Fim Prazo \(Tramitação\)')),
        'resultado': _campo(b, 'Resultado'),
        'ultTram': data_extenso(_campo(b, 'Data da última Tramitação')),
        'ultimaAcao': _campo(b, 'Última Ação'),
        'vot': vot,
        'anexadas': anex,
        'nDocs': int(nd.group(1)) if nd else 0,
        'textoOriginal': absoluto(BASE, to.group(1)) if to else '',
        'norma': {'t': limpar(nv.group(2)), 'u': BASE + nv.group(1)} if nv else None,
        'url': f'{BASE}/materia/{mid}',
    }


def listar(**filtros):
    """Todas as páginas de uma pesquisa de matérias. filtros: tipo, ano, em_tramitacao…"""
    q = {k: v for k, v in filtros.items() if v not in (None, '')}
    q['pesquisar'] = 'Pesquisar'
    res, pagina = [], 1
    while True:
        q['page'] = pagina
        h = http(f'{BASE}/materia/pesquisar-materia?' + urllib.parse.urlencode(q))
        blocos = re.split(r'<tr>\s*<td>\s*<strong><a href="/materia/', h)[1:]
        for b in blocos:
            m = _bloco_materia(b)
            if m:
                res.append(m)
        total = re.search(r'encontradas (\d+) matérias', h)
        if not blocos or (total and len(res) >= int(total.group(1))) or f'page={pagina + 1}&' not in h:
            break
        pagina += 1
    return res


def _paginas(caminho):
    """Lê todas as páginas (10 linhas cada) de uma tabela de matéria."""
    linhas, pagina = [], 1
    while True:
        h = http(f'{BASE}{caminho}?page={pagina}')
        corpo = h.split('<tbody>', 1)[1].split('</tbody>', 1)[0] if '<tbody>' in h else ''
        trs = re.findall(r'<tr>(.*?)</tr>', corpo, re.S)
        linhas.extend(trs)
        total = re.search(r'Total de [^:]+:\s*<strong>(\d+)', h)
        if not trs or (total and len(linhas) >= int(total.group(1))) or f'page={pagina + 1}' not in h:
            break
        pagina += 1
    return linhas


def documentos(mid):
    docs = []
    for tr in _paginas(f'/materia/{mid}/documentoacessorio'):
        tds = re.findall(r'<td>(.*?)</td>', tr, re.S)
        mdoc = re.search(r'/materia/documentoacessorio/(\d+)', tr)
        marq = re.search(r'href="(/materia/docacessorio/texto/\d+)"', tr)
        if not mdoc or len(tds) < 4:
            continue
        docs.append({
            'id': mdoc.group(1),
            't': limpar(tds[0]),
            'tipoSapl': limpar(tds[1]),
            'data': data_extenso(limpar(tds[2])),
            'autor': limpar(tds[3]),
            'u': BASE + marq.group(1) if marq else f'{BASE}/materia/documentoacessorio/{mdoc.group(1)}',
        })
    return docs


def tramitacoes(mid):
    res = []
    for tr in _paginas(f'/materia/{mid}/tramitacao'):
        tds = re.findall(r'<td>(.*?)</td>', tr, re.S)
        mt = re.search(r'/materia/tramitacao/(\d+)', tr)
        if not mt or len(tds) < 4:
            continue
        res.append({'id': mt.group(1), 'd': data_br(limpar(tds[0])), 'de': limpar(tds[1]),
                    'para': limpar(tds[2]), 'status': limpar(tds[3])})
    return res


def coletar(cfg):
    """Lista todas as matérias normativas: as em tramitação (qualquer ano) e as apresentadas desde
    `ano_inicio`. Devolve dict id -> matéria (dados da lista)."""
    tipos = cfg['tipos']  # {"1": "Projeto de Lei", ...}
    anos = range(cfg['ano_inicio'], cfg['ano_atual'] + 1)
    mats = {}
    for cod, sigla in tipos.items():
        n0 = len(mats)
        for m in listar(tipo=cod, em_tramitacao=1):
            m['emTramitacao'] = True
            m['tipoCod'] = cod
            mats[m['id']] = m
        for ano in anos:
            for m in listar(tipo=cod, ano=ano):
                if m['id'] not in mats:
                    m['emTramitacao'] = False
                    m['tipoCod'] = cod
                    mats[m['id']] = m
        log(f'  SAPL {sigla}: {len(mats) - n0} matérias')
    return mats
