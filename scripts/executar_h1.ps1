# LOG: Experimento H1: calibra o heap minimo do Java por experimento e roda Java com heap de 1,25x a 5x esse minimo (mais referencia folgada e C/C++), via medidor.exe, com log de GC por execucao.
#
# Uso (PowerShell, na raiz do repositorio, depois do .\compilar.ps1, no HOST):
#   powershell -ExecutionPolicy Bypass -File .\scripts\executar_h1.ps1
#   Teste rapido:   ... -Repeticoes 2 -Aquecimento 0
#   So calibrar:    ... -SoCalibrar
#   Pular calibracao (reusar valores):  ... -HminMB 40,104,160
#
# Saida: results\h1\resultados_H1_<carimbo>.csv, results\h1\calibracao_<carimbo>.csv
#        e results\h1\gc_logs\<carimbo>\*.log (um log por execucao Java)

param(
    [string]$Ambiente = "Host",
    [int]$Repeticoes = 30,
    [int]$Aquecimento = 3,
    [int]$PausaMs = 500,
    [string]$Multiplos = "1.25,1.5,2,3,5",
    [int]$HeapRefMB = 12224,          # heap da coleta principal (sem GC): referencia
    [int[]]$HminMB = @(),             # heap minimo de exp1,exp2,exp3; vazio = calibrar
    [string]$Mascara = "0x2",
    [int]$Semente = 115,
    [switch]$SoCalibrar,
    [switch]$SemNativos               # nao roda C/C++ (nao recomendado)
)

$ErrorActionPreference = "Continue"
$raiz    = Split-Path $PSScriptRoot -Parent
$bin     = Join-Path $raiz "bin"
$medidor = Join-Path $bin "medidor.exe"
$binJava = Join-Path $bin "java"
$carimbo = Get-Date -Format "yyyyMMdd_HHmm"
$dirH1   = Join-Path $raiz "results\h1"
$dirGcRel = "results\h1\gc_logs\$carimbo"          # relativo: o ':' de C:\ quebra o -Xlog
New-Item -ItemType Directory -Force $dirH1, (Join-Path $raiz $dirGcRel) | Out-Null
Set-Location $raiz

if (-not (Test-Path $medidor)) { throw "bin\medidor.exe nao encontrado. Rode .\compilar.ps1 antes." }

# java.exe real (o 'java' do PATH pode ser o atalho javapath, que abre a JVM em outro processo)
$props = & java -XshowSettings:properties -version 2>&1 | ForEach-Object { "$_" }
$linhaHome = $props | Where-Object { $_ -match '^\s*java\.home\s*=' } | Select-Object -First 1
if (-not $linhaHome) { throw "Nao consegui descobrir o java.home" }
$javaExe = Join-Path (($linhaHome -split '=', 2)[1].Trim()) "bin\java.exe"
if (-not (Test-Path $javaExe)) { throw "java.exe nao encontrado em $javaExe" }

$cs = Get-CimInstance Win32_ComputerSystem
$ramMB = [int][math]::Floor($cs.TotalPhysicalMemory / 1MB)
$vcpu  = [int]$cs.NumberOfLogicalProcessors
$esperado = @{ 1 = "4a5df0a09d318eb1"; 2 = "f8d7b2fec15dd2cd"; 3 = "79292f2b7b9ef235" }

Write-Host "H1  Ambiente=$Ambiente  RAM=$ramMB MB  vCPU=$vcpu  afinidade=$Mascara  JVM=$javaExe" -ForegroundColor Cyan

# Roda um processo pelo medidor e devolve um objeto com o resultado
function Rodar([string]$prog, [string[]]$argumentos, [int]$exp) {
    $saida = & $medidor $Mascara $prog @argumentos 2>&1 | ForEach-Object { "$_" }
    $med = $saida | Where-Object { $_ -like "MEDIDOR;*" } | Select-Object -Last 1
    $res = $saida | Where-Object { $_ -match '^[0-9.]+(,[0-9.]+)+,[0-9a-f]{16}$' } | Select-Object -Last 1
    $r = [ordered]@{ ok = 0; trecho = ""; chk = ""; fases = ""; m = @("", "", "", "", "", "", ""); bruto = ($saida -join " | ") }
    if ($res) {
        $p = $res -split ","
        $r.chk = $p[-1]; $r.trecho = $p[-2]; $r.fases = ($p[0..($p.Count - 2)] -join "|")
    }
    if ($med) { $r.m = ($med -split ";")[1..7] }
    if ($res -and $med -and $r.chk -eq $esperado[$exp] -and $r.m[6] -eq "0") { $r.ok = 1 }
    return [pscustomobject]$r
}

