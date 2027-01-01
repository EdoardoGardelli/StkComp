# Prova su un Windows pulito: installa, avvia, aggiorna sopra se stesso, disinstalla.
$ErrorActionPreference = 'Stop'
$setup = "$PWD\fuori\StkComp-Setup.exe"; $app = "$env:LOCALAPPDATA\Programs\StkComp"; $dati = "$env:LOCALAPPDATA\StkComp"
function Installa($extra) {
  $p = Start-Process $setup -ArgumentList (@('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART',"/LOG=$PWD\setup.log") + $extra) -PassThru
  if (-not $p.WaitForExit(600000)) { throw 'Installazione bloccata' }
  if ($p.ExitCode) { Get-Content setup.log -Tail 40; throw "Installazione: codice $($p.ExitCode)" }
}
function Aspetta {
  foreach ($i in 1..60) { try { return Invoke-RestMethod http://127.0.0.1:8766/api/ping -TimeoutSec 2 } catch { Start-Sleep 2 } }
  Get-Content "$dati\registro.txt" -ErrorAction SilentlyContinue; throw 'StkComp non si avvia'
}
function Chiudi {
  Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" | Where-Object CommandLine -Like '*desktop.py*' | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
  Start-Sleep 3
}
Installa @()
foreach ($f in "$([Environment]::GetFolderPath('Programs'))\StkComp.lnk", "$([Environment]::GetFolderPath('Desktop'))\StkComp.lnk") { if (-not (Test-Path $f)) { throw "Manca $f" } }
& "$app\python\python.exe" -s -E -c "import sys; sys.path.insert(0, r'$app'); import yfinance, webview, clr, rapidocr, onnxruntime, app; print('librerie ok', sys.version)"
if ($LASTEXITCODE) { throw 'Librerie non utilizzabili' }
& "$app\python\python.exe" -s -E distribuzione\cambi.py "$app"
Start-Process "$app\python\pythonw.exe" -ArgumentList '-s','-E',"`"$app\desktop.py`"" -WorkingDirectory $app
$p = Aspetta; if ($p.versione -ne $env:VERSIONE) { throw "Versione $($p.versione)" }
$a = Invoke-RestMethod http://127.0.0.1:8766/api/aggiornamento; if (-not $a.attivo) { throw 'Aggiornamenti spenti' }
"Avvio ok, versione $($p.versione)"; Get-Content "$dati\registro.txt" -ErrorAction SilentlyContinue
# Dati veri di Yahoo: solo informativo, perche' Yahoo puo' rifiutare i server di GitHub.
foreach ($g in 'indici','metalli','energia','agricoli','valute','cripto','tassi','futures','etf','etftemi','indicieu','indicimondo','volatilita','euro','dollaro') {
  try { $r = Invoke-RestMethod "http://127.0.0.1:8766/api/mercati?g=$g" -TimeoutSec 60; "$g`: $($r.Count) con dati" } catch { "$g`: $($_.ErrorDetails.Message)" }
}
try { $r = Invoke-RestMethod 'http://127.0.0.1:8766/api/monete?b=EUR' -TimeoutSec 180; $cat = Invoke-RestMethod http://127.0.0.1:8766/api/catalogo; $tutte = ($cat | Where-Object { $_.g -eq 'monete' }).voci.s; "monete: $($r.Count) di $($tutte.Count); mancano: $(($tutte | Where-Object { $_ -notin $r.s }) -join ' ')"; "ferme: $(($r | Where-Object { ($_.c | Select-Object -Last 15 | Sort-Object -Unique).Count -eq 1 } | ForEach-Object cod) -join ' ')"; ($r | ForEach-Object { "$($_.cod) $($_.c[-1]) $($_.d[-1]) $($_.d.Count)" }) -join '; ' } catch { "monete: $($_.ErrorDetails.Message)" }
& "$app\python\python.exe" -s -E distribuzione\fondi_veri.py; if ($LASTEXITCODE) { throw 'I fondi con dati veri non tornano' }
foreach ($q in 'MSCI World','oro','btp','LVMH','cardano','fondo pimco','argento','EUR/PEN','tungsteno','nasdaq','XS2') {
  try { $r = Invoke-RestMethod "http://127.0.0.1:8766/api/strumenti?q=$([uri]::EscapeDataString($q))" -TimeoutSec 60; "$q`: $($r.Count) -> $((($r | Select-Object -First 4) | ForEach-Object { "$($_.s) [$($_.tipo)]" }) -join ', ')" } catch { "$q`: $($_.ErrorDetails.Message)" }
}
foreach ($n in 1..2) { try { $r = Invoke-RestMethod 'http://127.0.0.1:8766/api/mercati?g=stati' -TimeoutSec 90; "stati: $($r.Count) Paesi -> giornalieri $(($r | Where-Object { -not $_.mese }).Count); $((($r | Where-Object { $_.s -in 'TS:IT','TS:DE','TS:US','TS:EA' }) | ForEach-Object { "$($_.s) $($_.c[-1]) $($_.d[-1])" }) -join ', ')" } catch { "stati: $($_.ErrorDetails.Message)" }; if ($n -eq 1) { Start-Sleep 75 } }
foreach ($q in 'btp','btp 2035','bund','oat 2032','spagna 2030','eni','enel 2030','IT0005582421','btp 4,15%') {
  foreach ($n in 1..30) { $r = Invoke-RestMethod "http://127.0.0.1:8766/api/obbligazioni?q=$([uri]::EscapeDataString($q))" -TimeoutSec 60; if ($r.stato -ne 'scarico') { break }; Start-Sleep 1 }
  "obbligazioni $q`: $($r.stato) $($r.data) -> $($r.n) trovate: $((($r.voci | Select-Object -First 3) | ForEach-Object { "$($_.isin) $($_.sigla) $($_.ced) $($_.scad)" }) -join '; ')"
}
foreach ($x in 'IWDA.AS','TUG=F') { try { $r = Invoke-RestMethod "http://127.0.0.1:8766/api/strumento?s=$([uri]::EscapeDataString($x))" -TimeoutSec 60; "$x`: $($r.d.Count) giorni, $($r.valuta)" } catch { "$x`: $($_.ErrorDetails.Message)" } }
Set-Content "$dati\segno.txt" 'x'
Chiudi
Installa @('/AGGIORNA=1')  # come fa il pulsante: deve riaprire l'app da solo
$null = Aspetta; if (-not (Test-Path "$dati\segno.txt")) { throw 'Impostazioni perse' }
'Aggiornamento ok: riaperta da sola, impostazioni conservate'
Chiudi
Start-Process "$app\unins000.exe" -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART' -Wait
foreach ($i in 1..30) { if (Test-Path $app) { Start-Sleep 1 } }
if ((Test-Path $app) -or (Test-Path $dati)) { throw 'Restano file dopo la disinstallazione' }
'Disinstallazione ok'
