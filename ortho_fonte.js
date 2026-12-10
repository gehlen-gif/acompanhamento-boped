// Aba OrthoCare, parte em arquivo próprio (pedido do Yghor em 10/12/2026). No painel do Claude vira files/ortho.js; no
// HTML autônomo (site e RCAs) entra no lugar de <script src="ortho.js">. Separado porque a página do painel do Claude
// está no limite de 256 KB. No painel do Claude cada script tem escopo próprio: as funções e formatos do painel_fonte.html
// (el, $, BRL, INT, PCT, set, P, draw...) chegam em c.h, passados pelo drawOrtho.
// (1) "Grupos de clientes" (Com venda / Pararam / Sem venda) com ordenação pelos títulos das colunas;
// (2) "Maiores compradores de OrthoCare sem palmilhas": por time, por representante e por grupo de clientes.
(function () {
  // estado da ordenação de cada tabela: 1º clique maior→menor (texto A→Z), 2º inverte
  const ORDO = { cli: { k: null, dir: -1, sit: null }, pt: { k: null, dir: -1 }, pv: { k: null, dir: -1 }, pg: { k: null, dir: -1 } };
  let built = false;
  let el, $, BRL, INT, PCT, set, P, msTroca, msVal, marcaOrd, cmpOrd, med, oFaixa, O_FAIXAS, O_DIAS, dBR, sinal, pctTxt, statusPill, draw;

  function clicar(qual, th) {
    const o = ORDO[qual], k = th.dataset.ord, texto = th.dataset.tipo === 't';
    if (o.k === k) o.dir = -o.dir; else { o.k = k; o.dir = texto ? 1 : -1; }
    draw();
  }

  // cols: [rótulo, chave, numérico?, título]; linhas: objetos com as chaves de ordenação e cells (células prontas)
  function cabecalho(sel, cols, o) {
    $(sel + ' thead tr').replaceChildren(...cols.map(([h, k, n, title]) => {
      const th = el('th', n ? 'n' : null, h);
      if (k) { th.dataset.ord = k; if (!n) th.dataset.tipo = 't'; }
      if (title) th.title = title;
      return th;
    }));
    marcaOrd(sel, o);
  }

  function build() {
    if (built) return;
    built = true;
    $('#tab-ocli thead').addEventListener('click', (e) => { const th = e.target.closest('th[data-ord]'); if (th) clicar('cli', th); });
    const sec = el('section', 'card');
    sec.id = 'o-pal';
    const tabela = (id, src) => { const w = el('div', 'scroll'); const t = el('table'); t.id = id; if (src) t.dataset.source = 'ortho'; t.append(el('thead'), el('tbody')); t.tHead.append(el('tr')); w.append(t); return w; };
    const tg = tabela('tab-opg', true); tg.classList.add('tall');
    sec.append(
      el('h2', null, 'Maiores compradores de OrthoCare que nunca compraram palmilhas'),
      Object.assign(el('p', 'note'), { id: 'o-pal-note' }),
      el('h3', null, 'Por time'), tabela('tab-opt', true),
      el('h3', null, 'Por representante'), tabela('tab-opv', true),
      el('h3', null, 'Grupos de clientes'), Object.assign(el('p', 'note'), { id: 'o-pal-gnote' }), tg);
    $('#regra-ortho').before(sec);
    $('#tab-opt thead').addEventListener('click', (e) => { const th = e.target.closest('th[data-ord]'); if (th) clicar('pt', th); });
    $('#tab-opv thead').addEventListener('click', (e) => { const th = e.target.closest('th[data-ord]'); if (th) clicar('pv', th); });
    $('#tab-opg thead').addEventListener('click', (e) => { const th = e.target.closest('th[data-ord]'); if (th) clicar('pg', th); });
    $('#tab-opv tbody').addEventListener('click', (e) => { const tr = e.target.closest('tr[data-v]'); if (tr) set({ vendedor: msTroca(P().vendedor, tr.dataset.v) }); });
  }

  // (1) Grupos de clientes por situação, com ordenação pelos títulos
  function drawCli(c) {
    const { p, O, sit, ref, ano0, ano1, corte, comp, par, nun, buy } = c;
    const n = p.top || 50;
    const o = ORDO.cli;
    if (o.sit !== sit) { o.sit = sit; o.k = null; o.dir = -1; }
    const cont = new Map(); buy.forEach((x) => Object.keys(x.o.s || {}).forEach((s) => cont.set(s, (cont.get(s) || 0) + 1)));
    const rank = Array.from(cont.entries()).sort((a, b) => b[1] - a[1]).map(([s]) => s);
    const falta = (oo) => rank.filter((s) => !(oo.s || {})[s]).slice(0, 3).join(', ');
    const topS = (oo) => Object.entries(oo.s || {}).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([s]) => s).join(', ');
    const fat1 = (x) => x.r.faturamento;
    const shares = buy.filter((x) => x.o.a1 > 0 && fat1(x) > 0).map((x) => x.o.a1 / fat1(x));
    const shareMed = shares.length ? med(shares, (v) => v) : 0;
    // porte parecido: os 20 compradores com vendas no ano (todas as linhas) mais próximas
    const porte = buy.filter((x) => x.o.np > 0 && fat1(x) > 0).map((x) => ({ f: fat1(x), t: x.o.t / x.o.np })).sort((a, b) => a.f - b.f);
    const pedidoTipico = (f) => {
      if (!porte.length) return 0;
      let i = porte.findIndex((q) => q.f >= f); if (i < 0) i = porte.length;
      const lo = Math.max(0, Math.min(i - 10, porte.length - 20));
      return med(porte.slice(lo, lo + 20), (q) => q.t);
    };
    const dias = (iso) => Math.round((Date.parse(ref) - Date.parse(iso)) / 864e5);
    const faixa = (oo) => oFaixa(oo.t / Math.max(1, oo.np));
    const base = (x) => ({ x, grupo: x.r.grupo, vendedor: x.r.vendedor, uf: x.r.uf || '', seg: x.r.segmento || '' });
    const COLS = {
      compram: [['Grupo de cliente', 'grupo'], ['Vendedor', 'vendedor'], ['UF', 'uf'], ['Segmento', 'seg'], ['OrthoCare ' + ano0, 'a0', 1], ['OrthoCare ' + ano1, 'a1', 1], ['%', 'pct', 1], ['Última compra', 'u', 1], ['Pedidos', 'np', 1], ['Mix', 'mix', 1], ['Faixa do pedido médio', 'fx', 1], ['Ainda não compra', 'falta']],
      pararam: [['Grupo de cliente', 'grupo'], ['Vendedor', 'vendedor'], ['UF', 'uf'], ['Segmento', 'seg'], ['OrthoCare no histórico', 't', 1], ['Última compra', 'u', 1], ['Dias sem comprar', 'dias', 1], ['Pedidos', 'np', 1], ['O que comprava', 'top'], ['Vendas no ano (todas as linhas)', 'fat', 1], ['Faixa do pedido médio', 'fx', 1]],
      nunca: [['Grupo de cliente', 'grupo'], ['Vendedor', 'vendedor'], ['UF', 'uf'], ['Segmento', 'seg'], ['Status', 'st'], ['Vendas no ano (todas as linhas)', 'fat', 1], ['Último faturamento', 'uf_', 1], ['Pedido OrthoCare de quem tem porte parecido', 'esp', 1], ['Mix sugerido para começar', 'fx', 1]],
    };
    let lista;
    if (sit === 'compram') {
      lista = comp.map((x) => { const oo = x.o, d = (oo.a1 || 0) - (oo.a0 || 0); return { ...base(x), a0: oo.a0 || 0, a1: oo.a1 || 0, pct: oo.a0 ? d / oo.a0 : (oo.a1 > 0 ? Infinity : null), u: oo.u, np: oo.np || 0, mix: Object.keys(oo.s || {}).length, fx: faixa(oo).alvo, falta: falta(oo), t: oo.t, d }; });
      lista.sort((a, b) => b.a1 - a.a1 || b.t - a.t);
    } else if (sit === 'pararam') {
      lista = par.map((x) => { const oo = x.o; return { ...base(x), t: oo.t, u: oo.u, dias: dias(oo.u), np: oo.np || 0, top: topS(oo), fat: fat1(x), fx: faixa(oo).alvo }; });
      lista.sort((a, b) => b.t - a.t);
    } else {
      lista = nun.map((x) => { const f = fat1(x), esp = f > 0 ? pedidoTipico(f) : null; return { ...base(x), st: x.r.status || '', fat: f, uf_: x.r.ultimo_faturamento || null, esp, fx: f > 0 ? oFaixa(esp).alvo : O_FAIXAS[0].alvo }; });
      lista.sort((a, b) => b.fat - a.fat);
    }
    if (o.k) lista.sort(cmpOrd(o));
    cabecalho('#tab-ocli', COLS[sit], o);
    const fxNome = (alvo) => O_FAIXAS.find((f) => f.alvo === alvo).nome;
    $('#tab-ocli tbody').replaceChildren(...lista.slice(0, n).map((r) => {
      const tr = el('tr');
      tr.append(el('td', null, r.grupo), el('td', null, r.vendedor), el('td', null, r.uf), el('td', null, r.seg));
      if (sit === 'compram') {
        tr.append(el('td', 'n', BRL.format(r.a0)), el('td', 'n', BRL.format(r.a1)), el('td', 'n ' + sinal(r.d), pctTxt(r.a0, r.a1)), el('td', 'n', dBR(r.u)),
          el('td', 'n', INT.format(r.np)), el('td', 'n', INT.format(r.mix)), el('td', null, fxNome(r.fx).replace('Mix de ', '')), el('td', null, r.falta));
      } else if (sit === 'pararam') {
        tr.append(el('td', 'n', BRL.format(r.t)), el('td', 'n', dBR(r.u)), el('td', 'n', INT.format(r.dias)), el('td', 'n', INT.format(r.np)), el('td', null, r.top),
          el('td', 'n', BRL.format(r.fat)), el('td', null, fxNome(r.fx).replace('Mix de ', '')));
      } else {
        const st = el('td'); st.append(statusPill(r.st));
        tr.append(st, el('td', 'n', BRL.format(r.fat)), el('td', 'n', dBR(r.uf_)), el('td', 'n', r.fat > 0 ? BRL.format(r.esp) : '—'), el('td', null, fxNome(r.fx)));
      }
      return tr;
    }));
    const ordTxt = o.k ? 'na ordem da coluna escolhida' : null;
    const txt = {
      compram: `${INT.format(comp.length)} grupos compraram OrthoCare nos últimos ${O_DIAS} dias, ${ordTxt || 'do maior valor no ano para o menor'}. "Ainda não compra": os subgrupos mais comprados pelos outros grupos do filtro que este grupo nunca levou.`,
      pararam: `${INT.format(par.length)} grupos já compraram OrthoCare, mas não desde ${dBR(corte)}. Ordem: ${ordTxt || 'quem mais comprou no histórico'}. A faixa mostra o tamanho do pedido médio que faziam.`,
      nunca: `${INT.format(nun.length)} grupos nunca compraram OrthoCare, ${ordTxt || 'dos que mais compram outras linhas no ano para os que menos compram'}. "Porte parecido": pedido médio de OrthoCare (mediana) dos 20 compradores do filtro com vendas no ano mais próximas às do grupo; ele define a faixa do mix sugerido. Nos compradores, OrthoCare pesa ${PCT.format(shareMed)} das vendas (mediana).`,
    };
    $('#o-cli-note').textContent = txt[sit] + ' Clique no título de uma coluna para ordenar do maior para o menor e de novo para inverter.' + (lista.length > n ? ` Mostrando ${INT.format(n)} de ${INT.format(lista.length)}.` : '');
  }

  // (2) Compradores de OrthoCare que nunca compraram palmilhas (subgrupos PALMILHA ...), por time, representante e grupo
  function drawPal(c) {
    const { p, O, ano1, linhas } = c;
    const n = p.top || 50;
    const isPal = (s) => /^PALMILHA/i.test(s);
    // o grupo comprou palmilhas em qualquer carteira (pp vem do atualizar_ortho.py; sem ele, pelos subgrupos do próprio registro)
    const comPal = new Set(O.grupos.filter((r) => r.pp > 0 || Object.keys(r.s || {}).some(isPal)).map((r) => r.g));
    const comp = linhas.filter((x) => x.o && x.o.t > 0);
    const sem = comp.filter((x) => !comPal.has(String(x.r.cod_grupo)));
    // posição de cada grupo entre os sem palmilhas do mesmo representante
    const posV = new Map();
    d3.groups(sem, (x) => x.r.vendedor).forEach(([, xs]) => xs.slice().sort((a, b) => b.o.t - a.o.t).forEach((x, i) => posV.set(x, i + 1)));
    const topS = (oo) => Object.entries(oo.s || {}).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([s]) => s).join(', ');
    const resumo = (xs, extra) => {
      const s = xs.filter((x) => !comPal.has(String(x.r.cod_grupo)));
      const m = s.slice().sort((a, b) => b.o.t - a.o.t)[0];
      return { ...extra, n: xs.length, cp: xs.length - s.length, sp: s.length, pct: xs.length ? s.length / xs.length : 0, t: d3.sum(s, (x) => x.o.t), a1: d3.sum(s, (x) => x.o.a1 || 0), top: m ? m.r.grupo : '', topv: m ? m.o.t : 0 };
    };
    const cR = [['Grupos que compram OrthoCare', 'n', 1], ['Já compraram palmilhas', 'cp', 1], ['Nunca compraram palmilhas', 'sp', 1], ['% sem palmilhas', 'pct', 1], ['OrthoCare no histórico (sem palmilhas)', 't', 1], ['OrthoCare ' + ano1 + ' (sem palmilhas)', 'a1', 1], ['Maior comprador sem palmilhas', 'top']];
    const linhaR = (r) => [el('td', 'n', INT.format(r.n)), el('td', 'n', INT.format(r.cp)), el('td', 'n', INT.format(r.sp)), el('td', 'n', PCT.format(r.pct)), el('td', 'n', BRL.format(r.t)), el('td', 'n', BRL.format(r.a1)), el('td', null, r.top ? `${r.top} (${BRL.format(r.topv)})` : '—')];

    const times = d3.groups(comp, (x) => x.r.time || '—').map(([k, xs]) => resumo(xs, { k }));
    times.sort(ORDO.pt.k ? cmpOrd(ORDO.pt) : (a, b) => b.t - a.t);
    cabecalho('#tab-opt', [['Time', 'k'], ...cR], ORDO.pt);
    const tot = resumo(comp, { k: 'Total' });
    $('#tab-opt tbody').replaceChildren(...times.map((r) => { const tr = el('tr'); tr.append(el('td', null, r.k), ...linhaR(r)); return tr; }),
      (() => { const tr = el('tr'); tr.style.fontWeight = '600'; tr.append(el('td', null, 'Total'), ...linhaR(tot)); return tr; })());

    const vends = d3.groups(comp, (x) => x.r.vendedor).map(([v, xs]) => resumo(xs, { v, time: xs[0].r.time || '' }));
    vends.sort(ORDO.pv.k ? cmpOrd(ORDO.pv) : (a, b) => b.t - a.t);
    cabecalho('#tab-opv', [['Representante', 'v'], ['Time', 'time'], ...cR], ORDO.pv);
    $('#tab-opv tbody').replaceChildren(...vends.map((r) => {
      const tr = el('tr'); tr.dataset.v = r.v; if (msVal(p.vendedor).includes(r.v)) tr.className = 'on';
      tr.append(el('td', 'link', r.v), el('td', null, r.time), ...linhaR(r)); return tr;
    }));

    const gs = sem.map((x) => ({ x, grupo: x.r.grupo, v: x.r.vendedor, time: x.r.time || '', uf: x.r.uf || '', pos: posV.get(x), t: x.o.t, a1: x.o.a1 || 0, u: x.o.u || null, np: x.o.np || 0, mix: Object.keys(x.o.s || {}).length, top: topS(x.o) }));
    gs.sort(ORDO.pg.k ? cmpOrd(ORDO.pg) : (a, b) => b.t - a.t);
    cabecalho('#tab-opg', [['Grupo de cliente', 'grupo'], ['Representante', 'v'], ['Time', 'time'], ['UF', 'uf'], ['Posição no representante', 'pos', 1, '1 = o grupo sem palmilhas que mais comprou OrthoCare na carteira do representante'], ['OrthoCare no histórico', 't', 1], ['OrthoCare ' + ano1, 'a1', 1], ['Última compra OrthoCare', 'u', 1], ['Pedidos', 'np', 1], ['Mix OrthoCare', 'mix', 1], ['O que compra de OrthoCare', 'top']], ORDO.pg);
    $('#tab-opg tbody').replaceChildren(...gs.slice(0, n).map((r) => {
      const tr = el('tr');
      tr.append(el('td', null, r.grupo), el('td', null, r.v), el('td', null, r.time), el('td', null, r.uf), el('td', 'n', INT.format(r.pos)), el('td', 'n', BRL.format(r.t)), el('td', 'n', BRL.format(r.a1)),
        el('td', 'n', dBR(r.u)), el('td', 'n', INT.format(r.np)), el('td', 'n', INT.format(r.mix)), el('td', null, r.top));
      return tr;
    }));
    const subsPal = O.subs.filter(isPal).map((s) => s.replace(/^PALMILHA\s*/i, '').replace(/^CONFORT$/i, 'COMFORT').toLowerCase().replace(/^./, (ch) => ch.toUpperCase()));
    $('#o-pal-note').textContent = `Dos ${INT.format(comp.length)} grupos de clientes do filtro que já compraram OrthoCare, ${INT.format(sem.length)} nunca compraram palmilhas (${subsPal.length ? subsPal.join(', ') : 'subgrupos PALMILHA'}) em todo o histórico, em nenhuma carteira; juntos, eles compraram ${BRL.format(tot.t)} de OrthoCare desde ${dBR(O.inicio)}. São os primeiros a quem oferecer as palmilhas. Clique em um representante para filtrar; clique no título de uma coluna para ordenar do maior para o menor e de novo para inverter.`;
    $('#o-pal-gnote').textContent = `${ORDO.pg.k ? 'Na ordem da coluna escolhida' : 'Do grupo que mais comprou OrthoCare no histórico para o que menos comprou'}. "Posição no representante": a ordem do grupo dentro da carteira do representante (filtre um representante para ver a lista dele).` + (gs.length > n ? ` Mostrando ${INT.format(n)} de ${INT.format(gs.length)}.` : '');
  }

  window.drawOrthoExtra = function (c) {
    ({ el, $, BRL, INT, PCT, set, P, msTroca, msVal, marcaOrd, cmpOrd, med, oFaixa, O_FAIXAS, O_DIAS, dBR, sinal, pctTxt, statusPill, draw } = c.h);
    build();
    drawCli(c);
    drawPal(c);
  };
})();
