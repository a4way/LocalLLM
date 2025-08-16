#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Lokale Chat-Anwendung mit Streamlit
- LLM über Ollama oder llama.cpp
- TTS über Piper (lokal)
- Keine externen Netzwerkzugriffe
"""

import streamlit as st
import requests
import json
import os
import time
import subprocess
import wave
import io
import re
from typing import Dict, Any, Optional, Generator, List


# Offline-Guard: Nur localhost erlauben
def validate_localhost_url(url: str) -> bool:
    """Überprüft, ob URL nur localhost/127.0.0.1 verwendet"""
    return url.startswith(('http://127.0.0.1', 'http://localhost'))


class LLMClient:
    """Basis-Klasse für LLM-Clients"""
    
    def __init__(self, base_url: str, model: str):
        if not validate_localhost_url(base_url):
            raise ValueError("Nur localhost-URLs sind erlaubt!")
        self.base_url = base_url.rstrip('/')
        self.model = model
    
    def generate_stream(self, messages: List[Dict], **kwargs) -> Generator[str, None, None]:
        """Generiert Stream von Tokens"""
        raise NotImplementedError
    
    def is_available(self) -> bool:
        """Prüft ob LLM-Service verfügbar ist"""
        try:
            # Ollama verwendet Port 11434 und /api/tags
            # llama.cpp verwendet normalerweise Port 8080 und /v1/models
            if ":11434" in self.base_url:
                endpoint = "/api/tags"
            else:
                endpoint = "/v1/models"
            response = requests.get(f"{self.base_url}{endpoint}", timeout=2)
            return response.status_code == 200
        except:
            return False


class OllamaClient(LLMClient):
    """Ollama-Client für lokale GGUF-Modelle"""
    
    def generate_stream(self, messages: List[Dict], **kwargs) -> Generator[str, None, None]:
        """Stream-Generierung über Ollama"""
        try:
            payload = {
                "model": self.model,
                "messages": messages,
                "stream": True,
                "options": {
                    "num_ctx": kwargs.get("context_length", 4096),
                    "temperature": kwargs.get("temperature", 0.7),
                    "top_p": kwargs.get("top_p", 0.9),
                    "repeat_penalty": kwargs.get("repeat_penalty", 1.1)
                }
            }
            
            response = requests.post(f"{self.base_url}/api/chat", 
                                   json=payload, stream=True, timeout=30)
            
            for line in response.iter_lines():
                if line:
                    try:
                        data = json.loads(line.decode('utf-8'))
                        if "message" in data and "content" in data["message"]:
                            yield data["message"]["content"]
                        if data.get("done", False):
                            break
                    except json.JSONDecodeError:
                        continue
                        
        except Exception as e:
            yield f"[Ollama Fehler: {e}]"


class LlamaCppClient(LLMClient):
    """llama.cpp-Server Client (OpenAI-kompatibel)"""
    
    def generate_stream(self, messages: List[Dict], **kwargs) -> Generator[str, None, None]:
        """Stream-Generierung über llama.cpp"""
        try:
            payload = {
                "model": self.model,
                "messages": messages,
                "stream": True,
                "max_tokens": kwargs.get("max_tokens", 1024),
                "temperature": kwargs.get("temperature", 0.7),
                "top_p": kwargs.get("top_p", 0.9),
                "frequency_penalty": kwargs.get("repeat_penalty", 1.1) - 1.0
            }
            
            headers = {"Content-Type": "application/json"}
            response = requests.post(f"{self.base_url}/v1/chat/completions", 
                                   json=payload, headers=headers, stream=True, timeout=30)
            
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    if line_str.startswith('data: '):
                        data_str = line_str[6:]
                        if data_str.strip() == '[DONE]':
                            break
                        try:
                            data = json.loads(data_str)
                            if "choices" in data and len(data["choices"]) > 0:
                                delta = data["choices"][0].get("delta", {})
                                if "content" in delta:
                                    yield delta["content"]
                        except json.JSONDecodeError:
                            continue
                            
        except Exception as e:
            yield f"[llama.cpp Fehler: {e}]"


class MockLLMClient(LLMClient):
    """Mock-Client für Tests ohne echtes LLM"""
    
    def __init__(self):
        self.model = "mock-model"
    
    def generate_stream(self, messages: List[Dict], **kwargs) -> Generator[str, None, None]:
        """Simuliert Token-Stream"""
        mock_response = "Das ist eine Mock-Antwort von einem simulierten LLM. Diese Nachricht wird Wort für Wort gestreamt."
        words = mock_response.split()
        
        for i, word in enumerate(words):
            if i == 0:
                yield word
            else:
                yield f" {word}"
            time.sleep(0.1)  # Simuliere Latenz
    
    def is_available(self) -> bool:
        return True


class PiperTTS:
    """Lokale TTS über Piper"""
    
    def __init__(self, voice_path: str = None):
        self.voice_path = voice_path or "tts/piper/voices/de_DE-kerstin.onnx"
        self.config_path = voice_path.replace('.onnx', '.json') if voice_path else "tts/piper/voices/de_DE-kerstin.json"
    
    def is_available(self) -> bool:
        """Prüft ob Piper und Stimme verfügbar sind"""
        return (os.path.exists(self.voice_path) and 
                os.path.exists(self.config_path) and
                self._check_piper_executable())
    
    def _check_piper_executable(self) -> bool:
        """Prüft ob Piper-Binary verfügbar ist"""
        try:
            subprocess.run(["piper", "--help"], capture_output=True, check=True)
            return True
        except:
            return False
    
    def text_to_speech(self, text: str, speed: float = 1.0) -> Optional[bytes]:
        """Konvertiert Text zu WAV-Audio"""
        if not self.is_available():
            return self._generate_mock_wav()
        
        try:
            # Sätze trennen für bessere Aussprache
            sentences = self._split_sentences(text)
            audio_parts = []
            
            for sentence in sentences:
                if sentence.strip():
                    cmd = [
                        "piper",
                        "--model", self.voice_path,
                        "--config", self.config_path,
                        "--output-raw"
                    ]
                    
                    if speed != 1.0:
                        cmd.extend(["--length-scale", str(1.0/speed)])
                    
                    result = subprocess.run(cmd, input=sentence, text=True, 
                                          capture_output=True, check=True)
                    audio_parts.append(result.stdout.encode())
            
            # Kombiniere Audio-Teile zu WAV
            return self._create_wav_from_raw(b''.join(audio_parts))
            
        except Exception as e:
            st.error(f"TTS Fehler: {e}")
            return self._generate_mock_wav()
    
    def _split_sentences(self, text: str) -> List[str]:
        """Teilt Text in Sätze"""
        # Einfache Satz-Trennung
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def _create_wav_from_raw(self, raw_audio: bytes, sample_rate: int = 22050) -> bytes:
        """Erstellt WAV-Datei aus Raw-Audio"""
        buffer = io.BytesIO()
        
        with wave.open(buffer, 'wb') as wav_file:
            wav_file.setnchannels(1)  # Mono
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(raw_audio)
        
        return buffer.getvalue()
    
    def _generate_mock_wav(self) -> bytes:
        """Generiert Mock-WAV für Tests"""
        # Erzeuge 1 Sekunde Stille als WAV
        sample_rate = 22050
        duration = 1.0
        samples = int(sample_rate * duration)
        
        buffer = io.BytesIO()
        with wave.open(buffer, 'wb') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(b'\x00\x00' * samples)
        
        return buffer.getvalue()


def get_available_voices() -> List[str]:
    """Findet verfügbare Piper-Stimmen"""
    voices_dir = "tts/piper/voices"
    if not os.path.exists(voices_dir):
        return ["de_DE-kerstin.onnx (Mock)"]
    
    voices = []
    for file in os.listdir(voices_dir):
        if file.endswith('.onnx'):
            voices.append(file)
    
    if not voices:
        voices.append("de_DE-kerstin.onnx (Mock)")
    
    return voices


def get_available_models() -> List[str]:
    """Findet verfügbare GGUF-Modelle"""
    models_dir = "llm/models"
    if not os.path.exists(models_dir):
        return ["llama-3.1-8b-instruct-Q4_K_M.gguf (Mock)"]
    
    models = []
    for file in os.listdir(models_dir):
        if file.endswith('.gguf'):
            models.append(file)
    
    if not models:
        models.append("llama-3.1-8b-instruct-Q4_K_M.gguf (Mock)")
    
    return models


def initialize_llm_client(backend: str, model: str) -> LLMClient:
    """Initialisiert LLM-Client basierend auf Backend"""
    if backend == "Ollama":
        # Konvertiere GGUF-Dateiname zu Ollama-Modellname
        if model.endswith('.gguf'):
            if 'meta-llama-3.1-8b-instruct-abliterated' in model:
                ollama_model = "meta-llama-3.1-8b-abliterated:latest"
            else:
                # Fallback: entferne .gguf und verwende ersten Teil
                ollama_model = model.replace('.gguf', '').split('-')[0:3]
                ollama_model = '-'.join(ollama_model) + ":latest"
        else:
            ollama_model = model
            
        client = OllamaClient("http://127.0.0.1:11434", ollama_model)
        if client.is_available():
            return client
    elif backend == "llama.cpp":
        client = LlamaCppClient("http://127.0.0.1:8080", model)
        if client.is_available():
            return client
    
    # Fallback auf Mock
    st.warning(f"{backend} nicht verfügbar - verwende Mock-LLM")
    return MockLLMClient()


def main():
    """Haupt-Streamlit-App"""
    st.set_page_config(
        page_title="Lokale Chat-App",
        page_icon="🤖",
        layout="wide"
    )
    
    st.title("🤖 Lokale Chat-Anwendung")
    st.caption("100% lokal - kein Internet erforderlich")
    
    # Sidebar für Einstellungen
    with st.sidebar:
        st.header("⚙️ Einstellungen")
        
        # LLM-Einstellungen
        st.subheader("LLM")
        backend = st.selectbox("Backend", ["Ollama", "llama.cpp"], index=0)
        available_models = get_available_models()
        model = st.selectbox("Modell", available_models, index=0)
        
        # LLM-Parameter
        context_length = st.slider("Kontext-Länge", 1024, 8192, 4096, 512)
        temperature = st.slider("Temperatur", 0.1, 2.0, 0.7, 0.1)
        top_p = st.slider("Top-P", 0.1, 1.0, 0.9, 0.05)
        repeat_penalty = st.slider("Repeat Penalty", 1.0, 1.5, 1.1, 0.05)
        
        st.divider()
        
        # TTS-Einstellungen
        st.subheader("Text-to-Speech")
        available_voices = get_available_voices()
        voice = st.selectbox("Stimme", available_voices, index=0)
        speech_speed = st.slider("Sprechtempo", 0.5, 2.0, 1.0, 0.1)
        enable_tts = st.checkbox("TTS aktivieren", value=False)
        
        st.divider()
        
        # Reset-Button
        if st.button("🗑️ Chat löschen", use_container_width=True):
            st.session_state.messages = []
            st.rerun()
    
    # Session State initialisieren
    if "messages" not in st.session_state:
        st.session_state.messages = []
    
    # LLM-Client initialisieren
    if "llm_client" not in st.session_state or st.session_state.get("current_backend") != backend:
        st.session_state.llm_client = initialize_llm_client(backend, model.split(" (Mock)")[0])
        st.session_state.current_backend = backend
    
    # TTS-Client initialisieren
    if "tts_client" not in st.session_state:
        voice_path = f"tts/piper/voices/{voice.split(' (Mock)')[0]}"
        st.session_state.tts_client = PiperTTS(voice_path)
    
    # Status-Anzeige
    col1, col2 = st.columns(2)
    with col1:
        llm_status = "🟢 Verfügbar" if st.session_state.llm_client.is_available() else "🔴 Mock-Modus"
        st.info(f"LLM ({backend}): {llm_status}")
    with col2:
        tts_status = "🟢 Verfügbar" if st.session_state.tts_client.is_available() else "🔴 Mock-Modus"
        st.info(f"TTS: {tts_status}")
    
    # Chat-Verlauf anzeigen
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            
            # Audio-Wiedergabe für Assistant-Nachrichten
            if message["role"] == "assistant" and "audio" in message and enable_tts:
                st.audio(message["audio"], format="audio/wav")
    
    # Chat-Input
    if prompt := st.chat_input("Nachricht eingeben..."):
        # User-Nachricht hinzufügen
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Assistant-Antwort generieren
        with st.chat_message("assistant"):
            message_placeholder = st.empty()
            full_response = ""
            
            # Stream-Generierung
            llm_params = {
                "context_length": context_length,
                "temperature": temperature,
                "top_p": top_p,
                "repeat_penalty": repeat_penalty
            }
            
            for token in st.session_state.llm_client.generate_stream(st.session_state.messages, **llm_params):
                full_response += token
                message_placeholder.markdown(full_response + "▌")
            
            message_placeholder.markdown(full_response)
            
            # TTS generieren
            audio_data = None
            if enable_tts and full_response.strip():
                with st.spinner("Audio wird generiert..."):
                    audio_data = st.session_state.tts_client.text_to_speech(full_response, speech_speed)
                
                if audio_data:
                    st.audio(audio_data, format="audio/wav")
            
            # Assistant-Nachricht speichern
            assistant_message = {"role": "assistant", "content": full_response}
            if audio_data:
                assistant_message["audio"] = audio_data
            
            st.session_state.messages.append(assistant_message)


if __name__ == "__main__":
    main()
