"""Leitura da legislação de Novo Hamburgo publicada no CESPRO (cespro.com.br, município 7707).

O portal é um aplicativo que consulta https://www.cespro.com.br/_data/api.php (POST):
  operacao=content-pesquisa  pesquisa por tipo de diploma e ano (50 por página, parâmetro nPage)
  operacao=content-diploma   uma norma: data de publicação no portal, texto, PDF original, assuntos
"""
import json
import re
import urllib.parse

from comum import data_br, html_texto, http, limpar, log

BASE = 'https://www.cespro.com.br'


def _api(municipio, params):
    q = {'cdMunicipio': municipio}
    q.update(params)
    url = f'{BASE}/_data/api.php?' + urllib.parse.urlencode(q)
    corpo = json.dumps({'ID': int(municipio)}).encode()
    t = http(url, dados=corpo, cabecalhos={'Content-Type': 'application/json'})
    return json.loads(t)


def tipos(municipio):
    d = _api(municipio, {'operacao': 'content-pesquisa'})
    return [{'cod': t['cd_municipio_tipo_diploma'], 'nome': t['ds_municipio_tipo_diploma'],
             'singular': t['ds_municipio_tipo_diploma_singular'], 'busca': t['ds_mostrar_busca']}
            for t in d.get('dados_tipo_diplomas') or []]


def _numero_data(titulo):
    m = re.search(r'N[º°O]\.?\s*([\d.]+)(?:\s*[-/]\s*[A-Z]+)?\s*,?\s*DE\s+(\d{2}/\d{2}/\d{4})', titulo, re.I)
    if m:
        return m.group(1), data_br(m.group(2))
    m = re.search(r'N[º°O]\.?\s*([\d.]+)\s*/\s*(\d{4})', titulo, re.I)
    if m:
        return m.group(1), ''
    return '', ''


def pesquisar(municipio, cod_tipo, ano_inicio, ano_fim):
    res, pagina = [], 1
    while True:
        d = _api(municipio, {'LocalPesquisa': 'Ambos', 'cdTipo': cod_tipo, 'dsStatus': 'Todos',
                             'AnoInicio': ano_inicio, 'AnoFinal': ano_fim, 'Word': '', 'Nro': '',
                             'nPage': pagina, 'operacao': 'content-pesquisa'})
        itens = d.get('dados_legislacao_resultado_pesquisa_json') or {}
        if isinstance(itens, dict):
            itens = list(itens.values())
        for v in itens:
            titulo = limpar(v.get('ds_title'))
            numero, data = _numero_data(titulo)
            res.append({
                'id': str(v['id']), 'titulo': titulo, 'ementa': limpar(v.get('ds_resumo')),
                'status': limpar(v.get('ds_status')).upper(), 'numero': numero, 'data': data,
                'u': f'{BASE}/visualizarDiploma.php?cdMunicipio={municipio}&cdDiploma={v["id"]}',
            })
        total_pag = re.search(r'em\s*(\d+)\s*p', limpar(d.get('dados_paginacao_resultado')))
        if not itens or not total_pag or pagina >= int(total_pag.group(1)):
            break
        pagina += 1
    return res


def detalhe(municipio, cd):
    d = _api(municipio, {'cdDiploma': cd, 'operacao': 'content-diploma'})
    extra = d.get('dados_extra') or {}
    pdf = d.get('linkDiplomaOriginal') or ''
    assuntos = [t['ds'] for t in (d.get('dados_menu_tags') or [])
                if t.get('ds') and 'byIndiceAssunto' in (t.get('link') or '')]
    texto = html_texto((d.get('htmlContentHeader') or '') + '\n' + (d.get('htmlContentMiddle') or ''))
    return {
        'publicado': (extra.get('dt_postado') or '')[:10],
        'pdf': f'{BASE}/{pdf}' if pdf else '',
        'assuntos': assuntos,
        'texto': texto,
    }


def coletar(cfg, anos):
    """Todas as normas dos tipos configurados publicadas a partir de `anos[0]`. Devolve id -> norma."""
    mun = cfg['municipio']
    excluir = set(str(c) for c in cfg.get('tipos_excluidos', []))
    lista = [t for t in tipos(mun) if t['busca'] == 'S' and t['cod'] not in excluir]
    normas = {}
    for t in lista:
        try:
            itens = pesquisar(mun, t['cod'], anos[0], anos[-1])
        except Exception as e:
            log(f'  CESPRO {t["nome"]}: falha - {e}')
            raise
        for n in itens:
            n['tipo'] = t['nome']
            n['tipoCod'] = t['cod']
            normas[n['id']] = n
        if itens:
            log(f'  CESPRO {t["nome"]}: {len(itens)}')
    return normas
