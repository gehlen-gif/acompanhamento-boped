"""Principais clientes por item (curva 80/20), quadro da aba Histórico Detalhado (pedido do Yghor em 17/12/2026).

Gera dados/itens_clientes.json: [{ini, fim, gs: ["cod_grupo|vendedor", ...], subs: [...], itens: [[item, subgrupo], ...],
  r: [[grupo, item, dia, valor, qtd], ...]}]
grupo e item são índices de gs e itens; subgrupo (dentro de itens) é índice de subs; dia é o número de dias desde ini.
Vendas por grupo de clientes, vendedor, item e dia (pedidos − cancelamentos), com a carteira de hoje, em todo o histórico
(ano anterior + atual), para o painel somar qualquer período De / Até no navegador.
Peças (subgrupo da linha PEÇA ou item PEÇA na correlação) ficam todas no subgrupo "PEÇAS E ACESSÓRIOS" (regra de 29/11/2026).
"""
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
DADOS = HERE / 'dados'


def main(hist, data_ref):
    cli = pd.DataFrame(json.loads((DADOS / 'carteiras_clientes.json').read_text(encoding='utf-8')))[['cod_cliente', 'cod_grupo', 'vendedor']].drop_duplicates()
    h = hist[hist['Data'] <= pd.Timestamp(data_ref)].merge(cli, on='cod_cliente', how='inner')
    h['sub'] = h['Sub Grupo'].fillna('(sem subgrupo)').astype(str).str.strip()
    from atualizar_yoy import marcar_pecas, PECAS
    h.loc[marcar_pecas(h).values, 'sub'] = PECAS
    h['item'] = h['Item'].fillna('(sem item)').astype(str).str.strip()
    h['q'] = pd.to_numeric(h['Qtde'], errors='coerce').fillna(0)
    h['k'] = h['cod_grupo'].astype(str) + '|' + h['vendedor']
    ini = h['Data'].min().normalize()
    h['d'] = (h['Data'].dt.normalize() - ini).dt.days
    # o mesmo item pode ter vindo em mais de um subgrupo: fica o de maior valor
    isub = h.groupby(['item', 'sub'])['vt'].sum().abs().reset_index().sort_values('vt').groupby('item').tail(1).set_index('item')['sub']
    t = h.groupby(['k', 'item', 'd']).agg(v=('vt', 'sum'), q=('q', 'sum')).reset_index()
    t = t[(t['v'].abs() >= 0.005) | (t['q'] != 0)]
    gs = sorted(t['k'].unique())
    itens = sorted(t['item'].unique())
    subs = sorted(set(isub[itens]))
    gi = {k: i for i, k in enumerate(gs)}
    ii = {k: i for i, k in enumerate(itens)}
    si = {s: i for i, s in enumerate(subs)}
    r = [[gi[a], ii[b], int(c), round(float(v), 2), int(q)] for a, b, c, v, q in t.itertuples(index=False)]
    out = [{'ini': ini.strftime('%Y-%m-%d'), 'fim': data_ref, 'gs': gs, 'subs': subs,
            'itens': [[x, si[isub[x]]] for x in itens], 'r': r}]
    (DADOS / 'itens_clientes.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':'), allow_nan=False), encoding='utf-8')
    print(f'itens x clientes: {len(r)} linhas | {len(gs)} grupos | {len(itens)} itens | {len(subs)} subgrupos | desde {out[0]["ini"]}')
    return out
