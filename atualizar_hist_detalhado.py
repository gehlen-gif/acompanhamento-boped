"""Aba Histórico Detalhado: último pedido e preço por grupo de clientes, item e subgrupo, e mix dos times.

Gera dados/hdet.json: [{ini, ref, gs: ["cod_grupo|vendedor", ...], subs: [...], itens: [...],
  r: [[grupo, item, subgrupo, dia do último pedido, preço unitário do último pedido (centavos), qtd do último pedido,
       qtd no ano corrente até ref, qtd no mesmo período do ano anterior], ...],
  mix: {"BOPED" | time_macro | time: [[subgrupo, qtd, valor], ...]}}]
grupo, item e subgrupo são índices de gs, itens e subs; dia é o número de dias desde ini (o mesmo de diario.json).
Último pedido = último dia com quantidade positiva do item para o grupo (cancelamentos não contam); o preço é
valor ÷ quantidade dos pedidos daquele dia. O mix é a venda do ano corrente até ref (pedidos − cancelamentos)
por subgrupo, da carteira inteira de cada time, para a curva ABC.
Peças (subgrupo da linha PEÇA ou item PEÇA na correlação) entram todas no subgrupo "PEÇAS E ACESSÓRIOS".
As vendas mês a mês da aba saem de diario.json.
"""
from ref_anterior import ref_anterior
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
DADOS = HERE / 'dados'


def main(hist, data_ref):
    cli = pd.DataFrame(json.loads((DADOS / 'carteiras_clientes.json').read_text(encoding='utf-8')))[['cod_cliente', 'cod_grupo', 'vendedor']].drop_duplicates()
    grp = pd.DataFrame(json.loads((DADOS / 'carteiras_grupos.json').read_text(encoding='utf-8')))[['cod_grupo', 'vendedor', 'time', 'time_macro']].drop_duplicates(['cod_grupo', 'vendedor'])
    ref = pd.Timestamp(data_ref)
    h = hist[hist['Data'] <= ref].merge(cli, on='cod_cliente', how='inner')
    h['sub'] = h['Sub Grupo'].fillna('(sem subgrupo)').astype(str).str.strip()
    # peças e acessórios numa linha só (regra do Yghor, 29/11/2026); os itens seguem visíveis ao abrir a linha
    from atualizar_yoy import marcar_pecas, PECAS
    h.loc[marcar_pecas(h).values, 'sub'] = PECAS
    h['item'] = h['Item'].fillna('(sem item)').astype(str).str.strip()
    h['q'] = pd.to_numeric(h['Qtde'], errors='coerce').fillna(0)
    h['k'] = h['cod_grupo'].astype(str) + '|' + h['vendedor']
    ini = h['Data'].min().normalize()
    ano = ref.year
    ref0 = ref_anterior(ref)
    h['ano'] = h['Data'].dt.year
    q1 = h[h.ano == ano].groupby(['k', 'item']).q.sum()
    q0 = h[(h.ano == ano - 1) & (h['Data'] <= ref0)].groupby(['k', 'item']).q.sum()
    pos = h[h.q > 0]
    dia = pos.groupby(['k', 'item', 'sub', 'Data']).agg(v=('vt', 'sum'), q=('q', 'sum')).reset_index()
    ult = dia.sort_values('Data').groupby(['k', 'item']).tail(1)
    gs = sorted(ult.k.unique())
    itens = sorted(ult.item.unique())
    subs = sorted(ult['sub'].unique())
    gi, ii, si = ({x: n for n, x in enumerate(a)} for a in (gs, itens, subs))
    r = []
    for x in ult.itertuples(index=False):
        k = (x.k, x.item)
        r.append([gi[x.k], ii[x.item], si[x.sub], int((x.Data.normalize() - ini).days), int(round(x.v / x.q * 100)) if x.q else 0,
                  int(x.q), int(q1.get(k, 0)), int(q0.get(k, 0))])
    # mix do ano corrente por time (carteira inteira)
    a = h[h.ano == ano].merge(grp, on=['cod_grupo', 'vendedor'], how='left')
    mix = {}
    for nome, d in [('BOPED', a)] + [(t, d) for t, d in a.groupby('time_macro')] + [(t, d) for t, d in a.groupby('time')]:
        t = d.groupby('sub').agg(q=('q', 'sum'), v=('vt', 'sum')).reset_index()
        t = t[(t.q > 0) | (t.v > 0)].sort_values('v', ascending=False)
        mix[nome] = [[s, int(q), round(float(v), 2)] for s, q, v in t.itertuples(index=False)]
    out = [{'ini': ini.strftime('%Y-%m-%d'), 'ref': data_ref, 'gs': gs, 'subs': subs, 'itens': itens, 'r': r, 'mix': mix}]
    (DADOS / 'hdet.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':'), allow_nan=False), encoding='utf-8')
    print(f'histórico detalhado: {len(r)} grupo x item | {len(gs)} grupos | {len(itens)} itens | mix de {len(mix)} times')
    return out
