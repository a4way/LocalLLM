#!/bin/bash
# Bash-Skript für lokales Ollama mit GGUF-Modellen
# Erwartet: Ollama installiert und GGUF-Dateien in llm/models/

# Automatische Modellerkennung wenn nicht angegeben
if [ -z "$1" ] && [ -z "$2" ]; then
    MODELS_DIR="../llm/models"
    if [ -d "$MODELS_DIR" ]; then
        AVAILABLE_MODEL=$(find "$MODELS_DIR" -name "*.gguf" -type f | head -n 1)
        if [ -n "$AVAILABLE_MODEL" ]; then
            MODEL_FILE=$(basename "$AVAILABLE_MODEL")
            echo "🔍 Automatisch erkanntes Modell: $MODEL_FILE"
        fi
    fi
fi

MODEL_FILE=${2:-${MODEL_FILE:-"llama-3.1-8b-instruct-Q4_K_M.gguf"}}

# Automatische Modellnamens-Generierung
if [ -z "$1" ] && [ -n "$MODEL_FILE" ]; then
    if [[ "$MODEL_FILE" == *"meta-llama-3.1-8b-instruct-abliterated"* ]]; then
        MODEL_NAME="meta-llama-3.1-8b-abliterated"
    else
        # Fallback: ersten 3 Teile des Dateinamens verwenden
        MODEL_NAME=$(echo "$MODEL_FILE" | sed 's/\.gguf$//' | cut -d'-' -f1-3)
    fi
    echo "🏷️ Generierter Modellname: $MODEL_NAME"
fi

MODEL_NAME=${1:-${MODEL_NAME:-"llama-3.1-8b-instruct-Q4_K_M"}}

echo "🤖 Starte lokales Ollama mit GGUF-Modell..."

# Prüfe ob Ollama installiert ist
if ! command -v ollama &> /dev/null; then
    echo "❌ Ollama nicht gefunden. Bitte installieren: https://ollama.ai/"
    exit 1
fi
echo "✅ Ollama gefunden"

# Prüfe ob GGUF-Datei existiert
MODEL_PATH="../llm/models/$MODEL_FILE"
if [ ! -f "$MODEL_PATH" ]; then
    echo "❌ GGUF-Datei nicht gefunden: $MODEL_PATH"
    echo "Bitte GGUF-Modell in llm/models/ ablegen"
    exit 1
fi
echo "✅ GGUF-Modell gefunden: $MODEL_FILE"

# Erstelle Modelfile für lokales GGUF
MODELFILE_PATH="Modelfile.$MODEL_NAME"
cat > "$MODELFILE_PATH" << EOF
FROM ../llm/models/$MODEL_FILE

# Modell-Parameter für RTX 3060 Ti (8GB VRAM)
PARAMETER num_ctx 4096
PARAMETER temperature 0.7
PARAMETER top_p 0.9
PARAMETER repeat_penalty 1.1

# System-Prompt (optional)
SYSTEM Du bist ein hilfsbereit KI-Assistent, der ausschließlich auf Deutsch antwortet.
EOF

echo "✅ Modelfile erstellt: $MODELFILE_PATH"

# Stoppe eventuell laufenden Ollama-Service
echo "🔄 Stoppe Ollama-Service..."
pkill -f "ollama serve" 2>/dev/null || true
sleep 2

# Starte Ollama-Service im Hintergrund
echo "🚀 Starte Ollama-Service..."
ollama serve &
OLLAMA_PID=$!

# Warte bis Service bereit ist
echo "⏳ Warte auf Ollama-Service..."
for i in {1..30}; do
    if curl -s http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
        break
    fi
    sleep 1
    if [ $i -eq 30 ]; then
        echo "❌ Timeout: Ollama-Service nicht erreichbar"
        kill $OLLAMA_PID 2>/dev/null || true
        exit 1
    fi
done
echo "✅ Ollama-Service läuft"

# Erstelle/Aktualisiere Modell
echo "📦 Erstelle Modell '$MODEL_NAME'..."
if ollama create "$MODEL_NAME" -f "$MODELFILE_PATH"; then
    echo "✅ Modell '$MODEL_NAME' erstellt"
else
    echo "❌ Fehler beim Erstellen des Modells"
    kill $OLLAMA_PID 2>/dev/null || true
    exit 1
fi

# Teste Modell
echo "🧪 Teste Modell..."
if TEST_RESPONSE=$(echo "Hallo, funktionierst du?" | ollama run "$MODEL_NAME" 2>/dev/null); then
    echo "✅ Modell-Test erfolgreich"
    echo "Antwort: $TEST_RESPONSE"
else
    echo "⚠️ Modell-Test fehlgeschlagen, aber Service läuft"
fi

echo ""
echo "🎉 Ollama ist bereit!"
echo "📡 Service läuft auf: http://127.0.0.1:11434"
echo "🤖 Modell: $MODEL_NAME"
echo "🚀 Starte jetzt die Streamlit-App: streamlit run app.py"

# Cleanup
rm -f "$MODELFILE_PATH"

# Warte auf Beenden
echo "Drücke Ctrl+C zum Beenden..."
wait $OLLAMA_PID
