# LOG: Reanalise pos-parecer: fases, total com e sem liberacao, parede, CPU, pico e faltas de pagina; testa so a BFS; separa Host->VM de entre-VMs; investiga a bimodalidade do VM_12.
#
# Uso (na raiz do repositorio):  py analise\reanalise.py
# Le results\raw\resultados_*.csv e results\vm\raw\resultados_*.csv
# Saida: analise\saida_reanalise\ (tabelas .csv, relatorio.md, graficos .png)
# Nao altera os dados nem o analisar.py original.

import glob
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if len(sys.argv) > 1:
    RAIZ = sys.argv[1]
SAIDA = os.path.join(RAIZ, "analise", "saida_reanalise")
os.makedirs(SAIDA, exist_ok=True)

AMB = ["Host", "VM_100", "VM_50", "VM_25", "VM_12"]
VMS = AMB[1:]
LING = ["C", "C++", "Java"]
ROTULO = {"construcao": "construção", "remocao": "remoção", "reinsercao": "reinserção", "liberacao": "liberação",
          "bfs": "BFS", "insercao": "inserção"}
FASES = {
    1: ["construcao", "remocao", "reinsercao", "liberacao"],
    2: ["construcao", "bfs", "liberacao"],
    3: ["insercao", "liberacao"],
}

# ------------------------------------------------------------------ carga
arqs = sorted(glob.glob(os.path.join(RAIZ, "results", "raw", "resultados_*.csv"))
              + glob.glob(os.path.join(RAIZ, "results", "vm", "raw", "resultados_*.csv")))
if not arqs:
    sys.exit("Nenhum CSV encontrado")
d = pd.concat([pd.read_csv(a).assign(arquivo=os.path.basename(a)) for a in arqs], ignore_index=True)
ult = d.groupby("ambiente")["arquivo"].max()
d = d[d.arquivo == d.ambiente.map(ult)]
assert ((d.checksum_ok == 1) & (d.exit_code == 0)).all(), "ha execucoes invalidas"

todas = d.copy()                       # inclui aquecimento (para analise de ordem)
v = d[d.aquecimento == 0].copy()

# fases -> colunas
for e, nomes in FASES.items():
    m = v.experimento == e
    partes = v.loc[m, "fases"].str.split("|", expand=True).astype(float)
    for i, n in enumerate(nomes):
        v.loc[m, "f_" + n] = partes[i].values
v["t_sem_lib"] = v.t_trecho_s - v.f_liberacao
v["cpu_s"] = v.cpu_user_s + v.cpu_kernel_s
v["pico_mb"] = v.pico_ws_kb / 1024
v["fora_trecho_s"] = v.parede_s - v.t_trecho_s     # inicializacao + teardown + saida do processo

med = lambda s: float(np.median(s))
def iqr(s):
    q1, q3 = np.percentile(s, [25, 75]); return float(q3 - q1)

linhas = []
METRICAS = ["t_trecho_s", "t_sem_lib", "f_liberacao", "parede_s", "cpu_s", "fora_trecho_s", "pico_mb", "page_faults"]
for (e, a, l), g in v.groupby(["experimento", "ambiente", "linguagem"]):
    r = {"exp": e, "ambiente": a, "linguagem": l, "n": len(g)}
    for mtr in METRICAS:
        r[mtr] = med(g[mtr]); r[mtr + "_iqr"] = iqr(g[mtr])
    for f in FASES[e]:
        r["f_" + f] = med(g["f_" + f])
    linhas.append(r)
T = pd.DataFrame(linhas)
T["ambiente"] = pd.Categorical(T.ambiente, AMB, ordered=True)
T = T.sort_values(["exp", "ambiente", "linguagem"])
T.to_csv(os.path.join(SAIDA, "tabela_completa.csv"), index=False, float_format="%.6f")

rel = []
def h(t): rel.append("\n## " + t + "\n")
def p(t=""): rel.append(t)
def tab(df, fmt="{:.3f}"):
    cols = list(df.columns)
    p("| " + " | ".join(map(str, cols)) + " |")
    p("|" + "---|" * len(cols))
    for _, r in df.iterrows():
        p("| " + " | ".join(fmt.format(x) if isinstance(x, (float, np.floating)) else str(x) for x in r) + " |")

