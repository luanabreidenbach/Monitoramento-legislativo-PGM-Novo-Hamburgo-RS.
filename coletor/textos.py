"""Extração de texto de PDF, DOCX, ODT, RTF e HTML, guardada em cache em dados/textos/."""
import hashlib
import io
import os
import re
import zipfile

from comum import DADOS, html_texto, http, log

PASTA = os.path.join(DADOS, 'textos')
LIMITE_BYTES = 40 * 1024 * 1024


def chave(url):
    return hashlib.sha1(url.encode('utf-8')).hexdigest()[:20]


def caminho(grupo, url):
    return os.path.join(PASTA, grupo, chave(url) + '.txt')


def ler(grupo, url):
    p = caminho(grupo, url)
    if os.path.exists(p):
        with open(p, encoding='utf-8') as f:
            return f.read()
    return None


def gravar(grupo, url, texto):
    p = caminho(grupo, url)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(texto)


def _pdf(b):
    try:
        from pypdf import PdfReader
    except ImportError:
        raise RuntimeError('biblioteca pypdf não instalada (pip install pypdf)')
    r = PdfReader(io.BytesIO(b))
    partes = []
    for pg in r.pages[:400]:
        try:
            partes.append(pg.extract_text() or '')
        except Exception:
            pass
    return '\n'.join(partes)


def _xml_zip(b, nome):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        x = z.read(nome).decode('utf-8', errors='replace')
    x = re.sub(r'</(w:p|text:p|text:h)>', '\n', x)
    x = re.sub(r'<(w:tab|text:tab)\s*/>', ' ', x)
    return html_texto(x)


def _rtf(b):
    t = b.decode('latin-1', errors='replace')
    t = re.sub(r"\\'([0-9a-f]{2})", lambda m: bytes([int(m.group(1), 16)]).decode('cp1252', 'replace'), t)
    t = re.sub(r'\\par[d]?', '\n', t)
    t = re.sub(r'\\[a-z]+-?\d* ?|[{}]', '', t)
    return t


def extrair_bytes(b, url=''):
    u = url.lower().split('?')[0]
    if b[:4] == b'%PDF':
        return _pdf(b)
    if b[:2] == b'PK':
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            nomes = z.namelist()
        if 'word/document.xml' in nomes:
            return _xml_zip(b, 'word/document.xml')
        if 'content.xml' in nomes:
            return _xml_zip(b, 'content.xml')
        raise RuntimeError('arquivo compactado sem texto reconhecível')
    if b[:5] == b'{\\rtf':
        return _rtf(b)
    if u.endswith('.doc') or b[:4] == b'\xd0\xcf\x11\xe0':
        # formato binário antigo do Word: aproveita as sequências de texto legível
        t = b.decode('latin-1', errors='replace')
        return '\n'.join(re.findall(r'[A-Za-zÀ-ÿ0-9 ,.;:()§º°ª/\-]{25,}', t))
    if b'<html' in b[:2000].lower() or b'<!doctype' in b[:200].lower():
        return html_texto(b.decode('utf-8', errors='replace'))
    raise RuntimeError('formato de arquivo não reconhecido')


def obter(grupo, url):
    """Devolve (situacao, texto). situacao: ok | vazio | falha. Usa o cache quando existe."""
    t = ler(grupo, url)
    if t is not None:
        return ('ok' if t.strip() else 'vazio'), t
    try:
        b = http(url, binario=True, timeout=180, tentativas=3)
        if len(b) > LIMITE_BYTES:
            raise RuntimeError('arquivo grande demais')
        t = extrair_bytes(b, url)
    except Exception as e:
        log('  texto não extraído:', url, '-', str(e)[:150])
        return 'falha', ''
    t = re.sub(r'[ \t]+', ' ', t)
    t = re.sub(r'\n\s*\n+', '\n', t).strip()
    # PDF digitalizado (imagem) quase não tem texto: grava vazio para não tentar de novo
    if len(re.sub(r'\W', '', t)) < 40:
        t = ''
    gravar(grupo, url, t)
    return ('ok' if t else 'vazio'), t
