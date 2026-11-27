# LOG: Analise da H1: le resultados_H1_*.csv e logs de GC, soma pausas e coletas, compara niveis de heap (Kruskal, Spearman) e Java contra C/C++ (Mann-Whitney/Holm); gera tabelas e graficos.
#
# Uso (na raiz do repositorio):  py analise\analisar_h1.py
# Le o resultados_H1_*.csv mais novo de results\h1 (ou o caminho passado como argumento).
# Saida: analise\saida_h1\ (relatorio_h1.md, tabela_h1.csv, testes_h1.csv, h1_tempo.png, h1_memoria.png)

import glob
import os
import re
import sys

import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import NullFormatter

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]):
    RAIZ = sys.argv[1]
SAIDA = os.path.join(RAIZ, "analise", "saida_h1")
os.makedirs(SAIDA, exist_ok=True)

arqs = sorted(glob.glob(os.path.join(RAIZ, "results", "h1", "resultados_H1_*.csv")))
if not arqs:
    sys.exit("Nenhum results/h1/resultados_H1_*.csv")
arq = arqs[-1]
# Leitura tolerante: em Windows pt-BR o PowerShell gravou o multiplo com virgula
# decimal ("1,25"), o que gera uma coluna a mais nessas linhas. Junta de volta.
import csv
with open(arq, encoding="ascii", errors="ignore", newline="") as f:
    brutas = list(csv.reader(f))
cab = brutas[0]; i_mult = cab.index("multiplo"); corrigidas = 0; regs = []
for r in brutas[1:]:
    if not r:
        continue
    if len(r) == len(cab) + 1:
        r = r[:i_mult] + [r[i_mult] + "." + r[i_mult + 1]] + r[i_mult + 2:]
        corrigidas += 1
    if len(r) != len(cab):
        sys.exit(f"Linha com {len(r)} campos (esperado {len(cab)}): {r[:12]}")
    regs.append(r)
d = pd.DataFrame(regs, columns=cab)
for col in d.columns:
    conv = pd.to_numeric(d[col], errors="coerce")
    if conv.notna().sum() == (d[col] != "").sum():
        d[col] = conv
if corrigidas:
    print(f"[INFO] {corrigidas} linhas com multiplo em virgula decimal corrigidas na leitura")
print("Arquivo:", os.path.basename(arq))

inval = d[(d.checksum_ok != 1) | (d.exit_code != 0)]
if len(inval):
    print(f"[AVISO] {len(inval)} execucoes invalidas descartadas")
d = d[(d.checksum_ok == 1) & (d.exit_code == 0)].copy()

# ------------------------------------------------------------ logs de GC
PAUSA = re.compile(r"Pause (Young|Full)\b.*?([\d.]+)ms\s*$")
def ler_gc(rel):
    if not isinstance(rel, str) or not rel:
        return np.nan, np.nan, np.nan
    cam = os.path.join(RAIZ, rel.replace("\\", os.sep))
    ny = nf = 0; ms = 0.0
    arquivos = sorted(glob.glob(cam + "*"))      # inclui rotacoes .0 .1 se houver
    if not arquivos:
        return np.nan, np.nan, np.nan
    for a in arquivos:
        with open(a, encoding="utf-8", errors="ignore") as f:
            for linha in f:
                m = PAUSA.search(linha)
                if m:
                    ms += float(m.group(2))
                    if m.group(1) == "Young": ny += 1
                    else: nf += 1
    return ny, nf, ms / 1000.0
gc = d.gc_log.apply(ler_gc)
d["gc_young"] = [g[0] for g in gc]
d["gc_full"] = [g[1] for g in gc]
d["gc_pausa_s"] = [g[2] for g in gc]
d["gc_total"] = d.gc_young + d.gc_full
d["cpu_s"] = d.cpu_user_s + d.cpu_kernel_s
d["pico_mb"] = d.pico_ws_kb / 1024
d["pausa_pct_trecho"] = 100 * d.gc_pausa_s / d.t_trecho_s
falta_log = d[(d.linguagem == "Java") & d.gc_pausa_s.isna()]
if len(falta_log):
    print(f"[AVISO] {len(falta_log)} execucoes Java sem log de GC encontrado")

v = d[d.aquecimento == 0].copy()

def ordem_nivel(n):
    if n == "nativo": return 999
    if n == "ref": return 998
    return float(str(n).rstrip("x"))
v["ord"] = v.nivel.map(ordem_nivel)

med = lambda s: float(np.nanmedian(s))
def q(s, p): return float(np.nanpercentile(s, p))

