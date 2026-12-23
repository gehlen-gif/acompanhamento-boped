"""Gera a aba "Promoções" do painel de carteiras.

Uso: python3 atualizar_promocoes.py <historico_pedidos.xlsx> <promocoes.json>

O histórico tem uma linha por item, cliente e data (colunas Item, Cliente com
Código, Grupo de Cliente, Data, Qtde, Valor Unitário, Valor Total). O arquivo de
promoções (dados/promocoes_<mes>.json) lista cada item em promoção, o preço e os
nomes do item no histórico. Os clientes são ligados ao grupo de clientes e ao
vendedor pelo código do cliente (dados/carteiras_clientes.json).

Gera dados/promocoes.json (os itens) e dados/promo_potencial.json (uma linha por
grupo de clientes, vendedor e subgrupo em promoção com histórico de compra; desde 10/12/2026
os itens do mesmo subgrupo somam numa linha só).
"""
import json, re, sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
DADOS = HERE / 'dados'
RECENTE_DIAS = 30
TOLERANCIA = 0.005  # último preço até 0,5% acima da promo conta como igual


def variacoes(sub, itens, todos):
    """Texto da coluna "Itens em promoção" sem repetir o subgrupo: só o tamanho/variação de cada item
    (TIPÓIA VELPEAU DELLAMED - M e - G viram "M · G"). Subgrupo de um item só com o mesmo nome: "item único"."""
    import os
    if len(todos) == 1:
        i = todos[0]
        if i.strip().upper() == sub.strip().upper():
            return 'item único'
        return i
    pre = os.path.commonprefix([i.upper() for i in todos])
    if len(pre) < len(min(todos, key=len)):  # corta no último espaço ou hífen, para não partir palavra
        pre = pre[:max(pre.rfind(' '), pre.rfind('-')) + 1]
    out = [i[len(pre):].strip(' -') or i for i in itens]
    return ' · '.join(out)


def sem_excluidos(promos):
    """Tira os itens que saíram da promoção antes do fim (dados/base/promocoes_excluidas.json, por código; desde
    23/12/2026). Num item com vários códigos (ex.: D400 T40 / T44 / T46) sai só o tamanho excluído, quando a lista de
    nomes no histórico tem um nome por código; se sobrarem todos os códigos excluídos, o item inteiro sai."""
    arq = DADOS / 'base' / 'promocoes_excluidas.json'
    if not arq.exists():
        return promos
    fora = {c.lstrip('0') for c in json.loads(arq.read_text(encoding='utf-8')).get('itens', {})}
    out, tirados = [], []
    for p in promos:
        cods = [c.strip() for c in str(p.get('codigo', '')).split('/') if c.strip()]
        # códigos abreviados ("06470 / 71 / 72"): completa com o começo do primeiro
        cheios = [c if len(c) >= len(cods[0]) else cods[0][:len(cods[0]) - len(c)] + c for c in cods] if cods else []
        sai = [i for i, c in enumerate(cheios) if c.lstrip('0') in fora]
        if not sai:
            out.append(p)
        elif len(sai) == len(cheios):
            tirados.append(p['item'])
        elif len(p['itens_historico']) == len(cheios):
            q = dict(p)
            q['codigo'] = ' / '.join(c for i, c in enumerate(cods) if i not in sai)
            q['itens_historico'] = [n for i, n in enumerate(p['itens_historico']) if i not in sai]
            tirados.append(p['item'] + ' (só ' + ', '.join(cheios[i] for i in sai) + ')')
            out.append(q)
        else:
            out.append(p)
    if tirados:
        print('fora da promoção (promocoes_excluidas.json):', '; '.join(tirados))
    return out


