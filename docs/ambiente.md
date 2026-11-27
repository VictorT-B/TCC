# Ambiente de testes

Versões congeladas durante toda a coleta: Windows Update pausado e sem `pacman -Syu` no MSYS2.
Rede desconectada em todas as coletas, no hospedeiro e na máquina virtual.

## Hardware (hospedeiro)

| Item | Valor |
|---|---|
| CPU | Intel Core i7-9700F — 8 núcleos / 8 threads (sem SMT), base 3,0 GHz |
| Cache | L1 512 KB · L2 2 MB (256 KB/núcleo) · L3 12 MB |
| RAM | 16 GB DDR4-2400 (2 de 4 slots) |
| Placa-mãe | Gigabyte Z390 M GAMING, BIOS F8 |
| Disco | SSD (repositório, binários e disco da VM) |

## Software (hospedeiro e VM idênticos)

| Item | Versão |
|---|---|
| Windows | 10 22H2, build 19045.6466 (hospedeiro Pro, VM Home) |
| GCC / G++ | 16.2.0 (Rev6, MSYS2 mingw-w64) |
| JDK | Oracle 25.0.4.1 LTS |
| VirtualBox | 7.2.18 r175117 |

## Máquina virtual

- Execution Engine VT-x/AMD-V, paginação aninhada ativa, Execution Cap 100%
- Paravirtualização Hyper-V; Hyper-V do hospedeiro desativado (`bcdedit /set hypervisorlaunchtype off`)
- Disco VDI dinâmico no SSD, marcado como SSD, sem cache de E/S do hospedeiro
- Áudio, área de transferência, arrastar e soltar, pastas compartilhadas e desktop remoto desativados
- Uma única VM; cada nível parte do mesmo snapshot e só a RAM e as vCPUs mudam

## Ambientes da coleta principal (`scripts/niveis.csv`)

| Ambiente | RAM | vCPU | Heap Java (`-Xms` = `-Xmx`) | Afinidade |
|---|---|---|---|---|
| Host | 16 GB | 8 | 12.224 MB | `0x2` |
| VM_100 | 11.776 MB | 7 | 8.832 MB | `0x2` |
| VM_50 | 5.888 MB | 4 | 4.416 MB | `0x2` |
| VM_25 | 2.816 MB | 2 | 2.112 MB | `0x2` |
| VM_12 | 1.280 MB | 1 | 960 MB | `0x1` |

O VM_100 tem 7 vCPUs para deixar um núcleo ao hospedeiro e ao VirtualBox.
O VM_12 fica abaixo dos 2 GB oficiais do Windows 10 64-bit.

## Experimento complementar da H1 (`scripts/executar_h1.ps1`)

- Só no hospedeiro, mesmos binários e afinidade da coleta principal, coletor Serial.
- Heap mínimo calibrado por busca binária (confirmado 3 vezes): Exp. 1 = 32 MB, Exp. 2 = 104 MB, Exp. 3 = 160 MB.
- Java com heap de 1,25x, 1,5x, 2x, 3x e 5x o mínimo e referência de 12.224 MB; C e C++ na mesma sessão.
- 3 aquecimentos + 30 execuções válidas por combinação, ordem embaralhada; 792 execuções.

## JVM

- Coletor: `-XX:+UseSerialGC` em todos os ambientes (sem a escolha automática da JVM)
- `-Xms` igual a `-Xmx`
- Log de GC: `-Xlog:gc:file=<arquivo>`, um por execução
