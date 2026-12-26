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
Start-Process "$app\python\pythonw.exe" -ArgumentList '-s','-E',"`"$app\desktop.py`"" -WorkingDirectory $app
$p = Aspetta; if ($p.versione -ne $env:VERSIONE) { throw "Versione $($p.versione)" }
$a = Invoke-RestMethod http://127.0.0.1:8766/api/aggiornamento; if (-not $a.attivo) { throw 'Aggiornamenti spenti' }
"Avvio ok, versione $($p.versione)"; Get-Content "$dati\registro.txt" -ErrorAction SilentlyContinue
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
