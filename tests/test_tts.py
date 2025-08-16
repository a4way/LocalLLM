#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unit-Tests für TTS-Module
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import sys
import os
import wave
import io

# Füge das Parent-Verzeichnis zum Python-Pfad hinzu
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import PiperTTS


class TestPiperTTS(unittest.TestCase):
    """Tests für Piper-TTS"""
    
    def setUp(self):
        self.tts = PiperTTS("test_voice.onnx")
    
    def test_voice_path_initialization(self):
        """Test: Voice-Pfad wird korrekt gesetzt"""
        tts = PiperTTS("custom/voice.onnx")
        self.assertEqual(tts.voice_path, "custom/voice.onnx")
        self.assertEqual(tts.config_path, "custom/voice.json")
        
        # Default-Pfad
        tts_default = PiperTTS()
        self.assertEqual(tts_default.voice_path, "tts/piper/voices/de_DE-kerstin.onnx")
        self.assertEqual(tts_default.config_path, "tts/piper/voices/de_DE-kerstin.json")
    
    def test_sentence_splitting(self):
        """Test: Satz-Trennung funktioniert korrekt"""
        test_texts = [
            ("Hallo Welt! Wie geht es dir? Gut, danke.", 
             ["Hallo Welt", "Wie geht es dir", "Gut, danke"]),
            ("Ein Satz ohne Punkt", 
             ["Ein Satz ohne Punkt"]),
            ("Erster Satz. Zweiter Satz! Dritter Satz?", 
             ["Erster Satz", "Zweiter Satz", "Dritter Satz"]),
            ("", [])
        ]
        
        for text, expected in test_texts:
            result = self.tts._split_sentences(text)
            self.assertEqual(result, expected, f"Fehler bei Text: '{text}'")
    
    def test_mock_wav_generation(self):
        """Test: Mock-WAV-Generierung erzeugt gültiges WAV"""
        wav_data = self.tts._generate_mock_wav()
        
        # Prüfe dass Daten generiert wurden
        self.assertIsInstance(wav_data, bytes)
        self.assertGreater(len(wav_data), 44)  # WAV-Header ist mindestens 44 Bytes
        
        # Prüfe WAV-Header
        self.assertEqual(wav_data[:4], b'RIFF')
        self.assertEqual(wav_data[8:12], b'WAVE')
        
        # Versuche WAV-Datei zu lesen
        try:
            buffer = io.BytesIO(wav_data)
            with wave.open(buffer, 'rb') as wav_file:
                # Prüfe WAV-Parameter
                self.assertEqual(wav_file.getnchannels(), 1)  # Mono
                self.assertEqual(wav_file.getsampwidth(), 2)  # 16-bit
                self.assertEqual(wav_file.getframerate(), 22050)  # Sample Rate
                
                # Prüfe dass Frames vorhanden sind
                frames = wav_file.getnframes()
                self.assertGreater(frames, 0)
                
        except wave.Error as e:
            self.fail(f"Generierte WAV-Datei ist ungültig: {e}")
    
    def test_raw_to_wav_conversion(self):
        """Test: Raw-Audio zu WAV-Konvertierung"""
        # Simuliere Raw-Audio-Daten (1 Sekunde Stille, 16-bit, 22050 Hz)
        sample_rate = 22050
        raw_audio = b'\x00\x00' * sample_rate  # 1 Sekunde Stille
        
        wav_data = self.tts._create_wav_from_raw(raw_audio, sample_rate)
        
        # Prüfe WAV-Header
        self.assertEqual(wav_data[:4], b'RIFF')
        self.assertEqual(wav_data[8:12], b'WAVE')
        
        # Versuche WAV-Datei zu lesen
        try:
            buffer = io.BytesIO(wav_data)
            with wave.open(buffer, 'rb') as wav_file:
                self.assertEqual(wav_file.getnchannels(), 1)
                self.assertEqual(wav_file.getsampwidth(), 2)
                self.assertEqual(wav_file.getframerate(), sample_rate)
                self.assertEqual(wav_file.getnframes(), sample_rate)  # 1 Sekunde
        except wave.Error as e:
            self.fail(f"WAV-Konvertierung fehlgeschlagen: {e}")
    
    @patch('subprocess.run')
    @patch('os.path.exists')
    def test_availability_check(self, mock_exists, mock_run):
        """Test: Verfügbarkeits-Check funktioniert"""
        # Mock: Dateien existieren, Piper verfügbar
        mock_exists.side_effect = lambda path: True
        mock_run.return_value = Mock(returncode=0)
        
        self.assertTrue(self.tts.is_available())
        
        # Mock: Dateien existieren nicht
        mock_exists.side_effect = lambda path: False
        self.assertFalse(self.tts.is_available())
        
        # Mock: Piper nicht verfügbar
        mock_exists.side_effect = lambda path: True
        mock_run.side_effect = Exception("Command not found")
        self.assertFalse(self.tts.is_available())
    
    @patch.object(PiperTTS, 'is_available')
    def test_text_to_speech_mock_fallback(self, mock_available):
        """Test: TTS fällt auf Mock zurück wenn nicht verfügbar"""
        mock_available.return_value = False
        
        result = self.tts.text_to_speech("Hallo Welt")
        
        # Sollte Mock-WAV zurückgeben
        self.assertIsInstance(result, bytes)
        self.assertGreater(len(result), 44)  # WAV-Header
        
        # Prüfe WAV-Header
        self.assertEqual(result[:4], b'RIFF')
        self.assertEqual(result[8:12], b'WAVE')
    
    @patch.object(PiperTTS, 'is_available')
    @patch('subprocess.run')
    def test_text_to_speech_with_piper(self, mock_run, mock_available):
        """Test: TTS mit echtem Piper (gemockt)"""
        mock_available.return_value = True
        
        # Mock Piper-Ausgabe (Raw-Audio)
        mock_result = Mock()
        mock_result.stdout = b'\x00\x01' * 1000  # Fake Raw-Audio
        mock_run.return_value = mock_result
        
        result = self.tts.text_to_speech("Hallo Welt!")
        
        # Prüfe dass Piper aufgerufen wurde
        mock_run.assert_called()
        
        # Prüfe WAV-Ausgabe
        self.assertIsInstance(result, bytes)
        self.assertEqual(result[:4], b'RIFF')
        self.assertEqual(result[8:12], b'WAVE')
    
    @patch.object(PiperTTS, 'is_available')
    @patch('subprocess.run')
    def test_speech_speed_parameter(self, mock_run, mock_available):
        """Test: Sprechtempo-Parameter wird korrekt übertragen"""
        mock_available.return_value = True
        mock_run.return_value = Mock(stdout=b'\x00\x01' * 100)
        
        # Test verschiedene Geschwindigkeiten
        speeds = [0.5, 1.0, 1.5, 2.0]
        
        for speed in speeds:
            self.tts.text_to_speech("Test", speed=speed)
            
            if speed != 1.0:
                # Prüfe dass length-scale Parameter gesetzt wurde
                call_args = mock_run.call_args[0][0]  # Erstes Argument (cmd)
                self.assertIn("--length-scale", call_args)
                scale_index = call_args.index("--length-scale") + 1
                scale_value = float(call_args[scale_index])
                expected_scale = 1.0 / speed
                self.assertAlmostEqual(scale_value, expected_scale, places=2)