def main(hist_xlsx, promos_json):
    promos = sem_excluidos(json.loads(Path(promos_json).read_text(encoding='utf-8')))
    clientes = json.loads((DADOS / 'carteiras_clientes.json').read_text(encoding='utf-8'))
    grupos = {(g['cod_grupo'], g['vendedor']): g for g in json.loads((DADOS / 'carteiras_grupos.json').read_text(encoding='utf-8'))}
    cli = pd.DataFrame(clientes)[['cod_cliente', 'cod_grupo', 'vendedor']].drop_duplicates()

    h = hist_xlsx.copy() if isinstance(hist_xlsx, pd.DataFrame) else pd.read_excel(hist_xlsx)
    h['cod_cliente'] = h['Cliente com Código'].astype(str).str.extract(r'^\s*(\d+)')[0].str.lstrip('0')
    h['Data'] = pd.to_datetime(h['Data'], errors='coerce')
    h['Qtde'] = pd.to_numeric(h['Qtde'], errors='coerce').fillna(0)
    h['vu'] = pd.to_numeric(h['Valor Unitário'], errors='coerce')
    h['vt'] = pd.to_numeric(h['Valor Total'], errors='coerce').fillna(0)
    ref = h['Data'].max()
    h_todo = h

    item2promo = {}
    for p in promos:
        for nome in p['itens_historico']:
            item2promo.setdefault(nome, []).append(p['id'])
    h = h[h['Item'].isin(item2promo)]
    h = h.merge(cli, on='cod_cliente', how='inner')
    # Um item pode ter mais de uma promoção (ex.: D40 até 120dd e até 90dd): fica a de menor preço, para não somar
    # o histórico duas vezes. Desde 10/12/2026 (pedido do Yghor) a tabela de potencial tem uma linha por grupo de
    # clientes, vendedor e SUBGRUPO: os tamanhos/variações do mesmo subgrupo (ex.: TIPÓIA VELPEAU - M e - G) somam
    # numa linha só, e `itens` lista os itens em promoção que o grupo já comprou.
    produtos = {}
    for p in promos:
        produtos.setdefault(p['item'], []).append(p)
    por_sub = {}
    for item, ps in produtos.items():
        p = min(ps, key=lambda x: x['preco_promo'])
        por_sub.setdefault(p.get('subgrupo', '') or item, []).append((item, ps, p))
    rows = []
    for sub, prods in por_sub.items():
        nome2item = {}
        for item, ps, p in prods:
            for nome in p['itens_historico']:
                nome2item.setdefault(nome, item)
        info = {item: (ps, p) for item, ps, p in prods}
        ordem = [item for item, _, _ in prods]
        d = h[h['Item'].isin(nome2item)].copy()
        d['item_promo'] = d['Item'].map(nome2item)
        d['preco'] = d['item_promo'].map(lambda i: info[i][1]['preco_promo'])
        for (cg, vend), g in d.groupby(['cod_grupo', 'vendedor']):
            compras = g[g['Qtde'] > 0]
            if compras.empty:
                continue
            ult_data = compras['Data'].max()
            ult = compras[compras['Data'] == ult_data]
            ult_qtd = float(ult['Qtde'].sum())
            ult_valor = float(ult['vt'].sum() / ult_qtd) if ult_qtd else None
            # preço da promo de referência: o dos itens do último pedido (média pela quantidade, se forem vários)
            preco = round(float((ult['preco'] * ult['Qtde']).sum() / ult_qtd), 2) if ult_qtd else min(info[i][1]['preco_promo'] for i in ordem)
            dias = int((ref - ult_data).days)
            dif = (ult_valor - preco) / preco if ult_valor else None
            if dias <= RECENTE_DIAS:
                sit = 'Comprou recentemente'
            elif ult_valor is not None and ult_valor <= preco * (1 + TOLERANCIA):
                sit = 'Já paga o preço da promo'
            else:
                sit = 'Potencial'
            comprados = set(compras['item_promo'])
            itens = [i for i in ordem if i in comprados]
            conds = []
            for i in itens:
                for x in sorted(info[i][0], key=lambda x: x['preco_promo']):
                    c = f"R$ {x['preco_promo']:,.2f} {x['cond_pagamento']}".replace(',', 'X').replace('.', ',').replace('X', '.')
                    if c not in conds:
                        conds.append(c)
            cond = ' · '.join(conds) if len(conds) > 1 else info[itens[0]][1]['cond_pagamento']
            gi = grupos.get((cg, vend), {})
            rows.append({
                'promo_id': '|'.join(x['id'] for i in itens for x in info[i][0]), 'subgrupo': sub,
                'item_promo': variacoes(sub, itens, ordem), 'itens': itens, 'linha': info[itens[0]][1]['linha'], 'preco_promo': preco,
                'condicao_promo': cond,
                'cod_grupo': cg, 'vendedor': vend, 'grupo': gi.get('grupo', ''), 'time': gi.get('time', ''),
                'qtd_historica': float(g['Qtde'].sum()), 'pedidos': int(compras['Data'].nunique()),
                'clientes': int(compras['cod_cliente'].nunique()),
                'ultimo_pedido': ult_data.strftime('%Y-%m-%d'), 'dias_ultimo_pedido': dias,
                'qtd_ultimo_pedido': ult_qtd, 'ultimo_valor_unit': round(ult_valor, 2) if ult_valor else None,
                'dif_vs_promo': round(dif, 4) if dif is not None else None, 'situacao_promo': sit,
            })
    (DADOS / 'promo_potencial.json').write_text(json.dumps(rows, ensure_ascii=False, separators=(',', ':'), allow_nan=False), encoding='utf-8')
    itens = [{k: p.get(k, '') for k in ('id', 'linha', 'subgrupo', 'item', 'codigo', 'cond_pagamento', 'segmento', 'promocao', 'cx_master', 'icms', 'ipi', 'preco_promo', 'validade', 'titulo')} for p in promos]
    (DADOS / 'promocoes.json').write_text(json.dumps(itens, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(json.dumps({'historico_ate': ref.strftime('%Y-%m-%d'), 'linhas_potencial': len(rows),
                      'por_situacao': pd.Series([r['situacao_promo'] for r in rows]).value_counts().to_dict()}, ensure_ascii=False))
    sys.path.insert(0, str(HERE))
    # oportunidades por carteira (recompra, subgrupo e linha), quadro do topo da aba
    import atualizar_oportunidades
    atualizar_oportunidades.main(h_todo, promos)
    from atualizar_pedidos import build_html
    build_html(json.loads((DADOS / 'pedidos_resumo.json').read_text(encoding='utf-8'))['data_ref'])


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
