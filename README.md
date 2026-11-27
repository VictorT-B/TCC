# Gerenciamento de memória sob escassez de recursos: C, C++ e Java

Trabalho de Conclusão de Curso — Engenharia de Computação, Universidade de Araraquara (UNIARA).
Autor: Victor Thiago Barbosa. Orientador: João Henrique Gião Borges. Coorientadora: Fabiana Florian.

Compara três estratégias de gerenciamento de memória — manual (`malloc`/`free` em C),
RAII (C++) e coleta de lixo (Java, coletor Serial) — em três estruturas de dados,
no hospedeiro e em quatro níveis de uma máquina virtual, e mede o custo da coleta
quando o heap Java se aproxima do mínimo necessário.

O artigo está em [`docs/`](docs/).

| Experimento | Estrutura | Operação estressada |
|---|---|---|
| 1 | Lista duplamente encadeada | Remoções aleatórias e reinserção |
| 2 | Grafo (lista de adjacência) | Busca em largura (*pointer chasing*) |
| 3 | Tabela hash encadeada | Redimensionamentos sucessivos (*rehashing*) |

## Estrutura

```
experimentos/          código dos experimentos (cada pasta tem um LOG.md)
  exp1_lista/          exp1_c.c, exp1_cpp.cpp, Experimento1.java
  exp2_grafo/          exp2_c.c, exp2_cpp.cpp, Experimento2.java
  exp3_hash/           exp3_c.c, exp3_cpp.cpp, Experimento3.java
launcher/medidor.c     lançador externo: parede, CPU, pico de memória e faltas de página
scripts/
  executar_benchmarks.ps1   coleta principal (5 ambientes)
  executar_h1.ps1           experimento complementar da H1 (heap de 1,25x a 5x o mínimo)
  niveis.csv                RAM, vCPU e heap Java de cada ambiente
  otimizacao_ambiente.ps1   preparação do Windows antes de cada bateria
  preparar_ambiente.ps1     verificação do ambiente
results/
  raw/                 CSV do hospedeiro
  vm/raw/              CSVs dos níveis de máquina virtual
  gc_logs/, vm/        logs de GC da coleta principal (nenhuma coleta registrada)
  h1/                  CSV, calibração do heap mínimo e logs de GC do experimento da H1
analise/
  analisar.py          análise da coleta principal (13/11/2026)
  reanalise.py         reanálise pós-parecer: fases, parede, CPU, BFS isolada, VM_12
  analisar_h1.py       análise do experimento da H1
  saida*/              tabelas e gráficos gerados por cada script
docs/                  artigo e descrição do ambiente
compilar.ps1           compila tudo com as flags fixas
```

## Compilar

Requer GCC/G++ 16.2.0 (MSYS2 mingw-w64) e Oracle JDK 25.0.4.1 no `PATH`.

```powershell
.\compilar.ps1
```

Flags: C `-O2 -static-libgcc`; C++ `-O2 -static-libgcc -static-libstdc++`; medidor com `-lpsapi`.
As versões usadas ficam em `bin\versoes.txt`.

## Executar

```powershell
# coleta principal, um ambiente por vez
powershell -ExecutionPolicy Bypass -File .\scripts\executar_benchmarks.ps1 -Ambiente Host
# experimento da H1 (no hospedeiro)
powershell -ExecutionPolicy Bypass -File .\scripts\executar_h1.ps1
# análises
py analise\analisar.py
py analise\reanalise.py
py analise\analisar_h1.py
```

Cada programa também roda sozinho e imprime, na última linha, os tempos por fase e o checksum:

| Experimento | Argumentos (padrão) | Última linha da saída | Checksum esperado |
|---|---|---|---|
| 1 | `[N] [REMOVER] [SEED]` (`1000000 500000 115`) | `t_construcao,t_remocao,t_reinsercao,t_liberacao,t_total,checksum` | `4a5df0a09d318eb1` |
| 2 | `[VERTICES] [ARESTAS] [BUSCAS] [SEED]` (`200000 2000000 10 115`) | `t_construcao,t_bfs,t_liberacao,t_total,checksum` | `f8d7b2fec15dd2cd` |
| 3 | `[CHAVES] [CAP_INICIAL]` (`5000000 1024`) | `t_insercao,t_liberacao,t_total,checksum` | `79292f2b7b9ef235` |

## Protocolo

- Mesmo gerador pseudoaleatório nas três linguagens (SplitMix64, semente 115) e nós implementados à mão, sem `std::list` ou coleções do Java.
- Métricas de processo medidas de fora pelo `medidor.exe`, igual nas três linguagens: processo criado suspenso, prioridade alta e afinidade com um núcleo (`0x2`; `0x1` com 1 vCPU).
- JVM: `-XX:+UseSerialGC`, `-Xms` = `-Xmx` (coleta principal: ~75% da RAM, ver `scripts/niveis.csv`), `-Xlog:gc` em um arquivo por execução.
- 3 execuções de aquecimento descartadas + 30 válidas por combinação, em ordem embaralhada (semente 115), um processo novo por execução.
- Coleta principal: 1.485 execuções (1.350 válidas). Experimento da H1: 792 execuções. Nenhuma falha de checksum.

Detalhes do ambiente em [`docs/ambiente.md`](docs/ambiente.md).

## Reverter as alterações feitas no Windows

O `otimizacao_ambiente.ps1` altera o sistema. Para desfazer (PowerShell como administrador):

```powershell
powercfg /setactive SCHEME_BALANCED
Set-Service WSearch -StartupType Automatic;  Start-Service WSearch
Set-Service SysMain -StartupType Automatic;  Start-Service SysMain
Set-Service wuauserv -StartupType Manual
Set-Service DiagTrack -StartupType Automatic; Start-Service DiagTrack
Remove-MpPreference -ExclusionPath "<pasta do repositório>"
# só se quiser o Hyper-V de volta (impede o VirtualBox de usar VT-x diretamente):
bcdedit /set hypervisorlaunchtype auto
```
