"""Lê o PDF de promoções do mês e gera dados/promocoes_<mes>.json.

Uso: python3 ler_promocoes_pdf.py <promocoes.pdf> <historico.xlsx> <saida.json>

Precisa do pdftotext (poppler). Cada item é ligado ao nome usado no Histórico de
Pedidos (nome igual, ou a lista NOMES abaixo para itens com variações) e ao
subgrupo do histórico. Itens que não forem encontrados são listados no fim.
"""
import json, re, subprocess, sys, unicodedata
import pandas as pd

NOMES = {
    'MASSAGEADOR DE OMBROS ABRAÇAMED': ['MASSAGEADOR DE OMBROS ABRACAMED'],
    'MASSAGEADOR ESTEIRA': ['ESTEIRA MASSAGEADORA'],
    'MASSAGEADOR HAMMER - 127V / 220V': ['MASSAGEADOR CORPORAL HAMMER 127V', 'MASSAGEADOR CORPORAL HAMMER 220V'],
    'MASSAGEADOR ORBITAL - 127V / 220V': ['MASSAGEADOR ORBITAL 127V', 'MASSAGEADOR ORBITAL 220V'],
    'BALANCA DIGITAL SMART CINZA - PRETA': ['BALANCA DIGITAL SMART CINZA', 'BALANCA DIGITAL SMART PRETA'],
    'ESTETOSCOPIO RAPPAPORT - AZUL / ROSA / ROXO / VERDE / VINHO': [f'ESTETOSCOPIO RAPPAPORT - {c}' for c in ('AZUL', 'ROSA', 'ROXO', 'VERDE', 'VINHO')],
    'FITA KINESIOLÓGICA KO VERMELHA': ['FITA KINESIOLÓGICA KO FIRE RED VERMELHA'],
    'FITA KINESIOLÓGICA KO VERMELHA, AZUL, ROSA, BLACK, BEGE': ['FITA KINESIOLÓGICA KO ' + c for c in ('FIRE RED VERMELHA', 'OCEAN BLUE AZUL', 'COTTON PINK ROSA', 'MIDNIGHT BLACK', 'CLASSIC SAND BEGE')],
    'CADEIRA DE RODAS D400 - T40/T44/T46': ['CADEIRA DE RODAS D400 T40', 'CADEIRA DE RODAS D400 T44', 'CADEIRA DE RODAS D400 T46'],
    'CADEIRA DE RODAS D600 - T40/T46/T48': ['CADEIRA DE RODAS D600 T40', 'CADEIRA DE RODAS D600 T46', 'CADEIRA DE RODAS D600 T48'],
    'COLCHAO AIR TUBE ANTI ESCARAS 220V / 127V': ['COLCHAO AIR TUBE ANTI ESCARAS 220V', 'COLCHAO AIR TUBE ANTI ESCARAS 127V'],
    # reta final de novembro/2026 (Prazão do Noel)
    'CADEIRA DE RODAS D400 T40 - T44 - T46 - T48': ['CADEIRA DE RODAS D400 T40', 'CADEIRA DE RODAS D400 T44', 'CADEIRA DE RODAS D400 T46', 'CADEIRA DE RODAS D400 T48'],
    'CADEIRA DE RODAS D600 T40 - T46 - T48': ['CADEIRA DE RODAS D600 T40', 'CADEIRA DE RODAS D600 T46', 'CADEIRA DE RODAS D600 T48'],
    'CADEIRA DE RODAS MONOBLOCO T38 MAXMOVING': ['CADEIRA DE RODAS MOBLC T38 M2 MAX MOVING'],
    'CADEIRA DE HIGIENIZACAO D50': ['CADEIRA DE HIGIENIZACAO D50 ACO'],
    'CADEIRA MOTORIZADA RECLINÁVEL OPTIMUS': ['CADEIRA MOTORIZADA RECLINAVEL OPTIMUS', 'CADEIRA MOTORIZADA OPTIMUS RECLINAVEL'],
    # dezembro/2026
    'CADEIRA DE RODAS D400 T40 | T44 |T46': ['CADEIRA DE RODAS D400 T40', 'CADEIRA DE RODAS D400 T44', 'CADEIRA DE RODAS D400 T46'],
    'CADEIRA DE RODAS D600 T40 |T44 | T46 | T48': ['CADEIRA DE RODAS D600 T40', 'CADEIRA DE RODAS D600 T44', 'CADEIRA DE RODAS D600 T46', 'CADEIRA DE RODAS D600 T48'],
    'CADEIRA MOTORIZADA RECLINAVEL OPTIMUS': ['CADEIRA MOTORIZADA RECLINAVEL OPTIMUS', 'CADEIRA MOTORIZADA OPTIMUS RECLINAVEL'],
    # dezembro/2026: nome no Qlik (pelo código do PDF) e, se houver, o nome antigo (itens_nome_antigo.json)
    'PROTETOR DE PUNHO DELLAMED': ['PROTETOR DE PUNHO - U'],
    'FAIXA ELÁSTICA DE PULSO - U': ['BANDAGEM ELASTICA DE PUNHO - U', 'BANDAGEM ELÁSTICA DE PUNHO - U'],
    'FAIXA ELÁSTICA DE PULSO - E': ['BANDAGEM ELASTICA DE PUNHO - E', 'BANDAGEM ELÁSTICA DE PUNHO - E'],
    'BANDAGEM ELÁSTICA TORNOZELO AJUSTÁVEL-U': ['BANDAGEM ELASTICA DE TORNOZELO - U', 'BANDAGEM ELÁSTICA TORNOZELO AJUSTÁVEL U'],
    'MUNHEQUEIRA AJUSTAVEL DELLAMED': ['MUNHEQUEIRA AJUSTAVEL'],
    'COTOVELEIRA AJUSTAVEL DELLAMED': ['COTOVELEIRA AJUSTAVEL'],
    'COLAR CERVICAL DELLAMED - G': ['COLAR CERVICAL - G'],
    'COLAR CERVICAL DELLAMED - P': ['COLAR CERVICAL - P'],
    'COLAR CERVICAL DELLAMED - M': ['COLAR CERVICAL - M'],
    'TIPÓIA VELPEAU DELLAMED - G': ['TIPOIA VELPEAU - G', 'TIPÓIA VELPEAU - G'],
    'TIPÓIA VELPEAU DELLAMED - M': ['TIPOIA VELPEAU - M', 'TIPÓIA VELPEAU - M'],
    'TIPÓIA VELPEAU DELLAMED - PP': ['TIPOIA VELPEAU - PP', 'TIPÓIA VELPEAU - PP'],
    'FAIXA 3 PAINÉIS DELLAMED - G': ['FAIXA 3 PAINEIS - G', 'FAIXA 3 PAINÉIS - G'],
    'FAIXA 3 PAINÉIS DELLAMED - M': ['FAIXA 3 PAINEIS - M', 'FAIXA 3 PAINÉIS - M'],
    'FAIXA 3 PAINÉIS DELLAMED - P': ['FAIXA 3 PAINEIS - P', 'FAIXA 3 PAINÉIS - P'],
    'FAIXA 5 PAINÉIS DELLAMED - P': ['FAIXA 5 PAINEIS - P', 'FAIXA 5 PAINÉIS - P'],
    'FAIXA 5 PAINÉIS DELLAMED - M': ['FAIXA 5 PAINEIS - M', 'FAIXA 5 PAINÉIS - M'],
    'FAIXA 5 PAINÉIS DELLAMED - G': ['FAIXA 5 PAINEIS - G', 'FAIXA 5 PAINÉIS - G'],
    'IMOBILIZADOR ESTREITO TAM 50': ['IMOBILIZADOR DE JOELHO ESTREITO T50', 'IMOBILIZADOR DE JOELHO - ESTREITO TAM 50'],
    'IMOBILIZADOR ESTREITO TAM 60': ['IMOBILIZADOR DE JOELHO ESTREITO T60', 'IMOBILIZADOR DE JOELHO - ESTREITO TAM 60'],
    'IMOBILIZADOR ESTREITO TAM 70': ['IMOBILIZADOR DE JOELHO ESTREITO T70', 'IMOBILIZADOR DE JOELHO - ESTREITO TAM 70'],
    'IMOBILIZADOR LARGO TAM 50': ['IMOBILIZADOR DE JOELHO LARGO T50', 'IMOBILIZADOR DE JOELHO - LARGO TAM 50'],
    'IMOBILIZADOR LARGO TAM 60': ['IMOBILIZADOR DE JOELHO LARGO T60', 'IMOBILIZADOR DE JOELHO - LARGO TAM 60'],
    'IMOBILIZADOR LARGO TAM 70': ['IMOBILIZADOR DE JOELHO LARGO T70', 'IMOBILIZADOR DE JOELHO - LARGO TAM 70'],
    'CADEIRA DE RODAS D100': ['CADEIRA DE RODAS D100 T46'],
    # dezembro/2026 v3 (10/12): o PDF usa travessão (–) no tamanho
    'Bota Longa Suporte Alumínio – G': ['BOTA IMOBILIZADORA LONGA ALUMINIO - G'],
    'Bota Longa Suporte Alumínio – M': ['BOTA IMOBILIZADORA LONGA ALUMINIO - M'],
    'Bota Longa Suporte Alumínio – P': ['BOTA IMOBILIZADORA LONGA ALUMINIO - P'],
    'TERMOMETRO KF-HW-005 INFRA': ['TERMOMETRO KF-HW-005 INFRA', 'TERMOMETRO INFRAVERMELHO KF-HW-005'],
}
PALAVRAS_FORA = {'DE', 'DA', 'DO', 'PARA', 'P', 'C', 'COM'}