p("# Reanalise pos-parecer (gerado por reanalise.py)")
p(f"\nObservacoes validas: {len(v)} (5 ambientes x 9 combinacoes x 30). Medianas; IQR entre parenteses quando indicado.")

# ------------------------------------------------ 1. comparacao justa
h("1. Comparacao justa: mesma metrica, varias definicoes de tempo (mediana, s)")
for e in (1, 2, 3):
    p(f"\n### Experimento {e}\n")
    sub = T[T.exp == e]
    rows = []
    for _, r in sub.iterrows():
        rows.append({"Ambiente": r.ambiente, "Ling": r.linguagem,
                     "Trecho": r.t_trecho_s, "Sem liberacao": r.t_sem_lib, "Liberacao": r.f_liberacao,
                     "Parede": r.parede_s, "CPU": r.cpu_s, "Fora do trecho": r.fora_trecho_s,
                     "Pico (MB)": r.pico_mb, "Faltas pag.": int(r.page_faults)})
    tab(pd.DataFrame(rows))

h("2. Razao C/Java e C++/Java por metrica (>1 favorece o Java)")
rows = []
for e in (1, 2, 3):
    for a in AMB:
        s = T[(T.exp == e) & (T.ambiente == a)].set_index("linguagem")
        for ref in ("C", "C++"):
            rows.append({"Exp": e, "Ambiente": a, "Razao": f"{ref}/Java",
                         "Trecho": s.loc[ref, "t_trecho_s"] / s.loc["Java", "t_trecho_s"],
                         "Sem liberacao": s.loc[ref, "t_sem_lib"] / s.loc["Java", "t_sem_lib"],
                         "Parede": s.loc[ref, "parede_s"] / s.loc["Java", "parede_s"],
                         "CPU": s.loc[ref, "cpu_s"] / s.loc["Java", "cpu_s"],
                         "Pico mem.": s.loc[ref, "pico_mb"] / s.loc["Java", "pico_mb"]})
R = pd.DataFrame(rows); R.to_csv(os.path.join(SAIDA, "razoes.csv"), index=False, float_format="%.4f")
tab(R, "{:.2f}")
p("\nPico mem. < 1 = Java usou mais memoria.")

# ------------------------------------------------ 3. testes por fase
def holm(ps):
    ps = np.asarray(ps); o = np.argsort(ps); adj = np.empty_like(ps); acc = 0
    for k, i in enumerate(o):
        acc = max(acc, min(1, (len(ps) - k) * ps[i])); adj[i] = acc
    return adj
def cliff(a, b):
    a, b = np.asarray(a), np.asarray(b)
    return ((a[:, None] > b).sum() - (a[:, None] < b).sum()) / (len(a) * len(b))

h("3. Testes por fase e por metrica (Mann-Whitney bilateral, Holm dentro de cada metrica x experimento)")
p("delta de Cliff > 0 = primeira linguagem mais lenta / maior. |d| < 0,147 desprezivel; < 0,33 pequeno; < 0,474 medio; acima, grande.\n")
testes = []
ALVOS = [(1, "t_sem_lib"), (1, "parede_s"), (1, "cpu_s"),
         (2, "f_construcao"), (2, "f_bfs"), (2, "t_sem_lib"), (2, "parede_s"), (2, "cpu_s"),
         (3, "f_insercao"), (3, "parede_s"), (3, "cpu_s")]
for e, mtr in ALVOS:
    bloco = []
    for a in AMB:
        g = v[(v.experimento == e) & (v.ambiente == a)]
        for x, y in (("C", "Java"), ("C++", "Java"), ("C", "C++")):
            A = g[g.linguagem == x][mtr].values; B = g[g.linguagem == y][mtr].values
            pv = stats.mannwhitneyu(A, B, alternative="two-sided").pvalue
            bloco.append({"exp": e, "metrica": mtr, "ambiente": a, "par": f"{x} vs {y}",
                          "med_1": med(A), "med_2": med(B), "p": pv, "cliff": cliff(A, B)})
    adj = holm([b["p"] for b in bloco])
    for b, pa in zip(bloco, adj):
        b["p_holm"] = pa; b["signif"] = "sim" if pa < 0.05 else "nao"
    testes += bloco
