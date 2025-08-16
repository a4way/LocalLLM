#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test-Runner für alle Unit-Tests
"""

import unittest
import sys
import os

# Füge das Parent-Verzeichnis zum Python-Pfad hinzu
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def run_all_tests():
    """Führt alle Tests aus"""
    # Entdecke alle Test-Module
    loader = unittest.TestLoader()
    suite = loader.discover('tests', pattern='test_*.py')
    
    # Führe Tests aus
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Ergebnis-Summary
    print("\n" + "="*60)
    print(f"Tests ausgeführt: {result.testsRun}")
    print(f"Erfolgreich: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Fehlgeschlagen: {len(result.failures)}")
    print(f"Fehler: {len(result.errors)}")
    
    if result.failures:
        print("\nFehlgeschlagene Tests:")
        for test, traceback in result.failures:
            print(f"  - {test}")
    
    if result.errors:
        print("\nTest-Fehler:")
        for test, traceback in result.errors:
            print(f"  - {test}")
    
    # Exit-Code setzen
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    exit_code = run_all_tests()
    sys.exit(exit_code)
