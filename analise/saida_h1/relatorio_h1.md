# Resultados da H1 (gerado por analisar_h1.py)

Arquivo: `resultados_H1_Host_20261127_1315.csv`. Medianas de 30 execucoes validas por combinacao.


## Experimento 1

| linguagem | nivel | heap_mb | trecho_s | parede_s | cpu_s | pico_mb | gc_young | gc_full | gc_pausa_s | pausa % trecho |
|---|---|---|---|---|---|---|---|---|---|---|
| Java | 1.25x | 40.000 | 0.132 | 0.214 | 0.219 | 69.113 | 2.000 | 1.000 | 0.054 | 41.087 |
| Java | 1.5x | 48.000 | 0.141 | 0.225 | 0.219 | 74.648 | 2.000 | 1.000 | 0.063 | 44.385 |
| Java | 2x | 64.000 | 0.113 | 0.198 | 0.203 | 80.301 | 2.000 | 0.000 | 0.035 | 30.630 |
| Java | 3x | 96.000 | 0.105 | 0.190 | 0.188 | 84.035 | 1.000 | 0.000 | 0.024 | 22.992 |
| Java | 5x | 160.000 | 0.079 | 0.163 | 0.172 | 75.445 | 0.000 | 0.000 | 0.000 | 0.000 |
| Java | ref | 12224.000 | 0.079 | 0.274 | 0.281 | 98.980 | 0.000 | 0.000 | 0.000 | 0.000 |
| C | nativo | nan | 0.146 | 0.161 | 0.156 | 41.137 | nan | nan | nan | nan |
| C++ | nativo | nan | 0.149 | 0.164 | 0.172 | 41.402 | nan | nan | nan | nan |

- Kruskal-Wallis entre niveis de heap (parede, so Java): H = 174.0, p = 1e-35
- Spearman multiplo do heap x parede: rho = -0.08, p = 0.26
- Spearman multiplo do heap x pausa de GC: rho = -0.92, p = 1e-73

Java (cada nivel) contra C e C++, tempo de parede (Mann-Whitney, Holm; Cliff > 0 = Java mais lento):

| contra | java_nivel | med_java | med_nativo | p_holm | cliff | resultado |
|---|---|---|---|---|---|---|
| C | 1.25x | 0.2142 | 0.1606 | 7.243e-10 | 1 | Java mais lento |
| C | 1.5x | 0.2246 | 0.1606 | 7.243e-10 | 1 | Java mais lento |
| C | 2x | 0.1978 | 0.1606 | 7.243e-10 | 1 | Java mais lento |
| C | 3x | 0.19 | 0.1606 | 7.243e-10 | 1 | Java mais lento |
| C | 5x | 0.1635 | 0.1606 | 7.243e-10 | 0.9889 | Java mais lento |
| C | ref | 0.274 | 0.1606 | 7.243e-10 | 1 | Java mais lento |
| C++ | 1.25x | 0.2142 | 0.1644 | 7.243e-10 | 1 | Java mais lento |
| C++ | 1.5x | 0.2246 | 0.1644 | 7.243e-10 | 1 | Java mais lento |
| C++ | 2x | 0.1978 | 0.1644 | 7.243e-10 | 1 | Java mais lento |
| C++ | 3x | 0.19 | 0.1644 | 7.243e-10 | 1 | Java mais lento |
| C++ | 5x | 0.1635 | 0.1644 | 0.0006549 | -0.5133 | Java mais rapido |
| C++ | ref | 0.274 | 0.1644 | 7.243e-10 | 1 | Java mais lento |

## Experimento 2

| linguagem | nivel | heap_mb | trecho_s | parede_s | cpu_s | pico_mb | gc_young | gc_full | gc_pausa_s | pausa % trecho |
|---|---|---|---|---|---|---|---|---|---|---|
| Java | 1.25x | 136.000 | 3.119 | 3.202 | 3.203 | 148.500 | 2.000 | 0.000 | 0.220 | 7.064 |
| Java | 1.5x | 160.000 | 3.178 | 3.262 | 3.266 | 168.250 | 2.000 | 0.000 | 0.267 | 8.415 |
| Java | 2x | 208.000 | 3.072 | 3.155 | 3.156 | 145.555 | 1.000 | 0.000 | 0.167 | 5.432 |
| Java | 3x | 312.000 | 3.182 | 3.270 | 3.266 | 200.070 | 1.000 | 0.000 | 0.266 | 8.356 |
| Java | 5x | 520.000 | 2.898 | 2.985 | 2.984 | 139.797 | 0.000 | 0.000 | 0.000 | 0.000 |
| Java | ref | 12224.000 | 2.907 | 3.101 | 3.109 | 162.645 | 0.000 | 0.000 | 0.000 | 0.000 |
| C | nativo | nan | 3.507 | 3.510 | 3.516 | 128.184 | nan | nan | nan | nan |
| C++ | nativo | nan | 3.428 | 3.432 | 3.438 | 128.445 | nan | nan | nan | nan |