TT = pd.DataFrame(testes); TT.to_csv(os.path.join(SAIDA, "testes_por_fase.csv"), index=False, float_format="%.6g")

p("\n### So a fase BFS (Exp. 2)\n")
bfs = TT[(TT.exp == 2) & (TT.metrica == "f_bfs")][["ambiente", "par", "med_1", "med_2", "p_holm", "cliff", "signif"]]
tab(bfs, "{:.4g}")
p("\n### Construcao do grafo (Exp. 2)\n")
tab(TT[(TT.exp == 2) & (TT.metrica == "f_construcao")][["ambiente", "par", "med_1", "med_2", "p_holm", "cliff", "signif"]], "{:.4g}")

p("\n### Resumo de significancia por metrica (C ou C++ vs Java, 5 ambientes)\n")
rows = []
for (e, mtr), g in TT[TT.par != "C vs C++"].groupby(["exp", "metrica"], sort=False):
    jv = ((g.signif == "sim") & (g.med_2 < g.med_1)).sum()
    nj = ((g.signif == "sim") & (g.med_2 > g.med_1)).sum()
    rows.append({"Exp": e, "Metrica": mtr, "Java melhor (sig.)": jv, "Java pior (sig.)": nj, "Sem dif.": len(g) - jv - nj})
tab(pd.DataFrame(rows))

# ------------------------------------------------ 4. Host->VM vs entre VMs
h("4. Efeito da restricao: salto Host->VM_100 separado da variacao entre VMs")
p("Variacao % da mediana do trecho. 'Entre VMs' = VM_100 -> VM_12. Inclinacao = regressao da mediana sobre o nivel (0..3) so nas VMs, em % de VM_100 por nivel, com p do teste de Spearman nas 120 execucoes.\n")
rows = []
nivel = {a: i for i, a in enumerate(VMS)}
for e in (1, 2, 3):
    for l in LING:
        s = T[(T.exp == e) & (T.linguagem == l)].set_index("ambiente")["t_trecho_s"]
        g = v[(v.experimento == e) & (v.linguagem == l) & (v.ambiente.isin(VMS))]
        rho, pr = stats.spearmanr(g.ambiente.map(nivel), g.t_trecho_s)
        meds = [s[a] for a in VMS]
        slope = np.polyfit(range(4), meds, 1)[0] / s["VM_100"] * 100
        rows.append({"Exp": e, "Ling": l, "Host->VM_100 %": (s["VM_100"] / s["Host"] - 1) * 100,
                     "VM_100->VM_12 %": (s["VM_12"] / s["VM_100"] - 1) * 100,
                     "Incl. %/nivel": slope, "rho": rho, "p": pr})
E4 = pd.DataFrame(rows); E4.to_csv(os.path.join(SAIDA, "efeito_restricao.csv"), index=False, float_format="%.4f")
tab(E4, "{:.3g}")

# ------------------------------------------------ 5. extremos
h("5. Valores extremos (execucoes acima de 1,5 x a mediana da combinacao)")
v["razao_med"] = v.t_trecho_s / v.groupby(["experimento", "ambiente", "linguagem"]).t_trecho_s.transform("median")
ext = v[v.razao_med > 1.5][["ambiente", "linguagem", "experimento", "ordem", "repeticao", "t_trecho_s", "razao_med", "parede_s", "page_faults"]]
ext = ext.sort_values("razao_med", ascending=False)
ext.to_csv(os.path.join(SAIDA, "extremos.csv"), index=False)
tab(ext.head(25), "{:.3f}")
p(f"\nTotal de extremos: {len(ext)}. Por linguagem: {ext.linguagem.value_counts().to_dict()}")

# ------------------------------------------------ 6. bimodalidade VM_12
h("6. Bimodalidade no VM_12: tempo x posicao na fila de execucao")
g12 = v[v.ambiente == "VM_12"].copy()
for e in (1, 2, 3):
    for l in LING:
        x = g12[(g12.experimento == e) & (g12.linguagem == l)]
        m = med(x.t_trecho_s)
        lenta = x.t_trecho_s > m * 1.10
        g12.loc[x.index, "lenta"] = lenta
