"""Funções comuns: acesso HTTP com novas tentativas, datas, normalização de texto."""
import html
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DADOS = os.path.join(RAIZ, 'dados')
CONFIG = os.path.join(RAIZ, 'config')
PAINEL = os.path.join(RAIZ, 'painel')

UA = 'Mozilla/5.0 (compatible; MonitorLegislativoPGM-NH/1.0)'
FUSO = timezone(timedelta(hours=-3))  # horário de Brasília

MESES = {'janeiro': 1, 'fevereiro': 2, 'marco': 3, 'abril': 4, 'maio': 5, 'junho': 6, 'julho': 7,
         'agosto': 8, 'setembro': 9, 'outubro': 10, 'novembro': 11, 'dezembro': 12}

_contador = {'req': 0, 'falhas': 0}


def agora():
    return datetime.now(FUSO)


def hoje():
    return agora().date().isoformat()


def log(*a):
    print(agora().strftime('%H:%M:%S'), *a, flush=True)


def http(url, dados=None, cabecalhos=None, tentativas=4, timeout=90, binario=False, pausa=0.25):
    """GET (ou POST, se `dados` for informado) com até `tentativas` tentativas e espera crescente."""
    cab = {'User-Agent': UA, 'Accept-Language': 'pt-BR,pt;q=0.9'}
    if cabecalhos:
        cab.update(cabecalhos)
    ultimo = None
    for n in range(tentativas):
        try:
            req = urllib.request.Request(url, data=dados, headers=cab)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                corpo = r.read()
            _contador['req'] += 1
            if pausa:
                time.sleep(pausa)
            if binario:
                return corpo
            return corpo.decode('utf-8-sig', errors='replace')
        except urllib.error.HTTPError as e:
            ultimo = e
            if e.code in (400, 401, 403, 404, 410):
                break
        except Exception as e:  # rede instável, tempo esgotado etc.
            ultimo = e
        time.sleep(3 * (n + 1) ** 2)
    _contador['falhas'] += 1
    raise RuntimeError(f'Falha ao acessar {url}: {ultimo}')


def norm(t):
    """MAIÚSCULAS, sem acentos e com espaços simples (base das regras de relevância e da busca)."""
    if not t:
        return ''
    t = unicodedata.normalize('NFD', str(t))
    t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    t = t.replace('º', 'O').replace('ª', 'A').replace('°', 'O')
    t = re.sub(r'[“”"\']', '', t)
    return re.sub(r'\s+', ' ', t).strip().upper()


def html_texto(s):
    """Converte um trecho HTML em texto simples."""
    if not s:
        return ''
    s = re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ', s)
    s = re.sub(r'(?i)<br\s*/?>|</(p|div|li|tr|h\d)>', '\n', s)
    s = re.sub(r'<[^>]+>', ' ', s)
    s = html.unescape(s).replace('\xa0', ' ')
    s = re.sub(r'[ \t\r\f\v]+', ' ', s)
    s = re.sub(r'\n\s*\n+', '\n', s)
    return s.strip()


def limpar(s):
    return re.sub(r'\s+', ' ', html_texto(s)).strip()


def data_extenso(s):
    """'3 de Dezembro de 2026' -> '2026-12-03'."""
    m = re.search(r'(\d{1,2})\s+de\s+([A-Za-zçÇ]+)\s+de\s+(\d{4})', s or '')
    if not m:
        return ''
    mes = MESES.get(norm(m.group(2)).lower())
    if not mes:
        return ''
    return f'{int(m.group(3)):04d}-{mes:02d}-{int(m.group(1)):02d}'


def data_br(s):
    """'03/12/2026' -> '2026-12-03'."""
    m = re.search(r'(\d{1,2})/(\d{1,2})/(\d{4})', s or '')
    return f'{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}' if m else ''


def ler_json(caminho, padrao=None):
    try:
        with open(caminho, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return padrao
    except json.JSONDecodeError as e:
        sys.exit(f'Arquivo JSON inválido: {caminho}: {e}')


def gravar_json(caminho, obj, compacto=False):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    tmp = caminho + '.tmp'
    with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
        if compacto:
            json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
        else:
            json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, caminho)


def dias_atras(n):
    return (agora().date() - timedelta(days=n)).isoformat()


def contadores():
    return dict(_contador)


def absoluto(base, u):
    return urllib.parse.urljoin(base, html.unescape(u)) if u else ''


def paralelo(fn, itens, n=6):
    """Aplica fn a cada item com até n acessos simultâneos. Devolve [(item, resultado, erro)] na ordem."""
    from concurrent.futures import ThreadPoolExecutor
    itens = list(itens)

    def um(x):
        try:
            return x, fn(x), None
        except Exception as e:  # o erro de um item não interrompe os demais
            return x, None, e
    if not itens:
        return []
    with ThreadPoolExecutor(max_workers=n) as ex:
        return list(ex.map(um, itens))
