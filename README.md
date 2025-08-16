# 🤖 Lokale Chat-Anwendung

Eine vollständig lokale Chat-Anwendung mit **Streamlit**, **LLM** (über Ollama oder llama.cpp) und **Text-to-Speech** (über Piper). 100% privat, keine externen Netzwerkzugriffe.

## ✨ Features

- 🔒 **100% lokal**: Keine Internetverbindung erforderlich
- 🤖 **LLM-Support**: Ollama oder llama.cpp mit GGUF-Modellen
- 🗣️ **Text-to-Speech**: Lokale Sprachsynthese mit Piper
- 📱 **Moderne UI**: Streamlit-basiertes Chat-Interface
- ⚡ **Token-Streaming**: Echtzeit-Antwortgenerierung
- 🎛️ **Konfigurierbar**: Anpassbare Parameter für RTX 3060 Ti (8GB VRAM)
- 🛡️ **Offline-Guard**: Verhindert externe Netzwerkzugriffe
- 🧪 **Getestet**: Vollständige Unit-Tests mit Mock-Fallbacks

## 📁 Projektstruktur

```
LocalLLM/
├── app.py                          # Haupt-Streamlit-App
├── requirements.txt                # Python-Dependencies
├── README.md                       # Diese Datei
│
├── llm/
│   └── models/                     # GGUF-Modelle (manuell ablegen)
│       └── llama-3.1-8b-instruct-Q4_K_M.gguf
│
├── tts/
│   └── piper/
│       └── voices/                 # Piper-Stimmen (manuell ablegen)
│           ├── de_DE-kerstin.onnx
│           └── de_DE-kerstin.json
│
├── scripts/                        # Startskripte
│   ├── run_ollama_local.ps1        # Ollama (PowerShell)
│   ├── run_ollama_local.sh         # Ollama (Bash)
│   ├── run_llama_cpp.ps1           # llama.cpp (PowerShell)
│   └── run_llama_cpp.sh            # llama.cpp (Bash)
│
└── tests/                          # Unit-Tests
    ├── test_llm.py                 # LLM-Tests
    ├── test_tts.py                 # TTS-Tests
    └── run_tests.py                # Test-Runner
```

## 🚀 Schnellstart

### 1. Installation der Dependencies

```bash
pip install -r requirements.txt
```

### 2. Modelle und Stimmen ablegen

**GGUF-Modelle** (z.B. von Hugging Face):
```bash
# Beispiel: Llama 3.1 8B Instruct Q5_K_M (getestet)
# Lade das Modell herunter und lege es ab:
# llm/models/meta-llama-3.1-8b-instruct-abliterated.Q5_K_M.gguf
```

**Piper-Stimmen** (z.B. von GitHub):
```bash
# Beispiel: Deutsche Stimme "Ramona" (getestet)
# Lade herunter und lege ab:
# tts/piper/voices/de_DE-ramona-low.onnx
# tts/piper/voices/de_DE-ramona-low.onnx.json
```

### 3. LLM-Backend starten

#### Option A: Ollama

```powershell
# PowerShell (Windows) - Automatische Erkennung
cd scripts
.\\run_ollama_local.ps1

# ODER mit spezifischem Modell
.\\run_ollama_local.ps1 -ModelName "meta-llama-3.1-8b-abliterated" -ModelFile "meta-llama-3.1-8b-instruct-abliterated.Q5_K_M.gguf"
```

```bash
# Bash (Linux/macOS) - Automatische Erkennung  
cd scripts
./run_ollama_local.sh

# ODER mit spezifischem Modell
./run_ollama_local.sh "meta-llama-3.1-8b-abliterated" "meta-llama-3.1-8b-instruct-abliterated.Q5_K_M.gguf"
```

#### Option B: llama.cpp

```powershell
# PowerShell (Windows)
cd scripts
.\\run_llama_cpp.ps1 -ModelFile "llama-3.1-8b-instruct-Q4_K_M.gguf" -LlamaCppPath "path\\to\\llama.cpp"
```