linhas = []
for (e, l, n), g in v.groupby(["experimento", "linguagem", "nivel"]):
    linhas.append({
        "exp": e, "linguagem": l, "nivel": n, "ord": g.ord.iloc[0],
        "heap_mb": g.heap_mb.iloc[0], "multiplo": g.multiplo.iloc[0], "n": len(g),
        "trecho_s": med(g.t_trecho_s), "trecho_q1": q(g.t_trecho_s, 25), "trecho_q3": q(g.t_trecho_s, 75),
        "parede_s": med(g.parede_s), "parede_q1": q(g.parede_s, 25), "parede_q3": q(g.parede_s, 75),
        "cpu_s": med(g.cpu_s), "pico_mb": med(g.pico_mb),
        "gc_young": med(g.gc_young), "gc_full": med(g.gc_full),
        "gc_pausa_s": med(g.gc_pausa_s), "pausa_pct_trecho": med(g.pausa_pct_trecho),
    })
T = pd.DataFrame(linhas).sort_values(["exp", "ord", "linguagem"])
T.to_csv(os.path.join(SAIDA, "tabela_h1.csv"), index=False, float_format="%.6f")

def holm(ps):
    ps = np.asarray(ps, float); o = np.argsort(ps); adj = np.empty_like(ps); acc = 0
    for k, i in enumerate(o):
        acc = max(acc, min(1, (len(ps) - k) * ps[i])); adj[i] = acc
    return adj
def cliff(a, b):
    a, b = np.asarray(a), np.asarray(b)
    return ((a[:, None] > b).sum() - (a[:, None] < b).sum()) / (len(a) * len(b))

rel = ["# Resultados da H1 (gerado por analisar_h1.py)", "", f"Arquivo: `{os.path.basename(arq)}`. Medianas de 30 execucoes validas por combinacao.", ""]
def tab(df, fmt="{:.3f}"):
    rel.append("| " + " | ".join(df.columns) + " |"); rel.append("|" + "---|" * len(df.columns))
    for _, r in df.iterrows():
        rel.append("| " + " | ".join(fmt.format(x) if isinstance(x, (float, np.floating)) else str(x) for x in r) + " |")

testes = []
for e in sorted(v.experimento.unique()):
    rel += [f"\n## Experimento {e}\n"]
    s = T[T.exp == e]
    tab(s[["linguagem", "nivel", "heap_mb", "trecho_s", "parede_s", "cpu_s", "pico_mb", "gc_young", "gc_full", "gc_pausa_s", "pausa_pct_trecho"]]
        .rename(columns={"pausa_pct_trecho": "pausa % trecho"}))
    j = v[(v.experimento == e) & (v.linguagem == "Java")]
    grupos = [g.parede_s.values for _, g in j.groupby("nivel")]
    kw = stats.kruskal(*grupos)
    rho, prho = stats.spearmanr(j.multiplo.astype(float), j.parede_s)
    rho_p, prho_p = stats.spearmanr(j.multiplo.astype(float), j.gc_pausa_s)
    rel += ["", f"- Kruskal-Wallis entre niveis de heap (parede, so Java): H = {kw.statistic:.1f}, p = {kw.pvalue:.2g}",
            f"- Spearman multiplo do heap x parede: rho = {rho:.2f}, p = {prho:.2g}",
            f"- Spearman multiplo do heap x pausa de GC: rho = {rho_p:.2f}, p = {prho_p:.2g}"]
    bloco = []
    for nat in ("C", "C++"):
        b = v[(v.experimento == e) & (v.linguagem == nat)]
        if b.empty: continue
        for n, g in j.groupby("nivel"):
            for mtr in ("parede_s", "t_trecho_s"):
                pv = stats.mannwhitneyu(g[mtr], b[mtr], alternative="two-sided").pvalue
                bloco.append({"exp": e, "metrica": mtr, "java_nivel": n, "ord": ordem_nivel(n), "contra": nat,
                              "med_java": med(g[mtr]), "med_nativo": med(b[mtr]), "p": pv, "cliff": cliff(g[mtr], b[mtr])})
    if bloco:
        adj = holm([x["p"] for x in bloco])
        for x, pa in zip(bloco, adj):
            x["p_holm"] = pa
            x["resultado"] = ("Java mais lento" if x["med_java"] > x["med_nativo"] else "Java mais rapido") if pa < 0.05 else "sem diferenca"
        testes += bloco
        bt = pd.DataFrame(bloco).sort_values(["metrica", "contra", "ord"])
        rel += ["", "Java (cada nivel) contra C e C++, tempo de parede (Mann-Whitney, Holm; Cliff > 0 = Java mais lento):", ""]
        tab(bt[bt.metrica == "parede_s"][["contra", "java_nivel", "med_java", "med_nativo", "p_holm", "cliff", "resultado"]], "{:.4g}")

