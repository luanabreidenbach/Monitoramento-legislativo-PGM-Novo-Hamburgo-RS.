"""Aplicação das regras de relevância para a PGM e dos temas."""
import os
import re

from comum import CONFIG, ler_json, norm


# atalho usado nas regras: {LEI} casa "LEI", "LEI MUNICIPAL", "LEI COMPLEMENTAR", "LEI NO", "LEI N." etc.
LEI = r'\bLEIS? (MUNICIPA(L|IS) )?(COMPLEMENTAR(ES)? )?(MUNICIPA(L|IS) )?(NOS? |N\. ?|NO\. ?|N )?'


def _rx(p):
    return re.compile(p.replace('{LEI}', LEI))


class Regras:
    def __init__(self, arquivo):
        cfg = ler_json(os.path.join(CONFIG, arquivo), {})
        self.limiar = cfg.get('limiar_media', 4)
        self.regras = []
        for r in cfg.get('regras', []):
            self.regras.append({
                'nivel': r['nivel'], 'peso': r.get('peso', 1), 'motivo': r['motivo'],
                're': _rx(r['padrao']),
                're_texto': _rx(r['padrao_texto']) if r.get('padrao_texto') else None,
            })
        self.temas = [(t['tema'], _rx(t['padrao'])) for t in cfg.get('temas', [])]
        self.ignorar = re.compile(cfg['ignorar']) if cfg.get('ignorar') else None

    def classificar(self, texto, integrais=None):
        """texto: ementa + títulos (sem normalizar). integrais: lista de (titulo, url, texto_integral).
        Devolve {'score','nivel','motivos','trechos'}."""
        t = norm(texto)
        if self.ignorar and self.ignorar.search(t):
            return {'score': 0, 'nivel': 'nenhuma', 'motivos': []}
        score, motivos, direta, trechos = 0, [], False, []
        for r in self.regras:
            achou = bool(r['re'].search(t))
            if not achou and r['re_texto'] and integrais:
                for titulo, url, integral in integrais:
                    ti = norm(integral)
                    m = r['re_texto'].search(ti)
                    if m:
                        a, b = max(0, m.start() - 160), min(len(ti), m.end() + 160)
                        trechos.append({'doc': titulo, 'u': url, 'trecho': '…' + ti[a:b] + '…', 'motivo': r['motivo']})
                        achou = True
                        break
            if achou:
                score += r['peso']
                motivos.append(r['motivo'])
                direta = direta or r['nivel'] == 'direta'
        if direta:
            nivel = 'alta'
        elif score >= self.limiar:
            nivel = 'media'
        elif score > 0:
            nivel = 'baixa'
        else:
            nivel = 'nenhuma'
        res = {'score': score, 'nivel': nivel, 'motivos': motivos}
        if trechos:
            res['trechos'] = trechos[:5]
        return res

    def temas_de(self, texto):
        t = norm(texto)
        return [nome for nome, rx in self.temas if rx.search(t)]