class TestTTSIntegration(unittest.TestCase):
    """Integrations-Tests für TTS"""
    
    def test_empty_text_handling(self):
        """Test: Leerer Text wird korrekt behandelt"""
        tts = PiperTTS()
        
        result = tts.text_to_speech("")
        self.assertIsInstance(result, bytes)
        
        result = tts.text_to_speech("   ")
        self.assertIsInstance(result, bytes)
    
    def test_long_text_handling(self):
        """Test: Langer Text wird in Sätze aufgeteilt"""
        tts = PiperTTS()
        
        long_text = "Dies ist der erste Satz. " * 10 + "Dies ist der letzte Satz!"
        
        # Sollte nicht crashen
        result = tts.text_to_speech(long_text)
        self.assertIsInstance(result, bytes)
    
    def test_special_characters(self):
        """Test: Sonderzeichen werden korrekt behandelt"""
        tts = PiperTTS()
        
        special_texts = [
            "Hallo! Wie geht's?",
            "Test mit Umlauten: äöüß",
            "Zahlen: 123, 456.78",
            "Email: test@example.com",
            "URL: https://example.com"
        ]
        
        for text in special_texts:
            result = tts.text_to_speech(text)
            self.assertIsInstance(result, bytes)
            self.assertGreater(len(result), 44)  # Mindestens WAV-Header


if __name__ == "__main__":
    # Führe Tests aus
    unittest.main(verbosity=2)