rows = []
for (e, l), x in g12.groupby(["experimento", "linguagem"]):
    corte = 148
    a = x[x.ordem < corte].t_trecho_s; b = x[x.ordem >= corte].t_trecho_s
    pv = stats.mannwhitneyu(a, b).pvalue if len(a) > 2 and len(b) > 2 else np.nan
    rows.append({"Exp": e, "Ling": l, "med 1a metade": med(a), "med 2a metade": med(b),
                 "variacao %": (med(b) / med(a) - 1) * 100, "p": pv, "lentas (>110% med)": int(x.lenta.sum())})
B = pd.DataFrame(rows); tab(B, "{:.3g}")
p("\nO mesmo corte (posicao 148 de 297) aplicado aos outros ambientes, so Java, variacao % da 2a metade sobre a 1a:\n")
rows = []
for a in AMB:
    r = {"Ambiente": a}
    for e in (1, 2, 3):
        x = v[(v.ambiente == a) & (v.experimento == e) & (v.linguagem == "Java")]
        r[f"Exp{e} %"] = (med(x[x.ordem >= 148].t_trecho_s) / med(x[x.ordem < 148].t_trecho_s) - 1) * 100
    rows.append(r)
tab(pd.DataFrame(rows), "{:.1f}")

fig, axs = plt.subplots(3, 1, figsize=(10, 9), sharex=True)
cores = {"C": "#1f77b4", "C++": "#2ca02c", "Java": "#d62728"}
for i, e in enumerate((1, 2, 3)):
    ax = axs[i]
    for l in LING:
        x = todas[(todas.ambiente == "VM_12") & (todas.experimento == e) & (todas.linguagem == l)]
        val = x[x.aquecimento == 0]; aq = x[x.aquecimento == 1]
        ax.scatter(val.ordem, val.t_trecho_s, s=14, color=cores[l], label=l)
        ax.scatter(aq.ordem, aq.t_trecho_s, s=14, facecolors="none", edgecolors=cores[l])
    ax.set_ylabel(f"Exp. {e}\ntrecho (s)")
    ax.grid(alpha=.3)
axs[0].legend(ncol=3, loc="upper left")
axs[-1].set_xlabel("Posição na fila de execução (círculos vazios = aquecimento)")
fig.suptitle("VM_12: tempo do trecho por posição na fila de execução")
fig.tight_layout(); fig.savefig(os.path.join(SAIDA, "vm12_ordem.png"), dpi=150); plt.close(fig)

# ------------------------------------------------ 7. graficos de fases
for e in (1, 2, 3):
    fig, ax = plt.subplots(figsize=(11, 4.5))
    sub = T[T.exp == e]
    xs = np.arange(len(AMB)); w = 0.26
    cmap = plt.get_cmap("tab10")
    for j, l in enumerate(LING):
        s = sub[sub.linguagem == l].set_index("ambiente").loc[AMB]
        base = np.zeros(len(AMB))
        for k, f in enumerate(FASES[e]):
            vals = s["f_" + f].values
            ax.bar(xs + (j - 1) * w, vals, w, bottom=base, color=cmap(k), edgecolor="white",
                   label=ROTULO[f] if j == 0 else None)
            base += vals
        ax.scatter(xs + (j - 1) * w, s["parede_s"].values, marker="_", s=300, color="black",
                   label="tempo de parede do processo" if j == 0 else None, zorder=3)
        for xi, b in zip(xs, base):
            ax.text(xi + (j - 1) * w, 0.002, l, ha="center", va="bottom", fontsize=7, color="white", rotation=90)
    ax.set_xticks(xs); ax.set_xticklabels(AMB); ax.set_ylabel("segundos (mediana)")
    ax.set_title(f"Experimento {e}: tempo por fase (barras: C | C++ | Java) e tempo de parede (traço)")
    ax.legend(fontsize=8, ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.08)); ax.grid(axis="y", alpha=.3)
    fig.tight_layout(); fig.savefig(os.path.join(SAIDA, f"exp{e}_fases.png"), dpi=150); plt.close(fig)

with open(os.path.join(SAIDA, "relatorio.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(rel) + "\n")
print("\n".join(rel))
print("\nSaida em", SAIDA)