def palavras(s):
    return frozenset(w for w in re.split(r'[\s\-/]+', norm(s)) if w and w not in PALAVRAS_FORA)
# Layout de novembro/2026: condição e segmento ficam nas linhas de cima e de baixo do item
# ("45x210 de 15 em 15 / ou / 90 x 180 de 15 em 15", "FARMA / ou / OFF")
LINHA2 = re.compile(r'^\s*(WELLNESS|HEALTH|HOME|ORTHO|BEAUTY)\s+(.*?)\s{2,}(\S.*?)\s+ou\s+(Black \w+)\s+(\d+)\s+(\d+)%\s+([\d,]+)%\s+R\$\s+([\d.,]+)')
# Layout da reta final de novembro/2026: "45 a 210dd (12x)   FARMA | OFF   Prazão do Noel   1   0,00%   0,00%   R$ 79,00"
LINHA3 = re.compile(r'^\s*(WELLNESS|HEALTH|HOME|ORTHO|BEAUTY)\s+(.*?)\s{2,}(\S.*?)\s{2,}(\d+\s*a\s*\d+dd(?:\s*\(\d+x\))?)\s+([A-Z]+(?:\s*\|\s*[A-Z]+)*)\s+(\S.*?)\s+(\d+)\s+([\d,]+)%\s+([\d,]+)%\s+R\$\s+([\d.,]+)')
# Layout de dezembro/2026: sem coluna Cx Master; a condição "45 a 210dd ou / 90 até 180" vem no meio da lista
LINHA4 = re.compile(r'^\s*(WELLNESS|HEALTH|HOME|ORTHO|BEAUTY)\s+(.*?)\s{2,}(\d+(?: ?/ ?\d+)*)\s+(?:.*?\s{2,})?([A-Z]+(?:\s*\|\s*[A-Z]+)*)\s{2,}(\S+)\s+([\d,]+)%\s+([\d,]+)%\s+R\$\s+([\d.,]+)')
LINHA = re.compile(r'^\s*(WELLNESS|HEALTH|HOME|ORTHO)\s+(.*?)\s{2,}(\S.*?)\s+((?:de\s+)?(?:\d+(?:dd)?\s+)?até\s+\d+dd)\s+(?:TODOS\s+)?(Natal Azul \w+)\s+(\d+)\s+(\d+)%\s+([\d,]+)%\s+R\$\s+([\d.,]+)')