if testes:
    pd.DataFrame(testes).to_csv(os.path.join(SAIDA, "testes_h1.csv"), index=False, float_format="%.6g")

# ------------------------------------------------------------ graficos
# Eixo x categorico: niveis 1,25x..5x igualmente espacados e a referencia (12 GB) por ultimo,
# para a referencia nao achatar os demais niveis.
def rotulos(s):
    return [("ref.\n" if n == "ref" else f"{float(str(n).rstrip('x')):g}×\n".replace(".", ",")) + f"{h:.0f} MB"
            for n, h in zip(s.nivel, s.heap_mb)]

exps = sorted(T.exp.unique())
fig, axs = plt.subplots(2, len(exps), figsize=(5.2 * len(exps), 7.8), squeeze=False)
for i, e in enumerate(exps):
    s = T[(T.exp == e) & (T.linguagem == "Java")].sort_values("ord")
    x = np.arange(len(s))
    ax = axs[0, i]
    ax.errorbar(x, s.parede_s, yerr=[s.parede_s - s.parede_q1, s.parede_q3 - s.parede_s],
                fmt="o-", color="#d62728", capsize=3, label="Java (parede)")
    ax.plot(x, s.trecho_s, "s--", color="#d62728", alpha=.5, label="Java (trecho)")
    for nat, cor in (("C", "#1f77b4"), ("C++", "#2ca02c")):
        b_ = T[(T.exp == e) & (T.linguagem == nat)]
        if len(b_):
            ax.axhline(b_.parede_s.iloc[0], color=cor, lw=1.5, label=f"{nat} (parede)")
    ax.axvline(len(s) - 1.5, color="gray", ls=":", lw=1)
    ax.set_xticks(x); ax.set_xticklabels(rotulos(s), fontsize=7)
    ax.set_title(f"Exp. {e}"); ax.set_ylabel("segundos (mediana, barras = IQR)"); ax.grid(alpha=.3)
    if i == 0: ax.legend(fontsize=8)
    ax2 = axs[1, i]
    ax2.bar(x, s.pausa_pct_trecho, color="#ff7f0e")
    for k in range(len(s)):
        ax2.text(k, s.pausa_pct_trecho.iloc[k], f"{s.gc_young.iloc[k]:.0f}J/{s.gc_full.iloc[k]:.0f}C",
                 ha="center", va="bottom", fontsize=7)
    ax2.set_xticks(x); ax2.set_xticklabels(rotulos(s), fontsize=7)
    ax2.set_ylabel("pausas de coleta (% do trecho)"); ax2.grid(axis="y", alpha=.3)
    ax2.set_xlabel("heap (múltiplo do mínimo)  |  rótulo: coletas jovem/completa")
fig.suptitle("H1: custo da coleta conforme o heap se aproxima do mínimo (coletor Serial)")
fig.tight_layout(); fig.savefig(os.path.join(SAIDA, "h1_tempo.png"), dpi=150); plt.close(fig)

fig, axs = plt.subplots(1, len(exps), figsize=(5.2 * len(exps), 3.9), squeeze=False)
for i, e in enumerate(exps):
    s = T[(T.exp == e) & (T.linguagem == "Java")].sort_values("ord")
    x = np.arange(len(s))
    ax = axs[0, i]
    ax.plot(x, s.pico_mb, "o-", color="#d62728", label="Java")
    for nat, cor in (("C", "#1f77b4"), ("C++", "#2ca02c")):
        b_ = T[(T.exp == e) & (T.linguagem == nat)]
        if len(b_): ax.axhline(b_.pico_mb.iloc[0], color=cor, label=nat)
    ax.axvline(len(s) - 1.5, color="gray", ls=":", lw=1)
    ax.set_xticks(x); ax.set_xticklabels(rotulos(s), fontsize=7)
    ax.set_title(f"Exp. {e}: pico de memória física"); ax.set_ylabel("MB (mediana)"); ax.grid(alpha=.3)
    if i == 0: ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(SAIDA, "h1_memoria.png"), dpi=150); plt.close(fig)

with open(os.path.join(SAIDA, "relatorio_h1.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(rel) + "\n")
print("\n".join(rel))
print("\nSaida em", SAIDA)
