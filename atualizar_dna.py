"""Painel DNA Dellamed (Vendas Externas): monta dna/index.html com as respostas do Qlik.

1. Rodar as 3 consultas de dados/base/dna_consultas.json com o conector Qlik (qlik_create_data_object, argumentos
   exatamente como estão lá) e salvar cada resposta (o JSON com "data": {"columns", "data"}) em
   dados/dna/vendas.json, dados/dna/semana.json e dados/dna/churn.json.
2. python3 atualizar_dna.py
A página (dna/dna_fonte.html) é a mesma do painel online do Claude (https://claude.ai/artifact/MsUtfWhCZd4qCwkg8GXAie);
dna/dna_shell.html só imita a API `dash` com os dados já embutidos.
"""
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
DNA = HERE / 'dna'


def resposta(nome):
    t = json.loads((HERE / 'dados' / 'dna' / f'{nome}.json').read_text(encoding='utf-8'))
    t = t.get('result', t) if isinstance(t, dict) else t
    if not (isinstance(t, dict) and 'data' in t and 'columns' in t['data']):
        raise SystemExit(f'dados/dna/{nome}.json não é uma resposta do qlik_create_data_object')
    return {'data': {'columns': t['data']['columns'], 'data': t['data']['data']}}


def main():
    dados = {n: resposta(n) for n in ('vendas', 'semana', 'churn')}
    js = json.dumps(dados, ensure_ascii=False).replace('</', '<\\/')
    shell = (DNA / 'dna_shell.html').read_text(encoding='utf-8')
    page = (DNA / 'dna_fonte.html').read_text(encoding='utf-8')
    agora = datetime.now(timezone(timedelta(hours=-3))).strftime('%d/%m/%Y %H:%M')
    html = (shell.replace('<!--DATA-->', f'<script type="application/json" id="dna-dados">{js}</script>')
            .replace('<!--PAGE-->', page).replace('<!--PUB-->', agora))
    (DNA / 'index.html').write_text(html, encoding='utf-8')
    print('dna/index.html gerado', agora)


if __name__ == '__main__':
    main()
