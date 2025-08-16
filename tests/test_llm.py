#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unit-Tests für LLM-Module
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import sys
import os
import json
from io import StringIO

# Füge das Parent-Verzeichnis zum Python-Pfad hinzu
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import OllamaClient, LlamaCppClient, MockLLMClient


class TestMockLLMClient(unittest.TestCase):
    """Tests für Mock-LLM-Client"""
    
    def setUp(self):
        self.client = MockLLMClient()
    
    def test_mock_client_available(self):
        """Test: Mock-Client ist immer verfügbar"""
        self.assertTrue(self.client.is_available())
    
    def test_mock_client_streaming(self):
        """Test: Mock-Client liefert deterministische Token-Streams"""
        messages = [{"role": "user", "content": "Hallo"}]
        
        # Sammle alle Tokens
        tokens = list(self.client.generate_stream(messages))
        
        # Prüfe dass Tokens generiert wurden
        self.assertGreater(len(tokens), 0)
        
        # Prüfe dass alle Tokens Strings sind
        for token in tokens:
            self.assertIsInstance(token, str)
        
        # Kombiniere Tokens zu vollständiger Antwort
        full_response = "".join(tokens)
        self.assertIn("Mock-Antwort", full_response)
        self.assertIn("simulierten LLM", full_response)
    
    def test_mock_client_deterministic(self):
        """Test: Mock-Client liefert deterministische Ergebnisse"""
        messages = [{"role": "user", "content": "Test"}]
        
        # Führe Stream zweimal aus
        tokens1 = list(self.client.generate_stream(messages))
        tokens2 = list(self.client.generate_stream(messages))
        
        # Ergebnisse sollten identisch sein
        self.assertEqual(tokens1, tokens2)


class TestOllamaClient(unittest.TestCase):
    """Tests für Ollama-Client"""
    
    def setUp(self):
        self.client = OllamaClient("http://127.0.0.1:11434", "test-model")
    
    def test_localhost_validation(self):
        """Test: Nur localhost-URLs werden akzeptiert"""
        # Gültige URLs
        valid_urls = [
            "http://127.0.0.1:11434",
            "http://localhost:11434"
        ]
        
        for url in valid_urls:
            try:
                client = OllamaClient(url, "test-model")
                self.assertEqual(client.base_url, url)
            except ValueError:
                self.fail(f"Gültige URL wurde abgelehnt: {url}")
        
        # Ungültige URLs
        invalid_urls = [
            "http://example.com:11434",
            "https://api.openai.com",
            "http://192.168.1.100:11434"
        ]
        
        for url in invalid_urls:
            with self.assertRaises(ValueError):
                OllamaClient(url, "test-model")
    
    @patch('requests.get')
    def test_availability_check(self, mock_get):
        """Test: Verfügbarkeits-Check funktioniert"""
        # Mock erfolgreiche Antwort
        mock_response = Mock()
        mock_response.status_code = 200
        mock_get.return_value = mock_response
        
        self.assertTrue(self.client.is_available())
        mock_get.assert_called_with("http://127.0.0.1:11434/api/tags", timeout=2)
        
        # Mock fehlgeschlagene Antwort
        mock_response.status_code = 404
        self.assertFalse(self.client.is_available())
    
    @patch('requests.post')
    def test_stream_generation(self, mock_post):
        """Test: Stream-Generierung funktioniert"""
        # Mock Response-Stream
        mock_responses = [
            b'{"message":{"content":"Hallo"},"done":false}',
            b'{"message":{"content":" Welt"},"done":false}',
            b'{"message":{"content":"!"},"done":true}'
        ]
        
        mock_response = Mock()
        mock_response.iter_lines.return_value = mock_responses
        mock_post.return_value = mock_response
        
        messages = [{"role": "user", "content": "Test"}]
        tokens = list(self.client.generate_stream(messages))
        
        expected_tokens = ["Hallo", " Welt", "!"]
        self.assertEqual(tokens, expected_tokens)
    
    @patch('requests.post')
    def test_error_handling(self, mock_post):
        """Test: Fehlerbehandlung funktioniert"""
        # Mock Request-Exception
        mock_post.side_effect = Exception("Connection failed")
        
        messages = [{"role": "user", "content": "Test"}]
        tokens = list(self.client.generate_stream(messages))
        
        # Sollte Fehler-Token enthalten
        self.assertEqual(len(tokens), 1)
        self.assertIn("Ollama Fehler", tokens[0])