def desquebrar(ls):
    """Dezembro/2026 v3: o pdftotext às vezes quebra 2 itens seguidos em colunas ("ORTHO" / "ORTHO" sozinhos, depois os
    2 nomes, os 2 códigos, os 2 segmentos, as 2 promoções, ICMS, IPI e os 2 preços, cada um numa linha). Remonta cada
    item numa linha só, no formato do LINHA4."""
    out, i = [], 0
    so_linha = re.compile(r'^\s*(WELLNESS|HEALTH|HOME|ORTHO|BEAUTY)\s*$')
    while i < len(ls):
        k = 0
        while i + k < len(ls) and so_linha.match(ls[i + k]):
            k += 1
        if not k:
            out.append(ls[i]); i += 1
            continue
        linhas = [so_linha.match(ls[i + n]).group(1) for n in range(k)]
        j = i + k
        itens = []
        while j < len(ls) and len(itens) < k:
            if ls[j].strip():
                itens.append(re.sub(r'\s+', ' ', ls[j]).strip())
            j += 1
        cods, segs, promos, pcts, precos = [], [], [], [], []
        while j < len(ls) and len(precos) < k:
            l = ls[j]
            mc = re.match(r'^\s*(\d{5,10}(?:\s*/\s*\d+)*)\b', l)
            if mc and len(cods) < k:
                cods.append(mc.group(1))
            segs += re.findall(r'[A-Z]+(?:\s*\|\s*[A-Z]+)+', l)
            mp = re.match(r'^\s*((?=[A-Z0-9]*[A-Z])[A-Z0-9]{6,})\s*$', l)  # nome da promoção (o código sozinho não conta)
            if mp:
                promos.append(mp.group(1))
            pcts += re.findall(r'([\d,]+)%', l)
            mr = re.match(r'^\s*([\d.]+,\d{2})\s*$', l)
            if mr:
                precos.append(mr.group(1))
            j += 1
        if len(itens) == len(cods) == len(segs) == len(promos) == len(precos) == k and len(pcts) == 2 * k:
            for n in range(k):
                out.append(f'{linhas[n]}   {itens[n]}   {cods[n]}   {segs[n]}   {promos[n]}   {pcts[n]}%   {pcts[k + n]}%   R$   {precos[n]}')
            i = j
        else:  # não reconheceu: segue como antes (o item fica de fora e aparece na contagem)
            out.append(ls[i]); i += 1
    return out


