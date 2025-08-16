#!/bin/bash
# Bash-Skript für llama.cpp-Server
# Erwartet: llama.cpp kompiliert und GGUF-Dateien in llm/models/

MODEL_FILE=${1:-"llama-3.1-8b-instruct-Q4_K_M.gguf"}
LLAMA_CPP_PATH=${2:-"llama.cpp"}
CONTEXT_SIZE=${3:-4096}
PORT=${4:-8080}
THREADS=${5:-8}

echo "🦙 Starte llama.cpp-Server..."

# Prüfe ob llama.cpp-Server verfügbar ist
SERVER_EXE="$LLAMA_CPP_PATH/server"

if [ ! -f "$SERVER_EXE" ]; then
    # Alternative Pfade prüfen
    ALTERNATIVE_PATHS=(
        "server"
        "llama-server"
        "build/bin/server"
        "build/bin/Release/server"
    )
    
    FOUND=false
    for ALT_PATH in "${ALTERNATIVE_PATHS[@]}"; do
        if [ -f "$ALT_PATH" ]; then
            SERVER_EXE="$ALT_PATH"
            FOUND=true
            break
        fi
    done
    
    if [ "$FOUND" = false ]; then
        echo "❌ llama.cpp-Server nicht gefunden"
        echo "Bitte llama.cpp kompilieren oder Pfad anpassen"
        echo "Download: https://github.com/ggerganov/llama.cpp"
        exit 1
    fi
fi
echo "✅ llama.cpp-Server gefunden: $SERVER_EXE"

# Prüfe ob GGUF-Datei existiert
MODEL_PATH="../llm/models/$MODEL_FILE"
if [ ! -f "$MODEL_PATH" ]; then
    echo "❌ GGUF-Datei nicht gefunden: $MODEL_PATH"
    echo "Bitte GGUF-Modell in llm/models/ ablegen"
    exit 1
fi
echo "✅ GGUF-Modell gefunden: $MODEL_FILE"

# Stoppe eventuell laufende Server
echo "🔄 Stoppe laufende llama.cpp-Server..."
pkill -f "server.*$MODEL_FILE" 2>/dev/null || true
pkill -f "llama-server" 2>/dev/null || true
sleep 2

# Bestimme GPU-Parameter (für RTX 3060 Ti)
GPU_LAYERS=35  # Anpassbar je nach Modell und VRAM

# Cleanup-Funktion
cleanup() {
    echo "🛑 Beende Server..."
    kill $SERVER_PID 2>/dev/null || true
    exit 0
}
trap cleanup SIGINT SIGTERM

echo "🚀 Starte llama.cpp-Server..."
echo "📁 Modell: $MODEL_FILE"
echo "🔧 Kontext: $CONTEXT_SIZE"
echo "🎮 GPU-Layer: $GPU_LAYERS"
echo "🌐 Port: $PORT"

# Starte Server im Hintergrund
"$SERVER_EXE" \
    -m "$(realpath "$MODEL_PATH")" \
    -c "$CONTEXT_SIZE" \
    -t "$THREADS" \
    --port "$PORT" \
    --host "127.0.0.1" \
    -ngl "$GPU_LAYERS" \
    --chat-template "llama3" \
    --log-disable &

SERVER_PID=$!

# Warte bis Server bereit ist
echo "⏳ Warte auf Server-Start..."
for i in {1..60}; do
    if curl -s http://127.0.0.1:$PORT/v1/models >/dev/null 2>&1; then
        break
    fi
    sleep 1
    if [ $i -eq 60 ]; then
        echo "❌ Timeout: Server nicht erreichbar"
        kill $SERVER_PID 2>/dev/null || true
        exit 1
    fi
done

echo "✅ llama.cpp-Server läuft"

# Teste Server
echo "🧪 Teste Server..."
TEST_PAYLOAD='{
  "model": "local-model",
  "messages": [
    {
      "role": "user",
      "content": "Hallo, funktionierst du?"
    }
  ],
  "max_tokens": 50,
  "temperature": 0.7
}'

if TEST_RESPONSE=$(curl -s -X POST \
    -H "Content-Type: application/json" \
    -d "$TEST_PAYLOAD" \
    http://127.0.0.1:$PORT/v1/chat/completions 2>/dev/null); then
    
    echo "✅ Server-Test erfolgreich"
    REPLY=$(echo "$TEST_RESPONSE" | grep -o '"content":"[^"]*"' | cut -d'"' -f4)
    echo "Antwort: $REPLY"
else
    echo "⚠️ Server-Test fehlgeschlagen, aber Server läuft"
fi

echo ""
echo "🎉 llama.cpp-Server ist bereit!"
echo "📡 API-Endpoint: http://127.0.0.1:$PORT"
echo "🤖 Modell: $MODEL_FILE"
echo "🚀 Starte jetzt die Streamlit-App: streamlit run app.py"
echo "💡 Zum Beenden: Ctrl+C"

# Warte auf Beenden
wait $SERVER_PID