class TestLlamaCppClient(unittest.TestCase):
    """Tests für llama.cpp-Client"""
    
    def setUp(self):
        self.client = LlamaCppClient("http://127.0.0.1:8080", "test-model")
    
    def test_localhost_validation(self):
        """Test: Nur localhost-URLs werden akzeptiert"""
        # Gültige URLs
        valid_urls = [
            "http://127.0.0.1:8080",
            "http://localhost:8080"
        ]
        
        for url in valid_urls:
            try:
                client = LlamaCppClient(url, "test-model")
                self.assertEqual(client.base_url, url)
            except ValueError:
                self.fail(f"Gültige URL wurde abgelehnt: {url}")
        
        # Ungültige URLs
        invalid_urls = [
            "http://example.com:8080",
            "https://api.openai.com",
            "http://192.168.1.100:8080"
        ]
        
        for url in invalid_urls:
            with self.assertRaises(ValueError):
                LlamaCppClient(url, "test-model")
    
    @patch('requests.get')
    def test_availability_check(self, mock_get):
        """Test: Verfügbarkeits-Check funktioniert"""
        # Mock erfolgreiche Antwort
        mock_response = Mock()
        mock_response.status_code = 200
        mock_get.return_value = mock_response
        
        self.assertTrue(self.client.is_available())
        mock_get.assert_called_with("http://127.0.0.1:8080/v1/models", timeout=2)
    
    @patch('requests.post')
    def test_stream_generation(self, mock_post):
        """Test: Stream-Generierung funktioniert"""
        # Mock SSE-Stream
        mock_responses = [
            b'data: {"choices":[{"delta":{"content":"Hallo"}}]}',
            b'data: {"choices":[{"delta":{"content":" Welt"}}]}',
            b'data: {"choices":[{"delta":{"content":"!"}}]}',
            b'data: [DONE]'
        ]
        
        mock_response = Mock()
        mock_response.iter_lines.return_value = mock_responses
        mock_post.return_value = mock_response
        
        messages = [{"role": "user", "content": "Test"}]
        tokens = list(self.client.generate_stream(messages))
        
        expected_tokens = ["Hallo", " Welt", "!"]
        self.assertEqual(tokens, expected_tokens)


class TestStreamingBehavior(unittest.TestCase):
    """Tests für Streaming-Verhalten"""
    
    def test_streaming_latency(self):
        """Test: Streaming hat niedrige Latenz"""
        import time
        
        client = MockLLMClient()
        messages = [{"role": "user", "content": "Test"}]
        
        start_time = time.time()
        first_token = None
        
        for token in client.generate_stream(messages):
            if first_token is None:
                first_token = token
                first_token_time = time.time()
                break
        
        # Erster Token sollte schnell kommen (< 1 Sekunde)
        latency = first_token_time - start_time
        self.assertLess(latency, 1.0)
        self.assertIsNotNone(first_token)
    
    def test_streaming_consistency(self):
        """Test: Stream ist konsistent und vollständig"""
        client = MockLLMClient()
        messages = [{"role": "user", "content": "Erzähle eine Geschichte"}]
        
        # Sammle alle Tokens
        tokens = []
        for token in client.generate_stream(messages):
            tokens.append(token)
            # Prüfe dass jeder Token ein String ist
            self.assertIsInstance(token, str)
        
        # Prüfe dass mindestens ein Token generiert wurde
        self.assertGreater(len(tokens), 0)
        
        # Kombiniere zu vollständiger Antwort
        full_response = "".join(tokens)
        
        # Prüfe dass Antwort nicht leer ist
        self.assertGreater(len(full_response.strip()), 0)


if __name__ == "__main__":
    # Führe Tests aus
    unittest.main(verbosity=2)
