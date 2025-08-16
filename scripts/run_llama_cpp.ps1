# PowerShell-Skript für llama.cpp-Server
# Erwartet: llama.cpp kompiliert und GGUF-Dateien in llm/models/

param(
    [string]$ModelFile = "llama-3.1-8b-instruct-Q4_K_M.gguf",
    [string]$LlamaCppPath = "llama.cpp",
    [int]$ContextSize = 4096,
    [int]$Port = 8080,
    [int]$Threads = 8
)

Write-Host "🦙 Starte llama.cpp-Server..." -ForegroundColor Green

# Prüfe ob llama.cpp-Server verfügbar ist
$ServerExe = Join-Path $LlamaCppPath "server.exe"
if (-not (Test-Path $ServerExe)) {
    # Alternative Pfade prüfen
    $AlternativePaths = @(
        "server.exe",
        "llama-server.exe", 
        "build\bin\Release\server.exe",
        "build\bin\server.exe"
    )
    
    $Found = $false
    foreach ($AltPath in $AlternativePaths) {
        if (Test-Path $AltPath) {
            $ServerExe = $AltPath
            $Found = $true
            break
        }
    }
    
    if (-not $Found) {
        Write-Host "❌ llama.cpp-Server nicht gefunden" -ForegroundColor Red
        Write-Host "Bitte llama.cpp kompilieren oder Pfad anpassen" -ForegroundColor Yellow
        Write-Host "Download: https://github.com/ggerganov/llama.cpp" -ForegroundColor Cyan
        exit 1
    }
}
Write-Host "✅ llama.cpp-Server gefunden: $ServerExe" -ForegroundColor Green

# Prüfe ob GGUF-Datei existiert
$ModelPath = Join-Path -Path ".." -ChildPath "llm\models\$ModelFile"
if (-not (Test-Path $ModelPath)) {
    Write-Host "❌ GGUF-Datei nicht gefunden: $ModelPath" -ForegroundColor Red
    Write-Host "Bitte GGUF-Modell in llm/models/ ablegen" -ForegroundColor Yellow
    exit 1
}
Write-Host "✅ GGUF-Modell gefunden: $ModelFile" -ForegroundColor Green

# Stoppe eventuell laufenden Server
Write-Host "🔄 Stoppe laufende llama.cpp-Server..." -ForegroundColor Yellow
Stop-Process -Name "server" -Force -ErrorAction SilentlyContinue
Stop-Process -Name "llama-server" -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2

# Bestimme GPU-Parameter (für RTX 3060 Ti)
$GpuLayers = 35  # Anpassbar je nach Modell und VRAM

# Server-Parameter
$ServerArgs = @(
    "-m", (Resolve-Path $ModelPath).Path,
    "-c", $ContextSize,
    "-t", $Threads,
    "--port", $Port,
    "--host", "127.0.0.1",
    "-ngl", $GpuLayers,
    "--chat-template", "llama3",
    "--log-disable"
)

Write-Host "🚀 Starte llama.cpp-Server..." -ForegroundColor Yellow
Write-Host "📁 Modell: $ModelFile" -ForegroundColor Cyan
Write-Host "🔧 Kontext: $ContextSize" -ForegroundColor Cyan
Write-Host "🎮 GPU-Layer: $GpuLayers" -ForegroundColor Cyan
Write-Host "🌐 Port: $Port" -ForegroundColor Cyan

try {
    # Starte Server im Hintergrund
    $ServerProcess = Start-Process -FilePath $ServerExe -ArgumentList $ServerArgs -PassThru -WindowStyle Hidden
    
    # Warte bis Server bereit ist
    Write-Host "⏳ Warte auf Server-Start..." -ForegroundColor Yellow
    $timeout = 60
    $count = 0
    do {
        Start-Sleep -Seconds 1
        $count++
        try {
            $response = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/v1/models" -Method GET -TimeoutSec 2
            break
        } catch {
            if ($count -ge $timeout) {
                Write-Host "❌ Timeout: Server nicht erreichbar" -ForegroundColor Red
                Stop-Process -Id $ServerProcess.Id -Force -ErrorAction SilentlyContinue
                exit 1
            }
        }
    } while ($count -lt $timeout)
    
    Write-Host "✅ llama.cpp-Server läuft" -ForegroundColor Green
    
    # Teste Server
    Write-Host "🧪 Teste Server..." -ForegroundColor Yellow
    $testPayload = @{
        model = "local-model"
        messages = @(
            @{
                role = "user"
                content = "Hallo, funktionierst du?"
            }
        )
        max_tokens = 50
        temperature = 0.7
    } | ConvertTo-Json -Depth 10
    
    try {
        $testResponse = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/v1/chat/completions" -Method POST -Body $testPayload -ContentType "application/json" -TimeoutSec 30
        Write-Host "✅ Server-Test erfolgreich" -ForegroundColor Green
        $reply = $testResponse.choices[0].message.content
        Write-Host "Antwort: $reply" -ForegroundColor Cyan
    } catch {
        Write-Host "⚠️ Server-Test fehlgeschlagen, aber Server läuft" -ForegroundColor Yellow
        Write-Host $_.Exception.Message -ForegroundColor Red
    }
    
    Write-Host "" -ForegroundColor White
    Write-Host "🎉 llama.cpp-Server ist bereit!" -ForegroundColor Green
    Write-Host "📡 API-Endpoint: http://127.0.0.1:$Port" -ForegroundColor Cyan
    Write-Host "🤖 Modell: $ModelFile" -ForegroundColor Cyan
    Write-Host "🚀 Starte jetzt die Streamlit-App: streamlit run app.py" -ForegroundColor Yellow
    Write-Host "💡 Zum Beenden: Ctrl+C" -ForegroundColor Yellow
    
    # Warte auf Beenden
    try {
        Wait-Process -Id $ServerProcess.Id
    } catch [System.Management.Automation.ProcessCommandException] {
        Write-Host "Server wurde beendet" -ForegroundColor Yellow
    }
    
} catch {
    Write-Host "❌ Fehler beim Starten des Servers" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}
