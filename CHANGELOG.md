# Changelog

Alle wichtigen Änderungen an diesem Projekt werden hier dokumentiert.

## [v1.1.0] - 2025-08-16

### 🚀 Neu hinzugefügt
- **Automatische Modellname-Zuordnung**: GGUF-Dateinamen werden automatisch zu korrekten Ollama-Modellnamen konvertiert
- **Automatische Modellerkennung**: Startskripte erkennen automatisch verfügbare GGUF-Modelle im `llm/models/` Verzeichnis
- **Verbesserte Fehlerbehandlung**: Detaillierte Troubleshooting-Anleitung für häufige Probleme

### 🔧 Verbesserungen
- **Startskripte**: Intelligente Parameter-Erkennung ohne manuelle Eingabe
- **README**: Aktualisiert mit echten, getesteten Modell- und Stimmen-Beispielen
- **Ollama-Integration**: Robustere Verbindung und bessere Fehlermeldungen

### 🐛 Behobene Fehler
- **Modellname-Mapping**: App zeigt jetzt korrekt Antworten vom lokalen LLM
- **GGUF-Erkennung**: Korrekte Konvertierung von Dateinamen zu Ollama-Modellnamen
- **PowerShell-Kompatibilität**: Verbesserte Skripte für Windows-Umgebungen

### 📚 Dokumentation
- **Troubleshooting**: Neue Sektion für häufige Probleme
- **Modellnamen-Zuordnung**: Erklärung der automatischen Konvertierung
- **Echte Beispiele**: Dokumentation basiert auf tatsächlich getesteten Komponenten

### ✅ Getestete Konfiguration
- **LLM**: `meta-llama-3.1-8b-instruct-abliterated.Q5_K_M.gguf` → `meta-llama-3.1-8b-abliterated:latest`
- **TTS**: `de_DE-ramona-low.onnx` + `.json`
- **Hardware**: RTX 3060 Ti (8GB VRAM)
- **System**: Windows 11 mit PowerShell

---

## [v1.0.0] - 2025-08-16

### 🎉 Erste Veröffentlichung
- **Vollständige lokale Chat-Anwendung** mit Streamlit
- **LLM-Support** für Ollama und llama.cpp
- **Text-to-Speech** mit Piper (ONNX-Stimmen)
- **100% offline** - keine externen Netzwerkzugriffe
- **Mock-Fallbacks** für alle Services
- **Umfassende Tests** (23 Unit-Tests)
- **Automatisierte Startskripte** für Windows und Linux
- **RTX 3060 Ti optimiert** (8GB VRAM)

### 📁 Projektstruktur
```
LocalLLM/
├── app.py                          # Haupt-Streamlit-App
├── requirements.txt                # Python-Dependencies
├── README.md                       # Dokumentation
├── llm/models/                     # GGUF-Modelle
├── tts/piper/voices/              # Piper-Stimmen
├── scripts/                        # Startskripte
└── tests/                          # Unit-Tests
```