- Kruskal-Wallis entre niveis de heap (parede, so Java): H = 170.2, p = 6.6e-35
- Spearman multiplo do heap x parede: rho = -0.56, p = 3.1e-16
- Spearman multiplo do heap x pausa de GC: rho = -0.66, p = 1.7e-23

Java (cada nivel) contra C e C++, tempo de parede (Mann-Whitney, Holm; Cliff > 0 = Java mais lento):

| contra | java_nivel | med_java | med_nativo | p_holm | cliff | resultado |
|---|---|---|---|---|---|---|
| C | 1.25x | 3.202 | 3.51 | 7.248e-10 | -1 | Java mais rapido |
| C | 1.5x | 3.262 | 3.51 | 7.248e-10 | -1 | Java mais rapido |
| C | 2x | 3.155 | 3.51 | 7.248e-10 | -1 | Java mais rapido |
| C | 3x | 3.27 | 3.51 | 7.248e-10 | -1 | Java mais rapido |
| C | 5x | 2.985 | 3.51 | 7.248e-10 | -1 | Java mais rapido |
| C | ref | 3.101 | 3.51 | 7.248e-10 | -1 | Java mais rapido |
| C++ | 1.25x | 3.202 | 3.432 | 7.248e-10 | -1 | Java mais rapido |
| C++ | 1.5x | 3.262 | 3.432 | 7.248e-10 | -1 | Java mais rapido |
| C++ | 2x | 3.155 | 3.432 | 7.248e-10 | -1 | Java mais rapido |
| C++ | 3x | 3.27 | 3.432 | 7.248e-10 | -1 | Java mais rapido |
| C++ | 5x | 2.985 | 3.432 | 7.248e-10 | -1 | Java mais rapido |
| C++ | ref | 3.101 | 3.432 | 7.248e-10 | -1 | Java mais rapido |

## Experimento 3

| linguagem | nivel | heap_mb | trecho_s | parede_s | cpu_s | pico_mb | gc_young | gc_full | gc_pausa_s | pausa % trecho |
|---|---|---|---|---|---|---|---|---|---|---|
| Java | 1.25x | 200.000 | 0.680 | 0.822 | 0.828 | 228.021 | 2.000 | 1.000 | 0.473 | 69.478 |
| Java | 1.5x | 240.000 | 0.604 | 0.728 | 0.734 | 268.699 | 3.000 | 0.000 | 0.399 | 66.168 |
| Java | 2x | 320.000 | 0.823 | 0.948 | 0.953 | 282.316 | 2.000 | 0.000 | 0.421 | 51.125 |
| Java | 3x | 480.000 | 0.567 | 0.709 | 0.703 | 236.844 | 1.000 | 0.000 | 0.233 | 41.116 |
| Java | 5x | 800.000 | 0.607 | 0.779 | 0.781 | 216.582 | 0.000 | 0.000 | 0.000 | 0.000 |
| Java | ref | 12224.000 | 0.614 | 0.892 | 0.891 | 238.883 | 0.000 | 0.000 | 0.000 | 0.000 |
| C | nativo | nan | 1.560 | 1.620 | 1.625 | 220.500 | nan | nan | nan | nan |
| C++ | nativo | nan | 1.537 | 1.599 | 1.594 | 220.742 | nan | nan | nan | nan |

- Kruskal-Wallis entre niveis de heap (parede, so Java): H = 174.0, p = 1e-35
- Spearman multiplo do heap x parede: rho = 0.08, p = 0.26
- Spearman multiplo do heap x pausa de GC: rho = -0.92, p = 1e-73

Java (cada nivel) contra C e C++, tempo de parede (Mann-Whitney, Holm; Cliff > 0 = Java mais lento):

| contra | java_nivel | med_java | med_nativo | p_holm | cliff | resultado |
|---|---|---|---|---|---|---|
| C | 1.25x | 0.8224 | 1.62 | 7.248e-10 | -1 | Java mais rapido |
| C | 1.5x | 0.7282 | 1.62 | 7.248e-10 | -1 | Java mais rapido |
| C | 2x | 0.9484 | 1.62 | 7.248e-10 | -1 | Java mais rapido |
| C | 3x | 0.7093 | 1.62 | 7.248e-10 | -1 | Java mais rapido |
| C | 5x | 0.779 | 1.62 | 7.248e-10 | -1 | Java mais rapido |
| C | ref | 0.8921 | 1.62 | 7.248e-10 | -1 | Java mais rapido |
| C++ | 1.25x | 0.8224 | 1.599 | 7.248e-10 | -1 | Java mais rapido |
| C++ | 1.5x | 0.7282 | 1.599 | 7.248e-10 | -1 | Java mais rapido |
| C++ | 2x | 0.9484 | 1.599 | 7.248e-10 | -1 | Java mais rapido |
| C++ | 3x | 0.7093 | 1.599 | 7.248e-10 | -1 | Java mais rapido |
| C++ | 5x | 0.779 | 1.599 | 7.248e-10 | -1 | Java mais rapido |
| C++ | ref | 0.8921 | 1.599 | 7.248e-10 | -1 | Java mais rapido |
