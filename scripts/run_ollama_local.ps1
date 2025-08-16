# PowerShell-Skript für lokales Ollama mit GGUF-Modellen
# Erwartet: Ollama installiert und GGUF-Dateien in llm/models/

param(
    [string]$ModelName = "",
    [string]$ModelFile = ""
)

# Automatische Modellerkennung wenn nicht angegeben
if (-not $ModelFile) {
    $ModelsDir = "..\llm\models"
    if (Test-Path $ModelsDir) {
        $AvailableModels = Get-ChildItem -Path $ModelsDir -Filter "*.gguf" | Select-Object -First 1
        if ($AvailableModels) {
            $ModelFile = $AvailableModels.Name
            Write-Host "🔍 Automatisch erkanntes Modell: $ModelFile" -ForegroundColor Cyan
        }
    }
}

# Automatische Modellnamens-Generierung
if (-not $ModelName -and $ModelFile) {
    if ($ModelFile -like "*meta-llama-3.1-8b-instruct-abliterated*") {
        $ModelName = "meta-llama-3.1-8b-abliterated"
    } else {
        # Fallback: ersten 3 Teile des Dateinamens verwenden
        $ModelName = ($ModelFile -replace "\.gguf$", "") -split "-" | Select-Object -First 3 | Join-String -Separator "-"
    }
    Write-Host "🏷️ Generierter Modellname: $ModelName" -ForegroundColor Cyan
}

# Fallback-Werte
if (-not $ModelName) { $ModelName = "llama-3.1-8b-instruct-Q4_K_M" }
if (-not $ModelFile) { $ModelFile = "llama-3.1-8b-instruct-Q4_K_M.gguf" }

Write-Host "🤖 Starte lokales Ollama mit GGUF-Modell..." -ForegroundColor Green

# Prüfe ob Ollama installiert ist
try {
    ollama --version | Out-Null
    Write-Host "✅ Ollama gefunden" -ForegroundColor Green
} catch {
    Write-Host "❌ Ollama nicht gefunden. Bitte installieren: https://ollama.ai/" -ForegroundColor Red
    exit 1
}

# Prüfe ob GGUF-Datei existiert
$ModelPath = Join-Path -Path ".." -ChildPath "llm\models\$ModelFile"
if (-not (Test-Path $ModelPath)) {
    Write-Host "❌ GGUF-Datei nicht gefunden: $ModelPath" -ForegroundColor Red
    Write-Host "Bitte GGUF-Modell in llm/models/ ablegen" -ForegroundColor Yellow
    exit 1
}

Write-Host "✅ GGUF-Modell gefunden: $ModelFile" -ForegroundColor Green

# Erstelle Modelfile für lokales GGUF
$ModelfilePath = "Modelfile.$ModelName"
$ModelfileContent = @"
FROM ../llm/models/$ModelFile

# Modell-Parameter für RTX 3060 Ti (8GB VRAM)
PARAMETER num_ctx 4096
PARAMETER temperature 0.7
PARAMETER top_p 0.9
PARAMETER repeat_penalty 1.1

# System-Prompt (optional)
SYSTEM Du bist ein hilfsbereit KI-Assistent, der ausschließlich auf Deutsch antwortet.
"@

$ModelfileContent | Out-File -FilePath $ModelfilePath -Encoding UTF8
Write-Host "✅ Modelfile erstellt: $ModelfilePath" -ForegroundColor Green

# Stoppe eventuell laufenden Ollama-Service
Write-Host "🔄 Stoppe Ollama-Service..." -ForegroundColor Yellow
try {
    ollama serve --help | Out-Null
    Stop-Process -Name "ollama" -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
} catch {}

# Starte Ollama-Service im Hintergrund
Write-Host "🚀 Starte Ollama-Service..." -ForegroundColor Yellow
Start-Process -FilePath "ollama" -ArgumentList "serve" -WindowStyle Hidden

# Warte bis Service bereit ist
Write-Host "⏳ Warte auf Ollama-Service..." -ForegroundColor Yellow
$timeout = 30
$count = 0
do {
    Start-Sleep -Seconds 1
    $count++
    try {
        $response = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -Method GET -TimeoutSec 2
        break
    } catch {
        if ($count -ge $timeout) {
            Write-Host "❌ Timeout: Ollama-Service nicht erreichbar" -ForegroundColor Red
            exit 1
        }
    }
} while ($count -lt $timeout)

Write-Host "✅ Ollama-Service läuft" -ForegroundColor Green

# Erstelle/Aktualisiere Modell
Write-Host "📦 Erstelle Modell '$ModelName'..." -ForegroundColor Yellow
try {
    ollama create $ModelName -f $ModelfilePath
    Write-Host "✅ Modell '$ModelName' erstellt" -ForegroundColor Green
} catch {
    Write-Host "❌ Fehler beim Erstellen des Modells" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}

# Teste Modell
Write-Host "🧪 Teste Modell..." -ForegroundColor Yellow
try {
    $testResponse = ollama run $ModelName "Hallo, funktionierst du?"
    Write-Host "✅ Modell-Test erfolgreich" -ForegroundColor Green
    Write-Host "Antwort: $testResponse" -ForegroundColor Cyan
} catch {
    Write-Host "⚠️ Modell-Test fehlgeschlagen, aber Service läuft" -ForegroundColor Yellow
}

Write-Host "" -ForegroundColor White
Write-Host "🎉 Ollama ist bereit!" -ForegroundColor Green
Write-Host "📡 Service läuft auf: http://127.0.0.1:11434" -ForegroundColor Cyan
Write-Host "🤖 Modell: $ModelName" -ForegroundColor Cyan
Write-Host "🚀 Starte jetzt die Streamlit-App: streamlit run app.py" -ForegroundColor Yellow

# Cleanup
Remove-Item -Path $ModelfilePath -Force -ErrorAction SilentlyContinue
