"""Gera previa-painel.html: o painel num único arquivo (dados embutidos), fácil de enviar ou abrir.
A busca no texto integral não funciona na prévia (os textos ficam fora, por tamanho)."""
import os

from comum import PAINEL, RAIZ

html = open(os.path.join(PAINEL, 'index.html'), encoding='utf-8').read()
css = open(os.path.join(PAINEL, 'estilo.css'), encoding='utf-8').read()
html = html.replace('<link rel="stylesheet" href="estilo.css">', '<style>\n' + css + '\n</style>')
for nome in ('dados.js', 'exportar.js', 'app.js'):
    js = open(os.path.join(PAINEL, nome), encoding='utf-8').read().replace('</script', '<\\/script')
    html = html.replace(f'<script src="{nome}"></script>', '<script>\n' + js + '\n</script>')
saida = os.path.join(RAIZ, 'previa-painel.html')
open(saida, 'w', encoding='utf-8').write(html)
print(saida, round(os.path.getsize(saida) / 1e6, 1), 'MB')
