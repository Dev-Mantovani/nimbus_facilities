/* ferramentas.js — as ferramentas do Analista Operacional, em JavaScript puro.
   É o mesmo raciocínio de agente/servidor_mcp.py, rodando no navegador sobre
   base.json (base gerencial) e docs.json (pedaços do RAG). Dados 100% fictícios. */
(function (raiz) {
  "use strict";
  let D = null, DOCS = null, TF = null;

  const brl = v => "R$ " + Number(v).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const pct = v => (v == null || !isFinite(v)) ? "—" : (v > 0 ? "+" : "") + v.toFixed(1).replace(".", ",") + "%";
  const um = v => (v == null || !isFinite(v)) ? "—" : String(Math.round(v));
  const norm0 = s => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
  const semAcento = s => String(s).normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

  /* tabela de texto alinhada: é o formato que o Claude lê bem */
  function tabela(cab, linhas, dir) {
    const t = [cab, ...linhas].map(l => l.map(x => String(x)));
    const w = cab.map((_, i) => Math.max(...t.map(l => l[i].length)));
    return t.map(l => l.map((x, i) => (dir && dir[i] ? x.padStart(w[i]) : x.padEnd(w[i]))).join("  ")).join("\n");
  }

  function carregar(base, docs) {
    D = base; DOCS = docs;
    D.ci = Object.fromEntries(D.contratos.map((c, i) => [c[0], i]));
    D.cat = Object.fromEntries(D.categorias.map((c, i) => [c, i]));
    TF = indexar(DOCS.map(d => d.t));
  }

  /* ---------------------------------------------------------- períodos */
  function periodos(n, ateMes) {
    let todos = D.meta.meses.slice(), aviso = "";
    if (!ateMes && D.meta.incompleto) {
      ateMes = todos.filter(m => m < D.meta.incompleto).pop();
      aviso = ` ${D.meta.incompleto} foi excluído por estar incompleto (dados até ${D.meta.corte}).`;
    }
    if (ateMes) todos = todos.filter(m => m <= ateMes);
    return { ant: todos.slice(-2 * n, -n), rec: todos.slice(-n), aviso };
  }
  const idxMes = m => D.meta.meses.indexOf(m);
  const ORIGEM = { sup: "Operacional (API) · Suprimentos e PCM", rh: "Sistema de RH (API) · RH e Departamento Pessoal", ctr: "Servidor de arquivos · Comercial e Contratos",
    ope: "Servidor de arquivos · Operação", cont: "Servidor de arquivos · Controladoria" };
  const F = (...k) => "Fonte: " + k.map(x => ORIGEM[x]).join("; ") + ".";
  const fonte = F("sup", "ctr");
  const cab = p => `Período anterior: ${p.ant[0]} a ${p.ant.at(-1)}. Recente: ${p.rec[0]} a ${p.rec.at(-1)}. Valores em média mensal.${p.aviso} ${fonte}`;

  function contrato(id) {
    const i = D.ci[String(id || "").trim().toUpperCase()];
    if (i == null) throw new Error(`Contrato ${id} não existe. Use encontrar_contrato para achar o código.`);
    return i;
  }
  function categoria(nome) {
    if (norm0(nome) === "todas") return -1;   // -1 = todas as categorias de materiais
    const i = D.cat[nome];
    if (i == null) throw new Error(`Categoria '${nome}' não existe. Use uma de: ${D.categorias.join(", ")}.`);
    return i;
  }
  /* ativos médios por contrato num conjunto de meses */
  function ativosMedios(meses) {
    const set = new Set(meses.map(idxMes)), s = {};
    for (const [c, m, a] of D.quadro) if (set.has(m)) s[c] = (s[c] || 0) + a;
    for (const c in s) s[c] /= meses.length;
    return s;
  }

  /* ---------------------------------------------------------- ferramentas */
  function encontrar_contrato({ nome = "" } = {}) {
    const q = semAcento(nome).split(/\s+/).filter(Boolean);
    const achados = D.contratos.filter(c => q.every(t => semAcento(c.join(" ")).includes(t))).slice(0, 10);
    if (!achados.length) return `Nenhum contrato encontrado para "${nome}".`;
    return tabela(["contrato_id", "cliente", "segmento", "cidade"], achados.map(c => [c[0], c[1], c[2], `${c[3]}/${c[4]}`]));
  }

  function ranking_variacao({ categoria: cat = "Materiais de limpeza", meses = 3, ate_mes = "" } = {}) {
    const k = categoria(cat), n = Math.max(1, Math.min(6, Number(meses) || 3)), p = periodos(n, ate_mes);
    if (p.ant.length < n) return "Não há meses suficientes na base para essa comparação.";
    const A = new Set(p.ant.map(idxMes)), R = new Set(p.rec.map(idxMes)), v = {};
    for (const [c, m, pr, , , val] of D.custos) {
      if (k >= 0 && D.produtos[pr][2] !== k) continue;
      const per = R.has(m) ? 1 : A.has(m) ? 0 : -1;
      if (per < 0) continue;
      (v[c] = v[c] || [0, 0])[per] += val / n;
    }
    const aa = ativosMedios(p.ant), ar = ativosMedios(p.rec);
    const rows = Object.entries(v).map(([c, [a, r]]) => ({
      c: +c, a, r, d: r - a, dp: a > 0 ? (r / a - 1) * 100 : null, at0: aa[c], at1: ar[c],
      ca: aa[c] && ar[c] && a > 0 ? ((r / ar[c]) / (a / aa[c]) - 1) * 100 : null }));
    const fmt = l => tabela(["contrato", "cliente", "anterior", "recente", "variação", "var %", "ativos ant", "ativos rec", "custo/ativo %"],
      l.map(x => [D.contratos[x.c][0], D.contratos[x.c][1], brl(x.a), brl(x.r), brl(x.d), pct(x.dp), um(x.at0), um(x.at1), pct(x.ca)]),
      [0, 0, 1, 1, 1, 1, 1, 1, 1]);
    const altas = rows.slice().sort((x, y) => y.d - x.d).slice(0, 8);
    const baixas = rows.slice().sort((x, y) => x.d - y.d).slice(0, 3);
    return `${k < 0 ? "Todas as categorias de materiais" : cat}. ${cab(p)}\ncusto/ativo % = variação do custo por ativo (separa crescimento de quadro de consumo maior).\n\nMaiores aumentos:\n${fmt(altas)}\n\nMaiores quedas:\n${fmt(baixas)}`;
  }

  function explicar_variacao({ contrato_id, categoria: cat = "Materiais de limpeza", meses = 3, ate_mes = "" } = {}) {
    const ic = contrato(contrato_id), k = categoria(cat), n = Math.max(1, Math.min(6, Number(meses) || 3)), p = periodos(n, ate_mes);
    const A = new Set(p.ant.map(idxMes)), R = new Set(p.rec.map(idxMes));
    const it = {}, fo = {}, nc = { s: 0, h: 0, a: 0 }, tot = [0, 0];
    for (const [c, m, pr, f, q, val, s, h, a] of D.custos) {
      if (c !== ic || (k >= 0 && D.produtos[pr][2] !== k)) continue;
      const per = R.has(m) ? 1 : A.has(m) ? 0 : -1;
      if (per < 0) continue;
      const x = (it[pr] = it[pr] || { q: [0, 0], v: [0, 0] });
      x.q[per] += q / n; x.v[per] += val / n; tot[per] += val / n;
      (fo[f] = fo[f] || [0, 0])[per] += val / n;
      if (per === 1) { nc.s += s; nc.h += h; nc.a += a; }
    }
    const ct = D.contratos[ic];
    if (!Object.keys(it).length) return `Sem lançamentos de ${cat} no contrato ${ct[0]} nesse período.`;
    const aa = ativosMedios(p.ant)[ic], ar = ativosMedios(p.rec)[ic];
    const porMes = D.quadro.filter(r => r[0] === ic && (A.has(r[1]) || R.has(r[1]))).sort((x, y) => x[1] - y[1])
      .map(r => `${D.meta.meses[r[1]]}: ${r[2]} (+${r[3]})`).join(", ");
    const L = [`${ct[0]} ${ct[1]} · ${k < 0 ? "todas as categorias de materiais" : cat}. ${cab(p)}`,
      `Custo: ${brl(tot[0])} -> ${brl(tot[1])} (${pct((tot[1] / tot[0] - 1) * 100)}).`,
      `Ativos médios: ${um(aa)} -> ${um(ar)}. Custo por ativo: ${brl(tot[0] / aa)} -> ${brl(tot[1] / ar)}.`,
      `Ativos e admitidos por mês: ${porMes}`];
    const prev = D.orcamento.filter(r => r[0] === ic && (k < 0 || r[2] === k) && R.has(r[1])).reduce((s, r) => s + r[3], 0);
    if (prev) L.push(`Orçamento do período recente: ${brl(prev)}; realizado ${brl(tot[1] * n)} (${pct((tot[1] * n / prev - 1) * 100)}).`);
    const linhas = Object.entries(it).map(([pr, x]) => {
      const p0 = x.q[0] > 0 ? x.v[0] / x.q[0] : null, p1 = x.q[1] > 0 ? x.v[1] / x.q[1] : null;
      const d = x.v[1] - x.v[0], ep = p0 != null && p1 != null ? (p1 - p0) * x.q[1] : 0;
      return { pr: D.produtos[pr], x, p0, p1, d, ep, eq: d - ep, obs: x.q[0] === 0 ? "ITEM NOVO" : x.q[1] === 0 ? "parou de comprar" : "" };
    });
    L.push(`Soma dos itens: efeito preço ${brl(linhas.reduce((s, l) => s + l.ep, 0))}, efeito quantidade ${brl(linhas.reduce((s, l) => s + l.eq, 0))}.`);
    const top = linhas.sort((x, y) => Math.abs(y.d) - Math.abs(x.d)).slice(0, 8);
    L.push("\nItens que mais mudaram:\n" + tabela(["produto", "descrição", "qtd ant", "qtd rec", "preço ant", "preço rec", "variação", "efeito preço", "efeito qtd", "obs"],
      top.map(l => [l.pr[0], l.pr[1], l.x.q[0].toFixed(1), l.x.q[1].toFixed(1), l.p0 == null ? "—" : l.p0.toFixed(2), l.p1 == null ? "—" : l.p1.toFixed(2),
        brl(l.d), brl(l.ep), brl(l.eq), l.obs]), [0, 0, 1, 1, 1, 1, 1, 1, 1, 0]));
    const fs = Object.entries(fo).map(([f, [a, r]]) => [D.fornecedores[f], a, r, r - a]).sort((x, y) => y[3] - x[3]).slice(0, 5);
    L.push("\nFornecedores (média mensal):\n" + tabela(["fornecedor", "razão social", "anterior", "recente", "variação"],
      fs.map(([f, a, r, d]) => [f[0], f[1], brl(a), brl(r), brl(d)]), [0, 0, 1, 1, 1]));
    L.push(`\nNo período recente: ${nc.s} itens sem solicitação, ${nc.h} fora do fornecedor homologado, ${brl(nc.a)} pagos acima da tabela.`);
    return L.join("\n");
  }

  function resumo_contrato({ contrato_id, meses = 3 } = {}) {
    const ic = contrato(contrato_id), n = Math.max(1, Math.min(12, Number(meses) || 3)), p = periodos(n, "");
    const R = new Set(p.rec.map(idxMes)), c = D.contratos[ic], real = {}, prev = {};
    for (const [cc, m, pr, , , v] of D.custos) if (cc === ic && R.has(m)) { const k = D.produtos[pr][2]; real[k] = (real[k] || 0) + v; }
    for (const [cc, m, k, v] of D.orcamento) if (cc === ic && R.has(m)) prev[k] = (prev[k] || 0) + v;
    const cats = [...new Set([...Object.keys(real), ...Object.keys(prev)])].map(Number).sort((a, b) => D.categorias[a].localeCompare(D.categorias[b]));
    const pt = Object.fromEntries((D.ponto || []).filter(r => r[0] === ic).map(r => [r[1], r]));
    const oc = Object.fromEntries(D.ocorrencias.filter(r => r[0] === ic).map(r => [r[1], r]));
    const ind = Object.fromEntries(D.indicadores.filter(r => r[0] === ic).map(r => [r[1], r]));
    const mens = D.quadro.filter(r => r[0] === ic).sort((a, b) => a[1] - b[1]).map(r => {
      const o = oc[r[1]] || [0, 0, 0, 0, 0], i = ind[r[1]] || [];
      const aus = o[2] + o[3];
      return [D.meta.meses[r[1]], r[2], r[3], r[4], aus, i[3] ?? "—", i[4] ?? "—", pt[r[1]] ? pt[r[1]][8].toFixed(2) : "—"];  // mesma conta de ponto_contrato
    });
    return [`${c[0]} ${c[1]} · ${c[2]} · ${c[3]}/${c[4]} · gestor ${c[5]}. ${F("ctr", "sup", "rh", "ope")}${p.aviso}`,
      `Postos previstos: ${c[6]}. Meta de SLA: ${c[7]}%. Reajuste: ${c[8]}.`,
      `\nCusto x orçamento, soma de ${p.rec[0]} a ${p.rec.at(-1)}:\n` + tabela(["categoria", "realizado", "previsto", "desvio %"],
        cats.map(k => [D.categorias[k], brl(real[k] || 0), brl(prev[k] || 0), pct(prev[k] ? ((real[k] || 0) / prev[k] - 1) * 100 : null)]), [0, 1, 1, 1]),
      "\nMês a mês (referência de absenteísmo: até 0,40 ausência por posto, mesma conta da ficha de presença):\n" +
        tabela(["mês", "ativos", "admitidos", "desligados", "ausências", "% no prazo", "satisfação", "ausências por posto"], mens, [0, 1, 1, 1, 1, 1, 1, 1])].join("\n");
  }

  function visao_geral({ mes = "" } = {}) {
    if (!mes) mes = periodos(1, "").rec[0];
    const im = idxMes(mes);
    if (im < 0) throw new Error(`Mês ${mes} fora da base. Meses disponíveis: ${D.meta.meses[0]} a ${D.meta.meses.at(-1)}.`);
    const real = {}, prev = {}, nc = { s: 0, h: 0, a: 0 };
    for (const [, m, pr, , , v, s, h, a] of D.custos) if (m === im) { const k = D.produtos[pr][2]; real[k] = (real[k] || 0) + v; nc.s += s; nc.h += h; nc.a += a; }
    for (const [, m, k, v] of D.orcamento) if (m === im) prev[k] = (prev[k] || 0) + v;
    const ativos = D.quadro.filter(r => r[1] === im).reduce((s, r) => s + r[2], 0);
    const total = Object.values(real).reduce((a, b) => a + b, 0), totPrev = Object.values(prev).reduce((a, b) => a + b, 0);
    const sla = D.indicadores.filter(r => r[1] === im && r[3] < D.contratos[r[0]][7]).sort((a, b) => a[3] - b[3]);
    return [`Mês ${mes}. ${F("sup", "ctr")}${mes === D.meta.incompleto ? " ATENÇÃO: mês incompleto." : ""}`,
      `Custo de materiais: ${brl(total)} | orçamento ${brl(totPrev)} | ativos ${ativos} | custo por ativo ${brl(total / ativos)}.`,
      `Compras sem solicitação: ${nc.s} itens. Fora do fornecedor homologado: ${nc.h} itens. Pago acima da tabela: ${brl(nc.a)}.`,
      (() => { const e = (D.estoque_total || []).filter(r => r[1] === im); return `Estoque nos almoxarifados (ativo, fora do lucro): ${brl(e.reduce((t, r) => t + r[3], 0))} em ${new Set(e.map(r => r[0])).size} contratos.`; })(),
      "\nPor categoria:\n" + tabela(["categoria", "realizado", "previsto", "desvio %"],
        D.categorias.map((c, k) => [c, brl(real[k] || 0), brl(prev[k] || 0), pct(prev[k] ? ((real[k] || 0) / prev[k] - 1) * 100 : null)]), [0, 1, 1, 1]),
      `\nContratos abaixo da meta de SLA (${sla.length}):\n` + (sla.length ? tabela(["contrato", "cliente", "% no prazo", "meta"],
        sla.slice(0, 10).map(r => [D.contratos[r[0]][0], D.contratos[r[0]][1], r[3], D.contratos[r[0]][7]]), [0, 0, 1, 1]) : "nenhum")].join("\n");
  }

  /* ---------------------------------------------------------- consumo x Anexo I (cláusula 5) */
  function consumo_vs_anexo({ contrato_id, meses = 3 } = {}) {
    const ic = contrato(contrato_id), n = Math.max(1, Math.min(6, Number(meses) || 3)), p = periodos(n, ""), R = new Set(p.rec.map(idxMes)), c = D.contratos[ic];
    const prev = Object.fromEntries(D.anexo.filter(r => r[0] === ic).map(r => [r[1], r[2]])), q = {};
    for (const [cc, m, pr, , qt] of D.custos) if (cc === ic && R.has(m)) q[pr] = (q[pr] || 0) + qt / n;
    const linhas = [...new Set([...Object.keys(prev), ...Object.keys(q)])].map(Number).map(pr => {
      const a = prev[pr], r = q[pr] || 0, d = a ? (r / a - 1) * 100 : null;
      return { pr, a, r, d, st: a == null ? "FORA DO ANEXO" : d > 10 ? "ACIMA DA TOLERÂNCIA" : d < -10 ? "abaixo" : "ok" };
    }).filter(l => l.r > 0 || l.a).sort((x, y) => (y.a == null) - (x.a == null) || (y.d ?? 0) - (x.d ?? 0));
    const fora = linhas.filter(l => l.st !== "ok" && l.st !== "abaixo");
    return `${c[0]} ${c[1]} · consumo médio mensal de ${p.rec[0]} a ${p.rec.at(-1)} contra o Anexo I (cláusula 5 tolera até 10%).${p.aviso} ${F("sup", "ctr")}\n` +
      `${fora.length} itens acima da tolerância ou fora do anexo.\n\n` +
      tabela(["produto", "descrição", "previsto/mês", "realizado/mês", "desvio", "situação"],
        linhas.slice(0, 20).map(l => [D.produtos[l.pr][0], D.produtos[l.pr][1], l.a == null ? "—" : String(l.a), l.r.toFixed(1).replace(".", ","), pct(l.d), l.st]), [0, 0, 1, 1, 1, 0]);
  }

  /* ---------------------------------------------------------- resultado financeiro */
  const pp = v => (v == null || !isFinite(v)) ? "—" : v.toFixed(1).replace(".", ",") + "%";
  /* financeiro: [c, m, fat. contratado, reajuste, glosa, fat. real, postos, custo MO, cobertura, custo materiais, lucro real, meta,
     salários e encargos, VR, transporte, impostos, lucro do contrato, despesas da sede, VA,
     materiais: limpeza, uniformes, EPIs, ferramentas e utensílios, outros] */
  const lucroPct = r => r[5] ? r[10] / r[5] * 100 : 0, bateu = r => r[10] >= r[11];
  function ranking_lucro({ mes = "", meses = 3 } = {}) {
    const n = Math.max(1, Math.min(6, Number(meses) || 3)), p = periodos(n, "");
    if (!mes) mes = p.rec.at(-1);
    const im = idxMes(mes);
    if (im < 0) throw new Error(`Mês ${mes} fora da base.`);
    const doMes = D.financeiro.filter(r => r[1] === im);
    const A = new Set(p.ant.map(idxMes)), R = new Set(p.rec.map(idxMes)), s = {};
    for (const r of D.financeiro) { const per = R.has(r[1]) ? 1 : A.has(r[1]) ? 0 : -1; if (per < 0) continue;
      const x = (s[r[0]] = s[r[0]] || [0, 0, 0, 0]); x[per * 2] += r[10]; x[per * 2 + 1] += r[5]; }
    const queda = Object.entries(s).map(([c, x]) => ({ c: +c, d: (x[2] / x[3] - x[0] / x[1]) * 100 })).sort((a, b) => a.d - b.d).slice(0, 5);
    const soma = k => doMes.reduce((t, r) => t + r[k], 0), fr = soma(5), lr = soma(10);
    const fmt = l => tabela(["contrato", "cliente", "faturamento real", "lucro real", "lucro %", "meta %", "bateu a meta", "diferença da meta"],
      l.map(r => [D.contratos[r[0]][0], D.contratos[r[0]][1], brl(r[5]), brl(r[10]), pp(lucroPct(r)), pp(D.contratos[r[0]][13]), bateu(r) ? "Sim" : "Não", brl(r[10] - r[11])]), [0, 0, 1, 1, 1, 1, 0, 1]);
    const porPct = doMes.slice().sort((a, b) => lucroPct(a) - lucroPct(b));
    return [`Resultado de ${mes}.${mes === D.meta.incompleto ? " ATENÇÃO: mês incompleto." : p.aviso} ${F("cont", "rh", "sup", "ctr")}`,
      "Faturamento real = faturamento contratado + reajuste - glosa. Lucro do contrato = faturamento real - impostos (ISS + PIS/COFINS) - mão de obra - materiais. Lucro real = lucro do contrato - despesas da sede (4,5%).",
      `Carteira: faturamento real ${brl(fr)} (reajustes ${brl(soma(3))}, glosas ${brl(soma(4))}), lucro real ${brl(lr)} (${pp(lr / fr * 100)}), meta ${brl(soma(11))}.`,
      `Bateram a meta de lucro: ${doMes.filter(bateu).length} de ${doMes.length}. Com prejuízo: ${doMes.filter(r => r[10] < 0).length}. Lucro real abaixo de 3% (crítico): ${doMes.filter(r => lucroPct(r) < 3).length}.`,
      "\nPiores lucros (% do faturamento real):\n" + fmt(porPct.slice(0, 8)),
      "\nMaiores distâncias abaixo da meta (R$):\n" + fmt(doMes.filter(r => !bateu(r)).sort((a, b) => (a[10] - a[11]) - (b[10] - b[11])).slice(0, 5)),
      (() => { const comp = new Set(D.meta.meses.map((m, i) => i).filter(i => D.meta.meses[i] !== D.meta.incompleto && i <= im)), nb = {};
        for (const r of D.financeiro) if (comp.has(r[1]) && bateu(r)) nb[r[0]] = (nb[r[0]] || 0) + 1;
        const ab = doMes.filter(r => !bateu(r)).sort((a, b) => (a[10] - a[11]) - (b[10] - b[11]));
        return `\nTodos os que não bateram a meta em ${mes} (${ab.length}), do maior para o menor déficit. "meses que bateu" conta os meses completos até ${mes}:\n` +
          tabela(["contrato", "cliente", "lucro %", "meta %", "faltou", "meses que bateu"], ab.map(r => [D.contratos[r[0]][0], D.contratos[r[0]][1], pp(lucroPct(r)), pp(D.contratos[r[0]][13]), brl(r[11] - r[10]), `${nb[r[0]] || 0} de ${comp.size}`]), [0, 0, 1, 1, 1, 1]); })(),
      "\nMelhores lucros:\n" + fmt(porPct.slice().reverse().slice(0, 5)),
      (() => { const gl = doMes.filter(r => r[4] > 0).sort((a, b) => b[4] - a[4]);
        const modelo = { A: "A (2% após 2 meses)", B: "B (escalonada até 5%)", C: "C (3% após 3 meses)", D: "D (sem glosa)" };
        return `\nGlosas no mês: ${gl.length} contratos, total ${brl(gl.reduce((t, r) => t + r[4], 0))}.\n` + (gl.length ? tabela(["contrato", "cliente", "glosa", "% do faturamento", "modelo da cláusula 6"],
          gl.slice(0, 8).map(r => [D.contratos[r[0]][0], D.contratos[r[0]][1], brl(r[4]), pp(r[4] / (r[2] + r[3]) * 100), modelo[D.contratos[r[0]][10]] || D.contratos[r[0]][10]]), [0, 0, 1, 1, 0]) : "nenhuma"); })(),
      `\nMaiores quedas de lucro em pontos percentuais (${p.rec[0]} a ${p.rec.at(-1)} contra ${p.ant[0]} a ${p.ant.at(-1)}):\n` +
        tabela(["contrato", "cliente", "variação p.p."], queda.map(q => [D.contratos[q.c][0], D.contratos[q.c][1], q.d.toFixed(1).replace(".", ",")]), [0, 0, 1])].join("\n");
  }
  /* ---------------------------------------------------------- Controladoria: decomposição da carteira */
  function decomposicao_carteira({ mes = "" } = {}) {
    const p = periodos(3, ""); if (!mes) mes = p.rec.at(-1);
    const im = idxMes(mes); if (im < 0) throw new Error(`Mês ${mes} fora da base.`);
    const doMes = D.financeiro.filter(r => r[1] === im);
    const sla = Object.fromEntries(D.indicadores.filter(r => r[1] === im).map(r => [r[0], r[3]]));
    const grupos = [["Todos", doMes], ["Bateram a meta", doMes.filter(bateu)], ["Não bateram a meta", doMes.filter(r => !bateu(r))]];
    const soma = (l, f) => l.reduce((t, r) => t + f(r), 0);
    const linhas = [["Faturamento real (média por contrato)", r => r[5]], ["Impostos (ISS + PIS/COFINS)", r => r[15]], ["Despesas da sede", r => r[17]],
      ["Mão de obra total", r => r[7]], ["  Salários e encargos", r => r[12]], ["  VR + VA + transporte", r => r[13] + r[18] + r[14]],
      ["  Cobertura de faltas", r => r[8]], ["  Horas extras", r => r[24]], ["  Provisão de rescisão", r => r[25]], ["Materiais", r => r[9]],
      ["Glosa", r => r[4]], ["Lucro real", r => r[10]], ["Meta de lucro", r => r[11]]];
    const cab = ["% do faturamento real", ...grupos.map(g => `${g[0]} (${g[1].length})`)];
    const corpo = linhas.map(([nome, f], i) => [nome, ...grupos.map(([, l]) => i === 0 ? brl(soma(l, f) / Math.max(l.length, 1)) : pp(soma(l, f) / Math.max(soma(l, r => r[5]), 1) * 100))]);
    const med = l => { const v = l.map(lucroPct).sort((a, b) => a - b); return v.length ? (v[(v.length - 1) >> 1] + v[v.length >> 1]) / 2 : null; };
    const faixas = [["prejuízo (<0%)", r => lucroPct(r) < 0], ["0% a 3%", r => lucroPct(r) >= 0 && lucroPct(r) < 3], ["3% a 6%", r => lucroPct(r) >= 3 && lucroPct(r) < 6],
      ["6% a 8%", r => lucroPct(r) >= 6 && lucroPct(r) < 8], ["8% ou mais", r => lucroPct(r) >= 8]];
    const nb = grupos[2][1], extras = soma(nb, r => r[8] + r[24] + r[25]) / Math.max(soma(nb, r => r[5]), 1) * 100;
    const slaAb = l => l.filter(r => sla[r[0]] != null && sla[r[0]] < D.contratos[r[0]][7]).length;
    const deficit = soma(nb, r => r[11] - r[10]), pgl = nb.filter(r => r[4] > 0).length;
    return [`Decomposição da carteira em ${mes}.${mes === D.meta.incompleto ? " ATENÇÃO: mês incompleto." : ""} ${F("cont", "rh", "sup", "ope")}`,
      `Mediana do lucro real: ${pp(med(doMes))} do faturamento (todos); ${pp(med(grupos[1][1]))} (bateram); ${pp(med(nb))} (não bateram).`,
      "\nContratos por faixa de lucro real:\n" + tabela(["faixa", "contratos"], faixas.map(([n, f]) => [n, String(doMes.filter(f).length)]), [0, 1]),
      "\nEstrutura de custo, em % do faturamento real:\n" + tabela(cab, corpo, [0, 1, 1, 1]),
      `\nSoma dos déficits individuais dos que não bateram a meta (sem compensar com o excedente de quem bateu): ${brl(deficit)}. Cobertura de faltas + horas extras + provisão de rescisão (itens que a planilha de preço não prevê) consomem ${pp(extras)} do faturamento deles.`,
      `Com SLA abaixo da meta: ${slaAb(grupos[1][1])} dos que bateram e ${slaAb(nb)} dos que não bateram. Com glosa no mês: ${pgl} dos que não bateram.`,
      `Leitura: se a estrutura de custo dos que não bateram a meta é parecida com a dos que bateram, o problema é formação de preço (preço fixo e custo variável); se os extras ou a glosa estão concentrados em poucos contratos, é operação.`].join("\n");
  }

  function resultado_contrato({ contrato_id } = {}) {
    const ic = contrato(contrato_id), c = D.contratos[ic];
    const fs = D.financeiro.filter(r => r[0] === ic).sort((a, b) => a[1] - b[1]);
    const comp = fs.filter(r => D.meta.meses[r[1]] !== D.meta.incompleto);
    const linhas = fs.map(r => [D.meta.meses[r[1]], brl(r[2]), brl(r[3]), brl(r[4]), brl(r[5]), String(r[6]), brl(r[6] ? r[5] / r[6] : 0), brl(r[15]),
      brl(r[12]), brl(r[13]), brl(r[18]), brl(r[14]), brl(r[8]), brl(r[24]), brl(r[25]), brl(r[7]), brl(r[19]), brl(r[20]), brl(r[21]), brl(r[22]), brl(r[23]), brl(r[9]), brl(r[16]), brl(r[17]), brl(r[10]), pp(lucroPct(r)), brl(r[11]), bateu(r) ? "Sim" : "Não"]);
    return `${c[0]} ${c[1]} · conta mensal do contrato. ${F("cont", "rh", "sup")} ${D.meta.incompleto} está incompleto (valores proporcionais ao corte).\n` +
      `Regras deste contrato: faturamento contratado ${brl(c[9])}/mês, reajuste pelo ${c[8]} no mês ${c[14]} (cláusula 4); glosa modelo ${c[10]}, meta de SLA ${c[7]}% (cláusula 6); fator de encargos ${String(c[11]).replace(".", ",")}, cobertura de faltas com adicional de ${c[12]}%, ISS ${pp(c[23])} + PIS/COFINS 5,5%, despesas da sede 4,5%, meta de lucro real ${pp(c[13])} do faturamento (Anexo II). Leia o contrato com buscar_documentos para o texto exato.\n` +
      `Bateu a meta de lucro em ${comp.filter(bateu).length} de ${comp.length} meses completos. Custo de mão de obra = salários e encargos + VR + VA + transporte + cobertura de faltas + horas extras + provisão de rescisão. Custo de materiais = limpeza (químicos e descartáveis) + uniformes + EPIs + ferramentas e utensílios (rodos, vassouras, mops, baldes, panos, esponjas) + outros (copa, manutenção, jardinagem). Lucro do contrato = faturamento real - impostos - mão de obra - materiais. Lucro real = lucro do contrato - despesas da sede.\n\n` +
      tabela(["mês", "fat. contratado", "reajuste", "glosa", "faturamento real", "postos", "ticket médio real", "impostos", "salários e encargos", "VR", "VA", "transporte", "cobertura faltas", "horas extras", "provisão de rescisão", "custo mão de obra", "mat. limpeza", "uniformes", "EPIs", "ferramentas e utensílios", "outros materiais", "custo materiais", "lucro do contrato", "despesas da sede", "lucro real", "lucro %", "meta de lucro", "bateu a meta"],
        linhas, [0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0]);
  }


  /* ---------------------------------------------------------- RH: ficha de presença e movimentação */
  function ponto_contrato({ contrato_id } = {}) {
    const ic = contrato(contrato_id), c = D.contratos[ic];
    const ps = (D.ponto || []).filter(r => r[0] === ic).sort((a, b) => a[1] - b[1]);
    if (!ps.length) return `${c[0]} ${c[1]}: sem ficha de presença na base.`;
    const linhas = ps.map(r => [D.meta.meses[r[1]], String(r[2]), String(r[3]), String(r[4]), String(r[5]),
      String(r[6]), brl(r[7]), brl((D.financeiro.find(f => f[0] === ic && f[1] === r[1]) || [])[24] || 0), r[8].toFixed(2).replace(".", ","), r[8] > 0.4 ? "acima da referência" : "ok"]);
    const comp = ps.filter(r => D.meta.meses[r[1]] !== D.meta.incompleto);
    const media = comp.reduce((t, r) => t + r[8], 0) / Math.max(comp.length, 1);
    const ult = comp.at(-1), prim = comp.slice(0, 6);
    const base6 = prim.reduce((t, r) => t + r[8], 0) / Math.max(prim.length, 1);
    return `${c[0]} ${c[1]} · ficha de presença por mês. ${F("rh")}\n` +
      `Referência do manual operacional: 0,40 ausência (falta + atestado) por posto por mês. Acima disso o contrato entra em plano de ação.\n` +
      `Média do período: ${media.toFixed(2).replace(".", ",")} por posto. Primeiros 6 meses: ${base6.toFixed(2).replace(".", ",")}. Último mês completo (${D.meta.meses[ult[1]]}): ${ult[8].toFixed(2).replace(".", ",")}.\n` +
      `O valor das horas extras do ponto é antes dos encargos; o custo que entra na conta do contrato (resultado_contrato) é esse valor multiplicado pelo fator de encargos do contrato (ex.: 1,76 no C001), por isso os dois números diferem e são a mesma coisa. Hora extra entra no custo de mão de obra com encargos; a cobertura por folguista entra à parte, como cobertura de faltas.\n\n` +
      tabela(["mês", "colaboradores", "faltas", "atestados", "atrasos", "horas extras", "valor das horas extras (sem encargos)", "custo na conta do contrato (com encargos)", "ausências por posto", "situação"],
        linhas, [0, 1, 1, 1, 1, 1, 1, 1, 1, 0]);
  }

  function movimentacao_contrato({ contrato_id } = {}) {
    const ic = contrato(contrato_id), c = D.contratos[ic];
    const ms = (D.movimentacao || []).filter(r => r[0] === ic).sort((a, b) => a[1] - b[1]);
    if (!ms.length) return `${c[0]} ${c[1]}: sem movimentação na base.`;
    const comp = ms.filter(r => D.meta.meses[r[1]] !== D.meta.incompleto);
    const tot = k => comp.reduce((t, r) => t + r[k], 0);
    const prov = (D.financeiro || []).filter(r => r[0] === ic && D.meta.meses[r[1]] !== D.meta.incompleto)
      .reduce((t, r) => t + r[25], 0);
    const real = tot(8);
    const linhas = ms.map(r => [D.meta.meses[r[1]], String(r[2]), String(r[3]), String(r[4]), String(r[5]),
      pp(r[6]), String(r[7]), brl(r[8])]);
    const lote = ms.filter(r => r[4] >= Math.max(5, r[2] * .1));
    return `${c[0]} ${c[1]} · movimentação de pessoal por mês. ${F("rh")}\n` +
      `Turnover médio dos meses completos: ${pp(comp.reduce((t, r) => t + r[6], 0) / comp.length)} ao mês. ` +
      `No período: ${tot(3)} admissões e ${tot(4)} desligamentos.\n` +
      `Custo de rescisão realizado: ${brl(real)}. Provisão lançada na conta do contrato: ${brl(prov)} ` +
      `(${prov >= real ? "cobre" : "não cobre"} o realizado, diferença de ${brl(Math.abs(prov - real))}).\n` +
      (lote.length ? `Atenção: ${lote.map(r => `${D.meta.meses[r[1]]} com ${r[4]} desligamentos`).join("; ")}. ` +
        `Saída em lote costuma ser redução de escopo e exige termo aditivo (veja aditivos_contrato).\n` : "") + "\n" +
      tabela(["mês", "quadro inicial", "admitidos", "desligados", "quadro final", "turnover", "rescisões", "custo de rescisão"],
        linhas, [0, 1, 1, 1, 1, 1, 1, 1]);
  }

  function pendencias_rh({ contrato_id } = {}) {
    const P = D.pendencias_rh || [];
    if (!P.length) return "Sem pendências de RH na base.";
    if (contrato_id) {
      const ic = contrato(contrato_id), c = D.contratos[ic], r = P.find(x => x[0] === ic);
      if (!r) return `${c[0]} ${c[1]}: sem pendências registradas.`;
      return `${c[0]} ${c[1]} · pendências de RH, posição em ${D.meta.corte.split('-').reverse().join('/')} (data de corte). ${F("rh")}\n` +
        `Férias vencidas (passaram do limite de 12 meses para gozar, pagas em dobro): ${r[1]}\n` +
        `ASO periódico vencido: ${r[2]}\n` +
        `Reciclagem de treinamento vencida (NR-06, NR-10, NR-35, brigada): ${r[3]}\n` +
        `Vagas em aberto (previsto na cláusula 3 menos ativos): ${r[4]}\n` +
        `Regras: política de férias e procedimento de admissão e desligamento, em 20_rh/documentos.`;
    }
    const soma = k => P.reduce((t, r) => t + r[k], 0);
    const top = (k, nome) => P.filter(r => r[k] > 0).sort((a, b) => b[k] - a[k]).slice(0, 5)
      .map(r => `${D.contratos[r[0]][0]} ${D.contratos[r[0]][1]} (${r[k]})`).join("; ") || "nenhum";
    return `Pendências de RH na carteira. Posição em ${D.meta.corte.split('-').reverse().join('/')} (data de corte dos dados). ${F("rh")}\n` +
      `Férias vencidas: ${soma(1)} colaboradores. Piores: ${top(1)}.\n` +
      `ASO periódico vencido: ${soma(2)}. Piores: ${top(2)}.\n` +
      `Reciclagem vencida: ${soma(3)}. Piores: ${top(3)}.\n` +
      `Vagas em aberto: ${soma(4)}. Piores: ${top(4)}.\n` +
      `Cada uma dessas pendências é risco trabalhista ou de SLA: férias vencidas custam em dobro, ASO vencido impede o posto e vaga aberta vira cobertura ou chamado fora do prazo.\n\n` +
      `Todos os contratos com alguma pendência (ordenados pelo total de férias + ASO + reciclagem; os demais contratos não têm pendência):\n` +
      tabela(["contrato", "cliente", "férias vencidas", "ASO vencido", "reciclagem vencida", "vagas em aberto", "total (férias+ASO+reciclagem)"],
        P.filter(r => r[1] + r[2] + r[3] + r[4] > 0).sort((a, b) => (b[1] + b[2] + b[3]) - (a[1] + a[2] + a[3]))
          .map(r => [D.contratos[r[0]][0], D.contratos[r[0]][1], r[1], r[2], r[3], r[4], r[1] + r[2] + r[3]]), [0, 0, 1, 1, 1, 1, 1]);
  }


  /* ---------------------------------------------------------- Contratos: vencimentos e prorrogações */
  const dBR = s => s ? s.split("-").reverse().join("/") : "—";
  const dias = (a, b) => Math.round((Date.parse(b) - Date.parse(a)) / 864e5);
  const saude = ic => {   // SLA, glosa e lucro do último mês completo
    const im = idxMes(periodos(1, "").rec[0]);
    const f = D.financeiro.find(r => r[0] === ic && r[1] === im), i = D.indicadores.find(r => r[0] === ic && r[1] === im);
    return { mes: D.meta.meses[im], sla: i ? i[3] : null, meta: D.contratos[ic][7], glosa: f ? f[4] : 0,
      lucro: f && f[5] ? f[10] / f[5] * 100 : null, metaLucro: D.contratos[ic][13] };
  };
  const cicloAtual = ic => (D.ciclos || []).filter(r => r[0] === ic).sort((a, b) => a[1] - b[1]).at(-1);

  function vencimentos_carteira({ dias_limite = 120 } = {}) {
    const lim = Math.max(1, Math.min(400, Number(dias_limite) || 120)), corte = D.meta.corte;
    const L = (D.ciclos || []).filter(r => r[1] === cicloAtual(r[0])[1]).map(r => ({ r, ic: r[0], d: dias(corte, r[3]) }))
      .filter(x => x.d >= 0 && x.d <= lim).sort((a, b) => a.d - b.d);
    const rec = x => D.financeiro.filter(f => f[0] === x.ic && f[1] === idxMes(periodos(1, "").rec[0]))[0];
    const fat = x => { const f = rec(x); return f ? f[5] : D.contratos[x.ic][9] || 0; };
    const linhas = L.map(x => { const c = D.contratos[x.ic], h = saude(x.ic);
      return [c[0], c[1], dBR(x.r[3]), x.d, x.r[6], x.r[7] ? dBR(x.r[7]) : "—", pp(h.sla), pp(h.lucro), brl(fat(x))]; });
    const total = L.reduce((t, x) => t + fat(x), 0);
    const atras = L.filter(x => x.r[6] === "Aceite atrasado"), risco = L.filter(x => x.r[6] === "Em risco");
    const aberto = L.filter(x => ["Aceite atrasado", "Aguardando resposta", "Em risco", "Aceite a solicitar"].includes(x.r[6]));
    const fmt = a => a.map(x => `${D.contratos[x.ic][0]} ${D.contratos[x.ic][1]} (${x.d} dias)`).join("; ") || "nenhum";
    const tp = [1, 5, 10].map(a => `${a} ${a === 1 ? "ano (emergencial)" : "anos"}: ${D.ciclos ? new Set(D.ciclos.filter(r => r[4] === a).map(r => r[0])).size : 0}`).join(" | ");
    return `Vencimentos nos próximos ${lim} dias (posição em ${dBR(corte)}). ${F("ctr", "cont")}\n` +
      `Prazos da carteira: ${tp}. Todo contrato vence a cada aniversário; o Comercial pede o aceite 90 dias antes, o cliente responde em 30 dias e o silêncio até o vencimento encerra o contrato.\n` +
      `Contratos que vencem: ${L.length}. Faturamento mensal sob renovação (último mês completo): ${brl(total)}.\n\n` +
      (L.length ? tabela(["contrato", "cliente", "vencimento", "dias", "situação do aceite", "aceite pedido em", "SLA", "lucro", "faturamento mês"], linhas, [0, 0, 0, 1, 0, 0, 1, 1, 1]) : "nenhum vencimento na janela.") +
      `\n\nALERTAS\nAceite atrasado (janela de 90 dias já aberta e o Comercial não pediu): ${fmt(atras)}\nCliente em risco: ${fmt(risco)}\n` +
      `Receita em risco (aceite em aberto, atrasado ou cliente em risco): ${brl(aberto.reduce((t, x) => t + fat(x), 0))} por mês.`;
  }

  function renovacao_contrato({ contrato_id } = {}) {
    const ic = contrato(contrato_id), c = D.contratos[ic], cl = (D.ciclos || []).filter(r => r[0] === ic).sort((a, b) => a[1] - b[1]);
    const a = cl.at(-1), corte = D.meta.corte, h = saude(ic), d = dias(corte, a[3]);
    const ad = (D.aditivos || []).filter(r => r[0] === ic);
    const hc = (D.headcount || []).filter(r => r[0] === ic), im = Math.max(...hc.map(r => r[2]));
    const dif = hc.filter(r => r[2] === im).reduce((t, r) => t + r[4] - r[3], 0);
    const pend = [];
    if (h.sla != null && h.sla < h.meta) pend.push(`SLA ${pp(h.sla)} abaixo da meta de ${h.meta}% (glosa de ${brl(h.glosa)} no mês)`);
    if (h.lucro != null && h.lucro < h.metaLucro) pend.push(`lucro real de ${pp(h.lucro)} abaixo da meta de ${pp(h.metaLucro)}: revisar preço antes da proposta`);
    if (Math.abs(dif) >= 3 && !ad.length) pend.push(`quadro ${dif > 0 ? "acima" : "abaixo"} do previsto em ${Math.abs(dif)} postos sem termo aditivo: regularizar antes de pedir o aceite`);
    return `${c[0]} ${c[1]} · vencimentos e prorrogações. ${F("ctr", "cont")}\n` +
      `Prazo total: ${a[4]} ${a[4] === 1 ? "ano (contrato emergencial)" : "anos"}, de ${dBR(cl[0][2])} a ${dBR(a[5])}. Ciclo atual: ${a[1]}º ano, vence em ${dBR(a[3])} (${d} dias).\n` +
      `Situação do aceite: ${a[6]}.` + (a[7] ? ` Pedido em ${dBR(a[7])}, resposta até ${dBR(a[8])}.` : "") +
      (a[9] ? ` Resposta do cliente: ${a[9]}${a[10] ? " em " + dBR(a[10]) : ""}.` : "") + (a[11] !== "" ? ` Reajuste proposto: ${pp(a[11])}.` : "") +
      (a[12] ? ` Motivo de risco: ${a[12]}.` : "") + (a[13] ? `\nObservação: ${a[13]}` : "") + "\n" +
      `\nSaúde do contrato em ${h.mes}: SLA ${pp(h.sla)} (meta ${h.meta}%), glosa ${brl(h.glosa)}, lucro real ${pp(h.lucro)} (meta ${pp(h.metaLucro)}).\n` +
      (d <= 120 ? (pend.length ? `O que o Comercial precisa resolver antes de pedir a prorrogação:\n- ${pend.join("\n- ")}\n` : "Sem pendência que bloqueie o pedido de aceite.\n") : "Fora da janela de 120 dias: nada a decidir agora.\n") +
      `\nHistórico de ciclos:\n` + tabela(["ciclo", "início", "vencimento", "situação", "pedido em", "resposta", "reajuste"],
        cl.map(r => [r[1], dBR(r[2]), dBR(r[3]), r[6], r[7] ? dBR(r[7]) : "—", r[10] ? dBR(r[10]) : "—", r[11] !== "" ? pp(r[11]) : "—"]), [1, 0, 0, 0, 0, 0, 1]);
  }

  /* ---------------------------------------------------------- Contratos: quadro × previsto e aditivos */
  function aditivos_contrato({ contrato_id } = {}) {
    const ic = contrato(contrato_id), c = D.contratos[ic];
    const ad = (D.aditivos || []).filter(r => r[0] === ic);
    const hc = (D.headcount || []).filter(r => r[0] === ic);
    const meses = [...new Set(hc.map(r => r[2]))].sort((a, b) => a - b);
    const porMes = meses.map(m => {
      const l = hc.filter(r => r[2] === m);
      return { m, prev: l.reduce((t, r) => t + r[3], 0), ativo: l.reduce((t, r) => t + r[4], 0) };
    });
    const ult = porMes.at(-1), dif = ult ? ult.ativo - ult.prev : 0;
    const porCargo = ult ? hc.filter(r => r[2] === ult.m && r[4] !== r[3])
      .map(r => `${r[1]}: previsto ${r[3]}, ativo ${r[4]}`).join("; ") : "";
    return `${c[0]} ${c[1]} · quadro previsto (cláusula 3) × ativo e termos aditivos. ${F("ctr", "rh")}\n` +
      `Previsto no contrato: ${c[6]} postos.\n` +
      porMes.map(x => `${D.meta.meses[x.m]}: previsto ${x.prev}, ativo ${x.ativo} (${x.ativo - x.prev >= 0 ? "+" : ""}${x.ativo - x.prev})`).join("\n") + "\n" +
      (porCargo ? `Diferença por cargo no último mês: ${porCargo}\n` : "") +
      `\nTermos aditivos deste contrato: ${ad.length}\n` +
      (ad.length ? tabela(["número", "data", "tipo", "impacto no faturamento", "% "],
        ad.map(r => [r[1], r[2], r[3], brl(r[5]), pp(r[4])]), [0, 0, 0, 1, 1]) : "nenhum registrado.\n") +
      (Math.abs(dif) >= 3 && !ad.length
        ? `\nALERTA: o quadro ativo está ${dif > 0 ? "acima" : "abaixo"} do previsto em ${Math.abs(dif)} postos e NÃO existe termo aditivo. ` +
          `Pela política comercial, toda mudança de quadro exige aditivo antes da execução: ${dif > 0
            ? "a Nimbus paga a folha sem faturar."
            : "a Nimbus fatura um serviço que não presta, e o cliente pode pedir devolução."}`
        : "");
  }

  /* ---------------------------------------------------------- Operações: chamados por tipo */
  function chamados_contrato({ contrato_id, mes } = {}) {
    const ic = contrato(contrato_id), c = D.contratos[ic];
    const M = D.meta.meses, m = mes || M.filter(x => x !== D.meta.incompleto).at(-1), im = M.indexOf(m);
    const l = (D.chamados || []).filter(r => r[0] === ic && r[1] === im);
    if (!l.length) return `${c[0]} ${c[1]}: sem chamados em ${m}.`;
    const tot = l.reduce((t, r) => t + r[3], 0), ok = l.reduce((t, r) => t + r[4], 0);
    const linhas = l.sort((a, b) => b[3] - a[3]).map(r => [D.tipos_chamado[r[2]], String(r[3]),
      String(r[4]), String(r[3] - r[4]), pp(r[4] / r[3] * 100)]);
    const serie = [...new Set((D.chamados || []).filter(r => r[0] === ic).map(r => r[1]))].sort((a, b) => a - b)
      .map(i => { const x = (D.chamados || []).filter(r => r[0] === ic && r[1] === i);
        const t = x.reduce((s, r) => s + r[3], 0), o = x.reduce((s, r) => s + r[4], 0);
        return `${M[i]}: ${pp(o / t * 100)}`; }).join(" · ");
    return `${c[0]} ${c[1]} · chamados em ${m}. ${F("ope")}\n` +
      `Total ${tot}, no prazo ${ok} (${pp(ok / tot * 100)}). Meta do contrato (cláusula 6): ${c[7]}%.\n` +
      `Prazos por prioridade: alta 4h, média 24h, baixa 72h. Posto descoberto por mais de um turno conta como fora do prazo.\n` +
      `Percentual no prazo mês a mês: ${serie}\n\n` +
      tabela(["tipo", "chamados", "no prazo", "fora do prazo", "% no prazo"], linhas, [0, 1, 1, 1, 1]);
  }

  /* ---------------------------------------------------------- Suprimentos: inventário */
  function inventario_contrato({ contrato_id } = {}) {
    const IV = D.inventario || [];
    if (!IV.length) return "Sem inventário na base.";
    const M = D.meta.meses;
    if (!contrato_id) {
      const ult = M.filter(x => x !== D.meta.incompleto).at(-1), iu = M.indexOf(ult);
      const porCt = {};
      IV.filter(r => r[1] === iu).forEach(r => { porCt[r[0]] = porCt[r[0]] || { s: 0, c: 0 }; porCt[r[0]].s += r[3]; porCt[r[0]].c += r[4]; });
      const lista = Object.entries(porCt).map(([k, v]) => ({ k: +k, d: v.c - v.s, p: v.s ? (v.c - v.s) / v.s * 100 : 0 }))
        .filter(x => Math.abs(x.p) > 2).sort((a, b) => Math.abs(b.d) - Math.abs(a.d)).slice(0, 10);
      return `Inventário do almoxarifado em ${ult}. ${F("sup")}\n` +
        `Tolerância do procedimento de inventário: 2% do valor contado. Acima disso, o gestor justifica e o PCM reconta.\n` +
        `Contratos fora da tolerância: ${lista.length}.\n\n` +
        tabela(["contrato", "cliente", "divergência", "% do saldo"],
          lista.map(x => [D.contratos[x.k][0], D.contratos[x.k][1], brl(x.d), pp(x.p)]), [0, 0, 1, 1]);
    }
    const ic = contrato(contrato_id), c = D.contratos[ic];
    const l = IV.filter(r => r[0] === ic).sort((a, b) => a[1] - b[1] || (a[2] > b[2] ? 1 : -1));
    if (!l.length) return `${c[0]} ${c[1]}: não tem almoxarifado no local, então não há inventário.`;
    return `${c[0]} ${c[1]} · inventário mensal por categoria. ${F("sup")}\n` +
      `Tolerância: 2%. Duas contagens seguidas fora da tolerância viram auditoria do PCM.\n\n` +
      tabela(["mês", "categoria", "saldo do sistema", "saldo contado", "divergência %", "situação"],
        l.map(r => [M[r[1]], r[2], brl(r[3]), brl(r[4]), pp(r[5]), Math.abs(r[5]) <= 2 ? "dentro" : "ACIMA"]),
        [0, 0, 1, 1, 1, 0]);
  }

  /* ---------------------------------------------------------- Controladoria: contas a receber */
  function contas_a_receber({ contrato_id } = {}) {
    const R = D.receber || [];
    if (!R.length) return "Sem contas a receber na base.";
    const M = D.meta.meses, S = D.situacoes_receber || [];
    const fmt = l => tabela(["mês de competência", "valor", "dias de atraso", "situação"],
      l.map(r => [M[r[1]], brl(r[2]), String(r[3]), S[r[4]]]), [0, 1, 1, 0]);
    if (contrato_id) {
      const ic = contrato(contrato_id), c = D.contratos[ic];
      const l = R.filter(r => r[0] === ic).sort((a, b) => a[1] - b[1]);
      const atraso = l.filter(r => r[3] > 0);
      return `${c[0]} ${c[1]} · títulos emitidos. ${F("cont")}\n` +
        `Em atraso ou atrasados no recebimento: ${atraso.length} de ${l.length} títulos. ` +
        `Atraso médio: ${(atraso.reduce((t, r) => t + r[3], 0) / Math.max(atraso.length, 1)).toFixed(0)} dias.\n\n` + fmt(l);
    }
    const abertos = R.filter(r => S[r[4]] !== "Recebido").sort((a, b) => b[3] - a[3]);
    const valor = abertos.reduce((t, r) => t + r[2], 0);
    return `Contas a receber da carteira. ${F("cont")}\n` +
      `Títulos em aberto ou atrasados: ${abertos.length}, somando ${brl(valor)}.\n` +
      `Pela política de alçadas e faturamento, título com mais de 30 dias de atraso vai para o Comercial e para o gestor.\n\n` +
      tabela(["contrato", "cliente", "mês de competência", "valor", "dias de atraso", "situação"],
        abertos.slice(0, 12).map(r => [D.contratos[r[0]][0], D.contratos[r[0]][1], M[r[1]], brl(r[2]),
          String(r[3]), S[r[4]]]), [0, 0, 0, 1, 1, 0]);
  }

  /* ---------------------------------------------------------- benefícios (VR, VA e transporte) */
  const POL_VR = { igual: "mesmo VR para todos", lideranca: "VR maior para liderança (+35% encarregado e supervisor, +15% técnico)" };
  function beneficios_contrato({ contrato_id } = {}) {
    const ic = contrato(contrato_id), c = D.contratos[ic];
    const b = D.beneficios.filter(r => r[0] === ic);
    const fs = D.financeiro.filter(r => r[0] === ic).sort((a, b) => a[1] - b[1]);
    const transp = c[18] === "Fretado" ? "ônibus fretado (sem vale-transporte)" : `vale-transporte, ${c[19]} condução(ões) por trajeto, tarifa de ${c[3]}; o empregado paga até 6% do salário base`;
    const im = idxMes(periodos(3, "").rec.at(-1)), sp = {}, at = {};
    for (const r of D.salarios || []) if (r[0] === ic) sp[r[1]] = r[2];
    for (const r of D.quadro_cargo || []) if (r[0] === ic && r[1] === im) at[r[2]] = r[3];
    const pc = b.filter(r => at[r[1]] > 0).map(r => { const se = sp[r[1]] * c[11], cp = se + r[8]; return { r, se, cp, tot: cp * at[r[1]] }; });
    const totC = pc.reduce((t, x) => t + x.tot, 0), totB = pc.reduce((t, x) => t + x.r[8] * at[x.r[1]], 0);
    const porCargo = pc.length ? `\n\nCusto completo por cargo em ${D.meta.meses[im]} (por posto: salário do posto × fator de encargos ${String(c[11]).replace(".", ",")} + VR + VA + transporte; sem cobertura de faltas, que não é por cargo). Total ${brl(totC)}; benefícios = ${pp(totB / totC * 100)} desse custo.\n` +
      tabela(["cargo", "ativos", "salário do posto", "salário e encargos", "VR", "VA", "transporte", "custo por posto", "custo do cargo no mês", "benefícios % do custo"],
        pc.map(x => [x.r[1], String(at[x.r[1]]), brl(sp[x.r[1]]), brl(x.se), brl(x.r[4]), brl(x.r[9]), brl(x.r[7]), brl(x.cp), brl(x.tot), pp(x.r[8] / x.cp * 100)]), [0, 1, 1, 1, 1, 1, 1, 1, 1, 1]) : "";
    return `${c[0]} ${c[1]} · benefícios por cargo. ${F("rh", "cont")} ${D.meta.incompleto} está incompleto.\n` +
      `Vale-refeição (VR): ${POL_VR[c[15]]}; base ${brl(c[16])}/dia; coparticipação do empregado ${c[17]}%. Vale-alimentação (VA): ${c[22] ? brl(c[22]) + " por mês, igual para todos" : "não há"}. Transporte: ${transp}. Controlador de acesso em 12x36: ${c[20]}. Valores por posto e por mês, custo da empresa.\n\n` +
      tabela(["cargo", "VR/dia", "dias/mês", "VR da empresa/mês", "VA/mês", "VT/dia", "desconto 6%", "transporte/mês", "benefícios/mês"],
        b.map(r => [r[1], brl(r[2]), String(r[3]), brl(r[4]), brl(r[9]), brl(r[5]), brl(r[6]), brl(r[7]), brl(r[8])]), [0, 1, 1, 1, 1, 1, 1, 1, 1]) + porCargo +
      "\n\nCusto mensal do contrato com benefícios:\n" +
      tabela(["mês", "postos", "VR", "VA", "transporte", "custo mão de obra", "benefícios % da mão de obra"],
        fs.map(r => [D.meta.meses[r[1]], String(r[6]), brl(r[13]), brl(r[18]), brl(r[14]), brl(r[7]), pp((r[13] + r[18] + r[14]) / r[7] * 100)]), [0, 1, 1, 1, 1, 1, 1]);
  }

  /* ---------------------------------------------------------- estoque (ativo) */
  const SIT = ["Em estoque", "Reserva técnica", "Parado"];
  function estoque_contrato({ contrato_id = "", mes = "" } = {}) {
    if (!mes) mes = periodos(3, "").rec.at(-1);
    const im = idxMes(mes);
    if (im < 0) throw new Error(`Mês ${mes} fora da base.`);
    const tot = D.estoque_total.filter(r => r[1] === im);
    if (!tot.length) throw new Error(`Mês ${mes} fora da base.`);
    const itensMes = D.estoque_itens.filter(r => r[1] === im), cad = D.estoque_cadastro;
    const temItens = itensMes.length > 0;
    // cobertura: estoque de materiais ÷ compra média mensal (sem uniformes e EPIs) dos últimos 3 meses até o mês
    const iUni = D.categorias.indexOf("Uniformes"), iEpi = D.categorias.indexOf("EPIs");
    const ult3 = D.meta.meses.map((m, i) => i).filter(i => i <= im && D.meta.meses[i] !== D.meta.incompleto).slice(-3), U = new Set(ult3), comp = {};
    for (const r of D.custos) if (U.has(r[1])) { const k = D.produtos[r[2]][2]; if (k !== iUni && k !== iEpi) comp[r[0]] = (comp[r[0]] || 0) + r[5]; }
    const por = {};
    for (const [c, , cat, v] of tot) { const x = (por[c] = por[c] || { c, Materiais: 0, Uniformes: 0, EPIs: 0, Equipamentos: 0, total: 0 }); x[cat] += v; x.total += v; }
    const kitsDe = {}, ativosDe = {};
    for (const r of itensMes) if (r[2] === "P024") kitsDe[r[0]] = (kitsDe[r[0]] || 0) + r[3] / 3;
    for (const r of D.quadro) if (r[1] === im) ativosDe[r[0]] = (ativosDe[r[0]] || 0) + r[2];
    for (const x of Object.values(por)) { const m = comp[x.c] ? comp[x.c] / ult3.length : 0;
      x.cob = m ? x.Materiais / m : null; x.exc = m ? Math.max(0, x.Materiais - 1.5 * m) : 0;
      x.res = ativosDe[x.c] ? (kitsDe[x.c] || 0) / ativosDe[x.c] * 100 : null; }
    const fim = new Date(Date.UTC(+mes.slice(0, 4), +mes.slice(5, 7), 0));
    const dias = d => Math.round((fim - new Date(d + "T00:00:00Z")) / 864e5);
    const parados = itensMes.filter(r => r[5] === 2);
    const linhaPor = x => [D.contratos[x.c][0], D.contratos[x.c][1], brl(x.Materiais), brl(x.Uniformes), brl(x.EPIs), brl(x.Equipamentos), brl(x.total), x.cob == null ? "—" : x.cob.toFixed(1).replace(".", ","), brl(x.exc), x.res == null ? "—" : x.res.toFixed(0) + "%"];
    const cabPor = ["contrato", "cliente", "materiais", "uniformes", "EPIs", "equipamentos", "total", "cobertura materiais (meses)", "excedente materiais", "reserva uniformes % quadro"];
    const soma = cat => tot.filter(r => r[2] === cat).reduce((t, r) => t + r[3], 0);
    if (!contrato_id) {
      const lista = Object.values(por);
      const acima = lista.filter(x => x.cob > 1.5).sort((a, b) => b.cob - a.cob);
      const reservaAlta = lista.filter(x => x.res > 10).sort((a, b) => b.res - a.res);
      const exc = lista.reduce((t, x) => t + x.exc, 0), valPar = parados.filter(r => dias(r[6]) > 60).reduce((t, r) => t + r[3] * r[4], 0);
      const al = [0, 0, 1, 1, 1, 1, 1, 1, 1, 1];
      return [`Estoque em ${mes} (fim do mês). ${F("sup")} Estoque é ativo: não entra no lucro do mês.`,
        `Carteira: ${brl(tot.reduce((t, r) => t + r[3], 0))} em ${lista.length} contratos com almoxarifado (${D.contratos.filter(c => c[21] === "Sim").length} de ${D.contratos.length} têm almoxarifado no local).`,
        `Por categoria: ${["EPIs", "Equipamentos", "Materiais", "Uniformes"].map(k => `${k} ${brl(soma(k))}`).join(", ")}.`,
        `Capital preso: ${brl(valPar + exc)} = equipamentos parados há mais de 60 dias ${brl(valPar)} + materiais acima de 1,5 mês ${brl(exc)} (excedente = estoque de materiais - 1,5 × compra média mensal dos últimos 3 meses).`,
        "\nMaiores estoques:\n" + tabela(cabPor, lista.sort((a, b) => b.total - a.total).slice(0, 8).map(linhaPor), al),
        `\nMateriais acima de 1,5 mês de consumo (limite do manual) (${acima.length}):\n` + (acima.length ? tabela(cabPor, acima.map(linhaPor), al) : "nenhum"),
        `\nReserva de uniformes acima de 10% do quadro (kits de camisa polo ÷ ativos) (${reservaAlta.length}):\n` + (reservaAlta.length ? tabela(cabPor, reservaAlta.map(linhaPor), al) : "nenhum"),
        "\nEquipamentos parados (o manual manda remanejar depois de 60 dias):\n" + (!temItens ? "detalhe por item só para os últimos 4 meses." : parados.length ?
          tabela(["contrato", "cliente", "equipamento", "qtd", "valor", "desde", "dias parado"], parados.map(r => [D.contratos[r[0]][0], D.contratos[r[0]][1], cad[r[2]][0], String(r[3]), brl(r[3] * r[4]), r[6], String(dias(r[6]))]), [0, 0, 0, 1, 1, 0, 1]) : "nenhum")].join("\n");
    }
    const ic = contrato(contrato_id), c = D.contratos[ic];
    if (c[21] !== "Sim") return `${c[0]} ${c[1]} não tem almoxarifado no local (cláusula 8): entrega semanal, estoque zero.`;
    const x = por[ic] || { Materiais: 0, Uniformes: 0, EPIs: 0, Equipamentos: 0, total: 0, cob: null };
    const it = itensMes.filter(r => r[0] === ic).sort((a, b) => b[3] * b[4] - a[3] * a[4]);
    const ativos = D.quadro.filter(r => r[0] === ic && r[1] === im).reduce((t, r) => t + r[2], 0);
    const kits = it.filter(r => r[2] === "P024").reduce((t, r) => t + r[3], 0) / 3;
    const p = it.filter(r => r[5] === 2);
    const evol = D.meta.meses.map((m, i) => { const e = D.estoque_total.filter(r => r[0] === ic && r[1] === i); const v = k => e.filter(r => r[2] === k).reduce((t, r) => t + r[3], 0);
      return [m, brl(v("Materiais")), brl(v("Uniformes")), brl(v("EPIs")), brl(v("Equipamentos")), brl(e.reduce((t, r) => t + r[3], 0))]; });
    return [`${c[0]} ${c[1]} · estoque em ${mes}. ${F("sup")}`,
      `Total ${brl(x.total)}: Materiais ${brl(x.Materiais)}, Uniformes ${brl(x.Uniformes)}, EPIs ${brl(x.EPIs)}, Equipamentos ${brl(x.Equipamentos)}.`,
      `Cobertura de materiais: ${x.cob == null ? "—" : x.cob.toFixed(1).replace(".", ",")} mês(es) da compra média dos últimos 3 meses (limite 1,5); excedente acima do limite ${brl(x.exc || 0)}.` +
        (temItens ? ` Reserva de camisas polo ≈ ${kits.toFixed(0)} kits para ${ativos} ativos (${(kits / Math.max(1, ativos) * 100).toFixed(0)}% do quadro; limite 10%).` : ""),
      !temItens ? "Detalhe por item só para os últimos 4 meses." : p.length ? "Equipamentos parados: " + p.map(r => `${r[3]} ${cad[r[2]][0]} desde ${r[6]} (${dias(r[6])} dias, ${brl(r[3] * r[4])})`).join("; ") + "." : "Nenhum equipamento parado.",
      temItens ? "\nItens:\n" + tabela(["categoria", "item", "descrição", "qtd", "valor unitário", "valor", "situação", "desde"],
        it.slice(0, 30).map(r => [cad[r[2]][1], r[2], cad[r[2]][0], String(r[3]), brl(r[4]), brl(r[3] * r[4]), SIT[r[5]], r[6]]), [0, 0, 0, 1, 1, 1, 0, 0]) : "",
      "\nEvolução mensal:\n" + tabela(["mês", "materiais", "uniformes", "EPIs", "equipamentos", "total"], evol, [0, 1, 1, 1, 1, 1])].join("\n");
  }

  /* ---------------------------------------------------------- RAG: TF-IDF à mão */
  function tokens(t) {
    const u = semAcento(t).split(/[^a-z0-9]+/).filter(w => w.length > 1);
    const b = []; for (let i = 0; i < u.length - 1; i++) b.push(u[i] + " " + u[i + 1]);
    return u.concat(b);
  }
  function vetor(toks, idf) {
    const tf = {}; for (const w of toks) if (idf[w]) tf[w] = (tf[w] || 0) + 1;
    let n = 0; for (const w in tf) { tf[w] = (1 + Math.log(tf[w])) * idf[w]; n += tf[w] ** 2; }
    n = Math.sqrt(n) || 1; for (const w in tf) tf[w] /= n;
    return tf;
  }
  function indexar(textos) {
    const df = {}, toks = textos.map(tokens);
    for (const t of toks) for (const w of new Set(t)) df[w] = (df[w] || 0) + 1;
    const N = textos.length, idf = {};
    for (const w in df) idf[w] = Math.log((1 + N) / (1 + df[w])) + 1;
    return { idf, vets: toks.map(t => vetor(t, idf)) };
  }
  function buscar(pergunta, k = 4, contratoId = null) {
    const q = vetor(tokens(pergunta), TF.idf), cid = contratoId ? String(contratoId).toUpperCase() : null;
    const notas = TF.vets.map((v, i) => {
      if (cid && DOCS[i].c && DOCS[i].c !== cid) return -1;
      let s = 0; for (const w in q) if (v[w]) s += q[w] * v[w];
      return s;
    });
    return notas.map((s, i) => [s, i]).sort((a, b) => b[0] - a[0]).slice(0, k)
      .map(([s, i]) => ({ ...DOCS[i], nota: s, termos: Object.keys(q).filter(w => TF.vets[i][w] && !w.includes(" ")) }));
  }
  function buscar_documentos({ pergunta = "", contrato_id = "" } = {}) {
    if (!String(pergunta).trim()) throw new Error("Informe a pergunta.");
    return buscar(pergunta, 4, contrato_id || null)
      .map(t => `[${t.f} > ${t.s}] (similaridade ${t.nota.toFixed(3)})\n${t.t}`).join("\n\n");
  }

  const FERRAMENTAS = [
    { name: "encontrar_contrato", fn: encontrar_contrato,
      description: "Acha o código (contrato_id, ex.: C002) de um contrato pelo nome do cliente, segmento ou cidade. Use sempre que a pergunta citar um cliente pelo nome.",
      inputSchema: { type: "object", properties: { nome: { type: "string", description: "Parte do nome, segmento ou cidade" } }, required: ["nome"] } },
    { name: "visao_geral", fn: visao_geral,
      description: "Panorama da carteira num mês (padrão: último mês completo): custo por categoria contra o orçamento, ativos, custo por ativo, contratos abaixo da meta de SLA e não conformidades de compra.",
      inputSchema: { type: "object", properties: { mes: { type: "string", description: "AAAA-MM; vazio = último mês completo" } } } },
    { name: "ranking_variacao", fn: ranking_variacao,
      description: "Contratos que mais subiram e caíram no custo médio mensal de uma categoria, últimos N meses contra os N anteriores, com ativos e variação do custo por ativo. Corta sozinho o mês incompleto.",
      inputSchema: { type: "object", properties: { categoria: { type: "string", description: "Todas (todas as compras de materiais), Materiais de limpeza, Uniformes, EPIs, Manutenção, Jardinagem ou Copa" }, meses: { type: "integer", description: "N meses, padrão 3" }, ate_mes: { type: "string", description: "AAAA-MM opcional" } } } },
    { name: "explicar_variacao", fn: explicar_variacao,
      description: "Abre a variação de custo de um contrato numa categoria: efeito preço e efeito quantidade por item, ITEM NOVO, fornecedores, compras sem solicitação, fora do homologado ou acima da tabela, ativos por mês e orçamento.",
      inputSchema: { type: "object", properties: { contrato_id: { type: "string" }, categoria: { type: "string", description: "Todas ou uma categoria; padrão Materiais de limpeza" }, meses: { type: "integer" }, ate_mes: { type: "string" } }, required: ["contrato_id"] } },
    { name: "resumo_contrato", fn: resumo_contrato,
      description: "Ficha de um contrato: cadastro, custo x orçamento por categoria nos últimos N meses completos, e mês a mês os ativos, ausências, % de chamados no prazo e satisfação do cliente.",
      inputSchema: { type: "object", properties: { contrato_id: { type: "string" }, meses: { type: "integer" } }, required: ["contrato_id"] } },
    { name: "consumo_vs_anexo", fn: consumo_vs_anexo,
      description: "Cláusula 5: compara o consumo médio mensal de cada material de um contrato com a quantidade prevista no Anexo I, marcando itens ACIMA DA TOLERÂNCIA de 10% e FORA DO ANEXO. Use para dizer se um consumo está dentro do previsto.",
      inputSchema: { type: "object", properties: { contrato_id: { type: "string" }, meses: { type: "integer" } }, required: ["contrato_id"] } },
    { name: "ranking_lucro", fn: ranking_lucro,
      description: "Lucro real da carteira no mês (padrão: último mês completo): quantos contratos bateram a meta de lucro, os piores e melhores lucros, quem ficou mais longe da meta em R$, as maiores glosas e os contratos que mais perderam lucro nos últimos N meses. Faturamento real = faturamento contratado + reajuste - glosa. Lucro real = faturamento real - custo de mão de obra - custo de materiais.",
      inputSchema: { type: "object", properties: { mes: { type: "string", description: "AAAA-MM; vazio = último mês completo" }, meses: { type: "integer" } } } },
    { name: "decomposicao_carteira", fn: decomposicao_carteira,
      description: "Controladoria: por que a carteira não bate a meta. Estrutura de custo em % do faturamento (impostos, sede, mão de obra por componente, materiais, glosa) comparando contratos que bateram e que não bateram a meta, mediana do lucro, contratos por faixa de lucro e quantos têm SLA abaixo da meta. Use para 'é operação ou formação de preço'.",
      inputSchema: { type: "object", properties: { mes: { type: "string", description: "AAAA-MM; vazio = último mês completo" } } } },
    { name: "resultado_contrato", fn: resultado_contrato,
      description: "Conta do contrato mês a mês: faturamento contratado, reajuste, glosa, faturamento real, postos, ticket médio real, impostos, custo de mão de obra (salários e encargos, VR, VA, transporte, cobertura de faltas, horas extras e provisão de rescisão), custo de materiais, lucro do contrato, despesas da sede, lucro real em R$ e %, meta de lucro e se bateu. Use para explicar por que o lucro de um contrato subiu ou caiu.",
      inputSchema: { type: "object", properties: { contrato_id: { type: "string" } }, required: ["contrato_id"] } },
    { name: "beneficios_contrato", fn: beneficios_contrato,
      description: "Benefícios de um contrato por cargo (Anexo II): vale-refeição (VR) por dia, dias no mês (12x36 tem 15), coparticipação, vale-alimentação (VA) mensal, vale-transporte com o desconto de 6% do salário, fretado ou ajuda de combustível, o custo completo por cargo no último mês (ativos, salário e encargos, benefícios, % de benefícios no custo) e o custo mensal da empresa com VR, VA e transporte, mês a mês. Cada contrato tem a sua regra.",
      inputSchema: { type: "object", properties: { contrato_id: { type: "string" } }, required: ["contrato_id"] } },
    { name: "estoque_contrato", fn: estoque_contrato,
      description: "Estoque (ativo) nos almoxarifados dos contratos no fim do mês (padrão: último mês completo): materiais, uniformes, EPIs e equipamentos (reserva técnica ou parado). Sem contrato_id: visão da carteira, maiores estoques, cobertura de materiais em meses e equipamentos parados. Com contrato_id: itens, cobertura de materiais, reserva de uniformes sobre o quadro, dias de equipamento parado e evolução mensal. Estoque não entra no lucro do mês.",
      inputSchema: { type: "object", properties: { contrato_id: { type: "string", description: "Vazio = carteira inteira." }, mes: { type: "string", description: "AAAA-MM. Detalhe por item só nos últimos 4 meses." } } } },
    { name: "ponto_contrato", fn: ponto_contrato,
      description: "RH: ficha de presença de um contrato mês a mês: colaboradores, faltas, atestados, atrasos, horas extras e ausências por posto, contra a referência de 0,40 do manual. Use para explicar absenteísmo, cobertura de faltas e hora extra.",
      inputSchema: { type: "object", properties: { contrato_id: { type: "string" } }, required: ["contrato_id"] } },
    { name: "movimentacao_contrato", fn: movimentacao_contrato,
      description: "RH: admissões, desligamentos, turnover, número de rescisões e custo de rescisão de um contrato mês a mês, e a comparação entre a provisão lançada na conta do contrato e o realizado. Mostra saída em lote, que costuma ser redução de escopo.",
      inputSchema: { type: "object", properties: { contrato_id: { type: "string" } }, required: ["contrato_id"] } },
    { name: "pendencias_rh", fn: pendencias_rh,
      description: "RH: pendências de hoje por contrato ou na carteira: férias vencidas (pagas em dobro), ASO periódico vencido, reciclagem de treinamento vencida e vagas em aberto. Sem contrato_id, traz a carteira e os piores contratos.",
      inputSchema: { type: "object", properties: { contrato_id: { type: "string", description: "Vazio = carteira inteira." } } } },
    { name: "vencimentos_carteira", fn: vencimentos_carteira,
      description: "Contratos: contratos que vencem nos próximos N dias (padrão 120) com situação do aceite da prorrogação, SLA e lucro do contrato e a receita mensal em risco. Todo contrato vence a cada aniversário: o Comercial pede o aceite 90 dias antes, o cliente responde em 30 dias e o silêncio encerra o contrato. Aponta aceite atrasado e cliente em risco.",
      inputSchema: { type: "object", properties: { dias_limite: { type: "number", description: "Janela em dias. Padrão 120." } } } },
    { name: "renovacao_contrato", fn: renovacao_contrato,
      description: "Contratos: ciclo de vencimento de um contrato (prazo de 1, 5 ou 10 anos), situação do aceite do cliente, histórico de prorrogações e o que o Comercial precisa resolver antes de pedir a prorrogação (SLA, glosa, lucro abaixo da meta, aditivo pendente).",
      inputSchema: { type: "object", properties: { contrato_id: { type: "string" } }, required: ["contrato_id"] } },
    { name: "aditivos_contrato", fn: aditivos_contrato,
      description: "Contratos: quadro previsto na cláusula 3 contra o quadro ativo, mês a mês e por cargo, e os termos aditivos assinados. Avisa quando o quadro mudou SEM aditivo, que é não conformidade comercial. Use sempre que o quadro de um contrato subir ou cair.",
      inputSchema: { type: "object", properties: { contrato_id: { type: "string" } }, required: ["contrato_id"] } },
    { name: "chamados_contrato", fn: chamados_contrato,
      description: "Operação: chamados de um contrato no mês por tipo (limpeza corretiva, reposição de material, manutenção, controle de acesso, reclamação, solicitação extra), quantos ficaram fora do prazo e a série do percentual no prazo. É o detalhe que explica o SLA e a glosa.",
      inputSchema: { type: "object", properties: { contrato_id: { type: "string" }, mes: { type: "string" } }, required: ["contrato_id"] } },
    { name: "inventario_contrato", fn: inventario_contrato,
      description: "Suprimentos: contagem mensal do almoxarifado, saldo do sistema contra o contado e a divergência, com a tolerância de 2% do procedimento de inventário. Sem contrato_id, lista os contratos fora da tolerância.",
      inputSchema: { type: "object", properties: { contrato_id: { type: "string", description: "Vazio = carteira inteira." } } } },
    { name: "contas_a_receber", fn: contas_a_receber,
      description: "Controladoria: títulos emitidos por contrato, com vencimento, situação e dias de atraso. Sem contrato_id, lista os títulos em aberto e atrasados da carteira.",
      inputSchema: { type: "object", properties: { contrato_id: { type: "string", description: "Vazio = carteira inteira." } } } },
    { name: "buscar_documentos", fn: buscar_documentos,
      description: "RAG: busca trechos em contratos, política de compras e manual operacional (postos, anexo de materiais, repasse, reajuste, SLA, alçadas). Passe contrato_id para buscar só naquele contrato e nas políticas. Não traz valores realizados.",
      inputSchema: { type: "object", properties: { pergunta: { type: "string" }, contrato_id: { type: "string" } }, required: ["pergunta"] } },
  ];

  const api = { carregar, buscar, tokens, FERRAMENTAS, brl, get base() { return D; }, get docs() { return DOCS; } };
  for (const f of FERRAMENTAS) api[f.name] = f.fn;
  raiz.Nimbus = api;
  if (typeof module !== "undefined") module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