def cond_dezembro(ls):
    """Condição de pagamento do layout de dezembro: o texto entre o código do item e o segmento (FARMA | OFF), que vem
    quebrado em várias linhas ("45 a" / "210dd" / "ou" / "90 até" / "180"). Junta na ordem e tira as repetições."""
    pedacos = []
    for l in ls:
        m = re.search(r'\b[A-Z]+(?:\s*\|\s*[A-Z]+)+(?:\s|$)', l)
        if not m:
            continue
        antes = re.sub(r'^.*\b\d{5,10}(?:\s*/\s*\d+)*', '', l[:m.start()])
        if not re.search(r'\d{5,}', l[:m.start()]):  # linha sem código (ex.: "210dd   FARMA | OFF")
            antes = l[:m.start()]
        pedacos.append(antes.strip())
    junto = re.sub(r'\s+', ' ', ' '.join(pedacos))
    conds = re.findall(r'\d+ a \d+dd|\d+ até \d+(?:dd)?', junto)
    return ' ou '.join(dict.fromkeys(conds)) or '-'


def norm(s):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().upper()).strip()


def main(pdf, hist, saida):
    txt = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True, check=True).stdout
    h = pd.read_excel(hist, usecols=['Item', 'Sub Grupo'])
    sub = h.drop_duplicates('Item').set_index('Item')['Sub Grupo'].to_dict()
    por_norm = {norm(i): i for i in sub}
    promos, vistos, faltam = [], set(), []
    # validade e título ("Preços Válidos: 24 a 30/11"), mostrados no painel
    mv = re.search(r'Pre[cç]os V[aá]lidos:?\s*(.+)(?:\n\s*(.+))?', txt)
    validade = re.sub(r'\s+', ' ', mv.group(1)).strip() if mv else ''
    if mv and validade.endswith(' ou') and mv.group(2):  # v3 de dezembro: "até 31/12 ou" / "enquanto duraram os estoques"
        validade += ' ' + re.sub(r'\s+', ' ', mv.group(2)).strip()
    if validade and not re.search(r'/\d{4}', validade):
        validade = re.sub(r'(\d{1,2}/\d{1,2})(?![/\d])', r'\1/' + str(pd.Timestamp.today().year), validade, count=1)
    mt = re.search(r'PROMO[ÇC][ÕO]ES[^\n]*', txt)
    titulo = re.sub(r'\s+', ' ', mt.group(0)).strip().title() if mt else 'Promoções do mês'
    ls = txt.splitlines()
    cond4 = cond_dezembro(ls)
    ls = desquebrar(ls)
    for i, l in enumerate(ls):
        m = LINHA.match(l)
        seg = None
        m3 = None if m else LINHA3.match(l)
        m4 = None if (m or m3) else LINHA4.match(l)
        if m4:
            linha, item, cod, seg, promo, icms, ipi, preco = m4.groups()
            cx = 1
            seg = re.sub(r'\s*\|\s*', ' ou ', seg)
            cod = re.sub(r'\s*/\s*', ' / ', cod.strip())
            cond = cond4
        elif m3:
            linha, item, cod, cond, seg, promo, cx, icms, ipi, preco = m3.groups()
            seg = re.sub(r'\s*\|\s*', ' ou ', seg)
            cod = re.sub(r'\s*/\s*', ' / ', cod.strip())
        elif m:
            linha, item, cod, cond, promo, cx, icms, ipi, preco = m.groups()
        else:
            m = LINHA2.match(l)
            if not m:
                continue
            linha, item, cod, promo, cx, icms, ipi, preco = m.groups()
            viz = ' '.join(ls[max(0, i - 2):i + 3])
            conds = [re.sub(r'\s*x\s*', 'x', c) for c in re.findall(r'\d+\s*x\s*\d+ de \d+ em \d+', viz)]
            cond = ' ou '.join(dict.fromkeys(conds)) or '-'
            segs = [s for s in ('FARMA', 'OFF') if re.search(r'\b%s\b' % s, viz)]
            seg = ' ou '.join(segs) or 'TODOS'
            if cod.strip() == '-':
                cod = '-'
        item = re.sub(r'\s+', ' ', item).strip()
        icms = icms.rstrip('0').rstrip(',') if ',' in icms else icms
        ipi = ipi.rstrip('0').rstrip(',') if ',' in ipi else ipi
        if linha == 'WELLNESS' and 'MASSAGEADOR' in item:
            item = 'MASSAGEADOR' + item.split('MASSAGEADOR', 1)[1]
        chave = (item, cond)
        if chave in vistos:
            continue
        vistos.add(chave)
        nomes = NOMES.get(item) or ([por_norm[norm(item)]] if norm(item) in por_norm else [])
        # desde 10/12/2026: o mesmo item aparece no histórico com dois nomes (antes e depois da troca de nomes do Qlik,
        # ex.: "D7 UNIVERSAL - MULETA AXILAR" e "MULETA AXILAR D7 UNIVERSAL"); entram os dois quando o subgrupo é o
        # mesmo e as palavras também (sem acento, ordem, "DE"/"PARA")
        if nomes:
            sg = sub.get(nomes[0])
            alvo = {palavras(n) for n in nomes}
            nomes = nomes + [n for n, g in sub.items() if g == sg and n not in nomes and palavras(n) in alvo]
        if not nomes:
            faltam.append(item)
        promos.append(dict(id='P%02d' % (len(promos) + 1), linha=linha, item=item, codigo=cod.strip(), cond_pagamento=cond.strip(),
                           promocao=promo, cx_master=int(cx), icms=icms + '%', ipi=ipi + '%',
                           preco_promo=float(preco.replace('.', '').replace(',', '.')),
                           segmento=seg or ('TODOS' if linha == 'WELLNESS' else 'FARMA OFF'),
                           itens_historico=nomes, subgrupo=sub.get(nomes[0], '') if nomes else '', validade=validade, titulo=titulo))
    with open(saida, 'w', encoding='utf-8') as f:
        json.dump(promos, f, ensure_ascii=False, indent=1)
    print(len(promos), 'itens;', 'sem nome no histórico:', faltam or 'nenhum')


if __name__ == '__main__':
    main(*sys.argv[1:4])