function ArgsJava([int]$heap, [int]$exp, [string]$gcLog) {
    $a = @()
    if ($gcLog) { $a += "-Xlog:gc:file=$gcLog" }
    $a += @("-XX:+UseSerialGC", "-Xms${heap}m", "-Xmx${heap}m", "-cp", $binJava, "Experimento$exp")
    return $a
}

# ---------------------------------------------------------------- 1. Calibracao do heap minimo
# Busca binaria do menor -Xmx (multiplo de 4 MB) que completa com checksum correto,
# depois confirma 3 vezes; se alguma falhar, sobe 4 MB e confirma de novo.
$csvCal = Join-Path $dirH1 "calibracao_$carimbo.csv"
if ($HminMB.Count -ne 3) {
    "experimento,hmin_mb,tentativas" | Set-Content $csvCal -Encoding ASCII
    $HminMB = @()
    foreach ($e in 1, 2, 3) {
        $lo = 4; $hi = 1024; $tent = 0
        if ((Rodar $javaExe (ArgsJava $hi $e "") $e).ok -ne 1) { throw "Exp$e nao roda nem com $hi MB" }
        while ($hi - $lo -gt 4) {
            $mid = [int]([math]::Floor(($lo + $hi) / 8) * 4)
            if ($mid -le $lo) { $mid = $lo + 4 }
            $tent++
            if ((Rodar $javaExe (ArgsJava $mid $e "") $e).ok -eq 1) { $hi = $mid } else { $lo = $mid }
        }
        $confirmado = $false
        while (-not $confirmado) {
            $confirmado = $true
            for ($i = 0; $i -lt 3; $i++) {
                $tent++
                if ((Rodar $javaExe (ArgsJava $hi $e "") $e).ok -ne 1) { $confirmado = $false; $hi += 4; break }
            }
        }
        $HminMB += $hi
        "$e,$hi,$tent" | Add-Content $csvCal -Encoding ASCII
        Write-Host "  Exp$e  heap minimo = $hi MB  ($tent execucoes)" -ForegroundColor Green
    }
} else {
    "experimento,hmin_mb,tentativas" | Set-Content $csvCal -Encoding ASCII
    foreach ($e in 1, 2, 3) { "$e,$($HminMB[$e-1]),informado" | Add-Content $csvCal -Encoding ASCII }
    Write-Host "Heap minimo informado: $($HminMB -join ', ') MB"
}
if ($SoCalibrar) { Write-Host "Calibracao gravada em $csvCal"; return }

# ---------------------------------------------------------------- 2. Combinacoes
$mults = $Multiplos -split "," | ForEach-Object { [double]::Parse($_.Trim(), [Globalization.CultureInfo]::InvariantCulture) }
$combos = @()
foreach ($e in 1, 2, 3) {
    $hmin = $HminMB[$e - 1]
    foreach ($k in $mults) {
        $heap = [int]([math]::Ceiling($hmin * $k / 8) * 8)
        $nome = ("{0}x" -f $k.ToString([Globalization.CultureInfo]::InvariantCulture))
        $combos += , @{ ling = "Java"; exp = $e; nivel = $nome; mult = $k.ToString([Globalization.CultureInfo]::InvariantCulture); heap = $heap; hmin = $hmin }
    }
    $combos += , @{ ling = "Java"; exp = $e; nivel = "ref"; mult = ([math]::Round($HeapRefMB / $hmin, 2)).ToString([Globalization.CultureInfo]::InvariantCulture); heap = $HeapRefMB; hmin = $hmin }
    if (-not $SemNativos) {
        $combos += , @{ ling = "C";   exp = $e; nivel = "nativo"; mult = ""; heap = ""; hmin = $hmin; prog = (Join-Path $bin "exp${e}_c.exe") }
        $combos += , @{ ling = "C++"; exp = $e; nivel = "nativo"; mult = ""; heap = ""; hmin = $hmin; prog = (Join-Path $bin "exp${e}_cpp.exe") }
    }
}