```bash
# Bash (Linux/macOS)
cd scripts
./run_llama_cpp.sh "llama-3.1-8b-instruct-Q4_K_M.gguf" "path/to/llama.cpp"
```

### 4. Streamlit-App starten

```bash
streamlit run app.py
```

## 🔧 Detaillierte Einrichtung

### ⚠️ Wichtiger Hinweis: Modellnamen-Zuordnung

Die App konvertiert automatisch GGUF-Dateinamen zu Ollama-Modellnamen:
- `meta-llama-3.1-8b-instruct-abliterated.Q5_K_M.gguf` → `meta-llama-3.1-8b-abliterated:latest`
- Andere Modelle werden automatisch angepasst

### Ollama-Setup

1. **Ollama installieren**: [https://ollama.ai/](https://ollama.ai/)

2. **GGUF-Modell ablegen**:
   ```bash
   # Erstelle Verzeichnis falls nicht vorhanden
   mkdir -p llm/models
   
   # Lade GGUF-Modell herunter (Beispiel)
   # Lege es in llm/models/ ab
   ```

3. **Lokales Modelfile erstellen**:
   ```bash
   cd scripts
   # Das Skript erstellt automatisch ein Modelfile mit:
   # FROM ../llm/models/DEIN_MODELL.gguf
   ```

4. **Starten**:
   ```bash
   ./run_ollama_local.sh
   ```

### llama.cpp-Setup

1. **llama.cpp kompilieren**:
   ```bash
   git clone https://github.com/ggerganov/llama.cpp
   cd llama.cpp
   mkdir build && cd build
   cmake .. -DLLAMA_CUBLAS=ON  # Für GPU-Support
   cmake --build . --config Release
   ```

2. **Server starten**:
   ```bash
   cd scripts
   ./run_llama_cpp.sh "DEIN_MODELL.gguf" "/pfad/zu/llama.cpp"
   ```

### Piper-TTS-Setup

1. **Piper installieren**:
   ```bash
   # Linux/macOS
   pip install piper-tts
   
   # Windows
   # Lade Piper-Binary herunter oder installiere über pip
   ```

2. **Deutsche Stimmen herunterladen**:
   ```bash
   # Beispiel: Kerstin (deutsche Stimme)
   wget https://huggingface.co/rhasspy/piper-voices/resolve/main/de/de_DE/kerstin/medium/de_DE-kerstin-medium.onnx
   wget https://huggingface.co/rhasspy/piper-voices/resolve/main/de/de_DE/kerstin/medium/de_DE-kerstin-medium.onnx.json
   
   # Umbenennen und ablegen
   mv de_DE-kerstin-medium.onnx tts/piper/voices/de_DE-kerstin.onnx
   mv de_DE-kerstin-medium.onnx.json tts/piper/voices/de_DE-kerstin.json
   ```

## ⚙️ Konfiguration

### Standard-Einstellungen (RTX 3060 Ti, 8GB VRAM)

```python
# LLM-Parameter
CONTEXT_LENGTH = 4096      # Token-Kontext
TEMPERATURE = 0.7          # Kreativität
TOP_P = 0.9               # Nucleus Sampling
REPEAT_PENALTY = 1.1      # Wiederholungs-Strafe

# GPU-Parameter (llama.cpp)
GPU_LAYERS = 35           # Anzahl GPU-Layer
THREADS = 8               # CPU-Threads

# TTS-Parameter
SPEECH_SPEED = 1.0        # Sprechtempo
```

### Anpassung für andere Hardware

**Mehr VRAM (12GB+)**:
- Größere Modelle verwenden (Q5_K_M, Q6_K, Q8_0)
- Context Length erhöhen (8192, 16384)
- Mehr GPU-Layer (40-50)

**Weniger VRAM (6GB)**:
- Kleinere Modelle verwenden (Q3_K_M, Q4_0)
- Context Length reduzieren (2048)
- Weniger GPU-Layer (20-30)
- CPU-Offloading aktivieren

## 🧪 Tests ausführen

```bash
# Alle Tests
python tests/run_tests.py

# Einzelne Test-Module
python -m unittest tests.test_llm
python -m unittest tests.test_tts
```

## 🔒 Sicherheitsfeatures

### Offline-Guard
- Verhindert HTTP-Requests außerhalb von localhost (127.0.0.1)
- Validiert alle URL-Parameter
- Keine externen API-Calls möglich

### Daten-Privacy
- Keine Session-Persistierung
- Keine Logs oder Historie-Speicherung
- Alle Daten nur im RAM (st.session_state)
- Vollständig lokale Verarbeitung

## 🛠️ Erweiterte Nutzung

### Mock-Modus

Die App funktioniert auch ohne installierte LLM/TTS-Services:
- **Mock-LLM**: Simuliert Token-Streaming
- **Mock-TTS**: Generiert Stille-WAV-Dateien
- Perfekt zum Testen der UI und Logik

### Mehrere Modelle

```bash
# Verschiedene Modelle in llm/models/
llm/models/
├── llama-3.1-8b-instruct-Q4_K_M.gguf    # Balanced
├── mistral-7b-instruct-Q4_K_M.gguf      # Schnell
└── codellama-13b-instruct-Q3_K_M.gguf   # Code-Tasks
```

### Mehrere Stimmen

```bash
# Verschiedene Stimmen in tts/piper/voices/
tts/piper/voices/
├── de_DE-kerstin.onnx/.json              # Weiblich
├── de_DE-pavoque.onnx/.json              # Männlich
└── en_US-amy.onnx/.json                  # Englisch
```

## 🐛 Troubleshooting

### App zeigt keine LLM-Antworten
```bash
# 1. Prüfe ob Ollama läuft
Invoke-WebRequest -Uri "http://127.0.0.1:11434/api/tags" -UseBasicParsing

# 2. Prüfe verfügbare Modelle
ollama list

# 3. Teste Modell direkt
ollama run meta-llama-3.1-8b-abliterated:latest "Test"

# 4. Prüfe Modellname-Mapping in app.py (Zeile 282-283)
```

### Ollama startet nicht
```bash
# Service-Status prüfen (PowerShell)
Invoke-WebRequest -Uri "http://127.0.0.1:11434/api/tags" -UseBasicParsing

# Ports prüfen
netstat -an | findstr 11434

# Logs prüfen
ollama logs
```

### llama.cpp-Server Probleme
```bash
# CUDA-Support prüfen
nvidia-smi

# Server-Status
curl http://127.0.0.1:8080/v1/models

# Manueller Start
./server -m model.gguf -c 4096 --port 8080
```

### Piper-TTS Probleme
```bash
# Piper-Installation prüfen
piper --help

# Stimme testen
echo "Test" | piper --model voice.onnx --output-raw | aplay
```

### Streamlit-Probleme
```bash
# Cache löschen
streamlit cache clear

# Neustart mit Debug
streamlit run app.py --logger.level debug
```

## 📊 Performance-Optimierung

### VRAM-Optimierung
- **Q4_K_M Modelle**: Beste Balance zwischen Qualität und VRAM
- **Context-Länge**: Reduziere bei VRAM-Knappheit
- **Batch-Size**: Bei llama.cpp anpassen (`-b` Parameter)

### CPU-Optimierung
- **Thread-Anzahl**: Passe an CPU-Kerne an
- **NUMA**: Bei Multi-Socket-Systemen optimieren
- **CPU-Affinity**: Bei Hybridprozessoren setzen

### Disk-I/O
- **SSD empfohlen**: Für Modell-Loading
- **RAM-Disk**: Für beste Performance (temporär)

## 🤝 Beitragen

1. Fork das Repository
2. Erstelle einen Feature-Branch
3. Implementiere Änderungen mit Tests
4. Erstelle Pull Request

## 📜 Lizenz

MIT License - siehe LICENSE-Datei für Details.

## 🙏 Credits

- **Streamlit**: Web-UI Framework
- **Ollama**: Lokale LLM-Ausführung
- **llama.cpp**: High-Performance LLM-Inference
- **Piper**: Lokale Text-to-Speech
- **GGUF-Community**: Optimierte Modell-Formate
