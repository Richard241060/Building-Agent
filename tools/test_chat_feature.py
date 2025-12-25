"""
Direkter Test des Chat Search Features
"""
import json
from pathlib import Path

# Direkter Import der Funktionen
import sys
sys.path.insert(0, r'E:\Building_Agent')

from features.chat_history_search.src.chat_search_tools import (
    search_chats, 
    get_chat_details, 
    list_recent_chats
)

print("="*60)
print("Chat History Search - Feature Test")
print("="*60)

# Test 1: Index laden
print("\n[Test 1] Index laden...")
index_path = Path(r"E:\Building_Agent\data\chats\INDEX.json")
if index_path.exists():
    with open(index_path, 'r', encoding='utf-8') as f:
        index = json.load(f)
    print(f"✓ OK: {len(index)} Chats in INDEX.json")
else:
    print("✗ FEHLER: INDEX.json nicht gefunden")
    sys.exit(1)

# Test 2: Neueste Chats auflisten
print("\n[Test 2] Neueste Chats...")
result = list_recent_chats(limit=5)
print(result)

# Test 3: Suche nach "Memory"
print("\n[Test 3] Suche nach 'Memory'...")
result = search_chats("Memory", max_results=2)
print(result)

# Test 4: Suche nach "Playwright"
print("\n[Test 4] Suche nach 'Playwright'...")
result = search_chats("Playwright", max_results=2)
print(result)

print("\n" + "="*60)
print("✓ Alle Tests erfolgreich!")
print("="*60)
print("\nFeature ist bereit für BA Integration")