Write-Host "`nNiveis de heap (MB):"
foreach ($e in 1, 2, 3) {
    $l = ($combos | Where-Object { $_.exp -eq $e -and $_.ling -eq "Java" } | ForEach-Object { "$($_.nivel)=$($_.heap)" }) -join "  "
    Write-Host "  Exp$e  $l"
}

# ---------------------------------------------------------------- 3. Ordem (aquecimento embaralhado, depois validas)
$rng = New-Object System.Random $Semente
function Embaralhar($lista) {
    $a = @($lista)
    for ($i = $a.Count - 1; $i -gt 0; $i--) { $j = $rng.Next($i + 1); $t = $a[$i]; $a[$i] = $a[$j]; $a[$j] = $t }
    return $a
}
$aquec = @(); $validas = @()
foreach ($c in $combos) {
    for ($r = 1; $r -le $Aquecimento; $r++) { $aquec   += , @{ c = $c; rep = $r; aq = 1 } }
    for ($r = 1; $r -le $Repeticoes; $r++)  { $validas += , @{ c = $c; rep = $r; aq = 0 } }
}
$fila = @()
if ($aquec.Count) { $fila += Embaralhar $aquec }
$fila += Embaralhar $validas

# ---------------------------------------------------------------- 4. Execucao
$csv = Join-Path $dirH1 "resultados_H1_${Ambiente}_$carimbo.csv"
"ambiente,ram_mb,vcpu,afinidade,linguagem,experimento,nivel,multiplo,heap_mb,hmin_mb,ordem,repeticao,aquecimento,t_trecho_s,checksum,checksum_ok,parede_s,cpu_user_s,cpu_kernel_s,pico_ws_kb,page_faults,pico_commit_kb,exit_code,fases,gc_log" |
    Set-Content $csv -Encoding ASCII

$total = $fila.Count; $falhas = 0; $inicio = Get-Date
Write-Host "`n$total execucoes. CSV: $csv`n"
for ($k = 0; $k -lt $total; $k++) {
    $it = $fila[$k]; $c = $it.c; $gcLog = ""
    if ($c.ling -eq "Java") {
        $gcLog = "$dirGcRel\" + ("exp{0}_{1}_r{2:D2}_aq{3}.log" -f $c.exp, $c.nivel, $it.rep, $it.aq)
        $r = Rodar $javaExe (ArgsJava $c.heap $c.exp $gcLog) $c.exp
    } else {
        $r = Rodar $c.prog @() $c.exp
    }
    if ($r.ok -ne 1) {
        $falhas++
        Write-Host "  [FALHA] $($c.ling) exp$($c.exp) $($c.nivel) rep $($it.rep): $($r.bruto)" -ForegroundColor Red
    }
    $m = $r.m
    ($Ambiente, $ramMB, $vcpu, $Mascara, $c.ling, $c.exp, $c.nivel, $c.mult, $c.heap, $c.hmin, ($k + 1), $it.rep, $it.aq,
     $r.trecho, $r.chk, $r.ok, $m[0], $m[1], $m[2], $m[3], $m[4], $m[5], $m[6], $r.fases, $gcLog) -join "," |
        Add-Content $csv -Encoding ASCII

    $dec = (Get-Date) - $inicio
    $rest = [TimeSpan]::FromSeconds($dec.TotalSeconds / ($k + 1) * ($total - $k - 1))
    $tag = if ($it.aq) { "aquec" } else { "     " }
    Write-Host ("[{0,4}/{1}] {2} {3,-4} exp{4} {5,-6} rep{6,2}  trecho={7,-9} chk={8}  falta ~{9:hh\:mm\:ss}" -f
        ($k + 1), $total, $tag, $c.ling, $c.exp, $c.nivel, $it.rep, $r.trecho, $r.ok, $rest)
    Start-Sleep -Milliseconds $PausaMs
}

Write-Host ""
Write-Host "Concluido em $([int]((Get-Date) - $inicio).TotalMinutes) min. Falhas: $falhas" -ForegroundColor $(if ($falhas) { "Yellow" } else { "Green" })
Write-Host "CSV: $csv"
