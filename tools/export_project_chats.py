#!/usr/bin/env python3
"""
Exportiert ALLE Conversations MIT MESSAGES aus Claude.ai Projekten
Korrigierte Version - lädt Messages für jede Conversation einzeln
"""
import asyncio
import json
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout

# Projekt-Konfiguration
PROJECTS = [
    {
        'id': 15,
        'name': 'Programmier-Agent',
        'uuid': '019a4ef5-25b8-74f8-a155-075b3f8b457d'
    },
    {
        'id': 16,
        'name': 'Progammierende, lokale KI',
        'uuid': '019a5ab8-9f4b-702c-8646-6b06d21b5c59'
    }
]


def conversation_to_markdown(conv, project_name):
    """Konvertiert Conversation zu Markdown"""
    md = []
    
    # Header mit Projekt-Info
    md.append(f"# {conv['name']}")
    md.append(f"\n**Projekt:** {project_name}")
    md.append(f"**UUID:** {conv['uuid']}")
    md.append(f"**Created:** {conv['created_at'][:10]}")
    md.append(f"**Updated:** {conv['updated_at'][:10]}")
    md.append(f"**Messages:** {len(conv.get('chat_messages', []))}")
    md.append("\n---\n")
    
    # Messages
    messages = conv.get('chat_messages', [])
    for msg in messages:
        sender = msg.get('sender', 'unknown')
        timestamp = msg.get('created_at', '')[:19] if msg.get('created_at') else 'unknown'
        
        if sender == 'human':
            md.append(f"\n## 👤 User ({timestamp})\n")
        else:
            md.append(f"\n## 🤖 Claude ({timestamp})\n")
        
        # Text extrahieren
        text = msg.get('text', '')
        if not text and 'content' in msg:
            # Fallback: aus content array
            for content_item in msg.get('content', []):
                if content_item.get('type') == 'text':
                    text = content_item.get('text', '')
                    break
        
        md.append(text)
        md.append("\n")
    
    return '\n'.join(md)


async def fetch_conversation_details(page, org_uuid, conversation_uuid):
    """Lädt vollständige Conversation mit allen Messages"""
    try:
        conv_data = await page.evaluate("""
            async (args) => {
                const url = `https://claude.ai/api/organizations/${args.orgUuid}/chat_conversations/${args.convUuid}`;
                const response = await fetch(url);
                return await response.json();
            }
        """, {'orgUuid': org_uuid, 'convUuid': conversation_uuid})
        
        return conv_data
        
    except Exception as e:
        print(f"    Fehler beim Laden von {conversation_uuid}: {e}")
        return None


async def export_project(page, project, temp_dir):
    """Exportiert alle Conversations eines Projekts"""
    print(f"\n{'='*60}")
    print(f"Projekt #{project['id']}: {project['name']}")
    print(f"UUID: {project['uuid']}")
    print(f"{'='*60}\n")
    
    # Navigate to project
    project_url = f"https://claude.ai/project/{project['uuid']}"
    print(f"Navigiere zu {project_url}...")
    
    try:
        await page.goto(project_url, wait_until='domcontentloaded', timeout=30000)
        await asyncio.sleep(3)
    except PlaywrightTimeout:
        print("Warnung: Timeout beim Laden - versuche trotzdem fortzufahren...")
    
    # Get organization UUID
    print("Hole Organization UUID...")
    try:
        org_uuid = await page.evaluate("""
            async () => {
                const response = await fetch('/api/organizations');
                const orgs = await response.json();
                return orgs[0]?.uuid;
            }
        """)
        
        if not org_uuid:
            print("FEHLER: Organization UUID nicht gefunden")
            return []
            
        print(f"Organization UUID: {org_uuid}")
    except Exception as e:
        print(f"FEHLER beim Abrufen der Organization: {e}")
        return []
    
    # Fetch conversation list (nur UUIDs und Metadaten)
    print("Lade Conversation-Liste...")
    try:
        conv_list = await page.evaluate("""
            async (args) => {
                const url = `https://claude.ai/api/organizations/${args.orgUuid}/chat_conversations?project_uuid=${args.projectUuid}`;
                const response = await fetch(url);
                const data = await response.json();
                
                // Nur Basis-Metadaten
                return data.map(conv => ({
                    uuid: conv.uuid,
                    name: conv.name || 'Untitled',
                    created_at: conv.created_at,
                    updated_at: conv.updated_at
                }));
            }
        """, {'orgUuid': org_uuid, 'projectUuid': project['uuid']})
    except Exception as e:
        print(f"FEHLER beim Laden der Conversation-Liste: {e}")
        return []
    
    if not conv_list:
        print("Warnung: Keine Conversations gefunden")
        return []
    
    print(f"OK {len(conv_list)} Conversations gefunden")
    print(f"Lade jetzt Messages für jede Conversation (dauert ~{len(conv_list)//2} Minuten)...")
    print()
    
    # Lade Details für jede Conversation
    conversations = []
    failed_count = 0
    
    for i, conv_meta in enumerate(conv_list, 1):
        print(f"  [{i}/{len(conv_list)}] {conv_meta['name'][:50]}...", end='', flush=True)
        
        # Lade vollständige Conversation
        conv_full = await fetch_conversation_details(page, org_uuid, conv_meta['uuid'])
        
        if conv_full and conv_full.get('chat_messages'):
            conversations.append(conv_full)
            msg_count = len(conv_full.get('chat_messages', []))
            print(f" OK ({msg_count} msgs)")
        else:
            failed_count += 1
            print(f" LEER")
        
        # Rate-Limiting: 1 Request pro Sekunde
        if i < len(conv_list):  # Nicht nach letztem Request
            await asyncio.sleep(1)
    
    print()
    print(f"Erfolgreich geladen: {len(conversations)}/{len(conv_list)}")
    if failed_count > 0:
        print(f"Fehlgeschlagen/Leer: {failed_count}")
    
    # Create output directory
    output_dir = Path(temp_dir) / f"project_{project['id']}_chats"
    output_dir.mkdir(exist_ok=True)
    
    # Export to Markdown
    index_data = []
    
    for conv in conversations:
        # Sanitize filename
        safe_name = "".join(c if c.isalnum() or c in (' ', '-', '_') else '_' 
                          for c in conv['name'])
        safe_name = safe_name[:80]
        
        filename = f"{conv['created_at'][:10]}_{safe_name}.md"
        filepath = output_dir / filename
        
        # Write Markdown
        md_content = conversation_to_markdown(conv, project['name'])
        filepath.write_text(md_content, encoding='utf-8')
        
        # Index entry
        index_data.append({
            'filename': filename,
            'uuid': conv['uuid'],
            'name': conv['name'],
            'created': conv['created_at'][:10],
            'messages': len(conv.get('chat_messages', [])),
            'project': project['name']
        })
    
    # Write index
    index_file = output_dir / 'INDEX.json'
    index_file.write_text(
        json.dumps(index_data, indent=2, ensure_ascii=False), 
        encoding='utf-8'
    )
    
    print(f"OK Projekt #{project['id']} exportiert: {len(conversations)} Chats mit Messages")
    
    return index_data


async def main():
    """Hauptfunktion"""
    print("\n" + "="*60)
    print("Claude.ai Projekt-Chat Exporter v2.0")
    print("MIT vollständigen Messages")
    print("="*60)
    
    # Temp directory
    temp_dir = tempfile.mkdtemp(prefix='claude_export_')
    print(f"\nTemp-Verzeichnis: {temp_dir}")
    
    try:
        async with async_playwright() as p:
            print("\nStarte Browser...")
            print("WICHTIG: Du musst bei Claude.ai eingeloggt sein!")
            print("Falls Login erforderlich: Browser bleibt offen (90 Sek.)\n")
            
            # User Data Directory für persistente Session
            user_data_dir = Path.home() / '.playwright_claude_session'
            user_data_dir.mkdir(exist_ok=True)
            
            browser = await p.chromium.launch_persistent_context(
                user_data_dir=str(user_data_dir),
                headless=False,
                viewport={'width': 1280, 'height': 720},
                args=['--disable-blink-features=AutomationControlled']
            )
            
            page = await browser.new_page()
            
            # Check if logged in
            print("Pruefe Login-Status...")
            await page.goto('https://claude.ai', wait_until='domcontentloaded')
            await asyncio.sleep(3)
            
            # Warte auf Login wenn nötig
            current_url = page.url
            if 'login' in current_url.lower() or 'auth' in current_url.lower():
                print("\n" + "Warnung "*30)
                print("LOGIN ERFORDERLICH!")
                print("Bitte logge dich im Browser ein.")
                print("Du hast 90 Sekunden Zeit...")
                print("Warnung "*30 + "\n")
                await asyncio.sleep(90)
            
            # Export projects
            all_indices = []
            start_time = datetime.now()
            
            for project in PROJECTS:
                index_data = await export_project(page, project, temp_dir)
                all_indices.extend(index_data)
                await asyncio.sleep(2)
            
            elapsed = (datetime.now() - start_time).total_seconds()
            
            # Cleanup
            await browser.close()
            
            # Create combined archive
            print(f"\n{'='*60}")
            print("Erstelle Gesamt-Archiv...")
            print(f"{'='*60}\n")
            
            # Combine all project exports
            combined_dir = Path(temp_dir) / 'all_project_chats'
            combined_dir.mkdir(exist_ok=True)
            
            for project in PROJECTS:
                project_dir = Path(temp_dir) / f"project_{project['id']}_chats"
                if project_dir.exists():
                    for md_file in project_dir.glob('*.md'):
                        shutil.copy2(md_file, combined_dir)
            
            # Combined index
            combined_index = combined_dir / 'INDEX.json'
            combined_index.write_text(
                json.dumps(all_indices, indent=2, ensure_ascii=False),
                encoding='utf-8'
            )
            
            # Create tar.gz in current directory
            output_archive = Path.cwd() / 'project_chats_v2.tar.gz'
            
            import tarfile
            with tarfile.open(output_archive, 'w:gz') as tar:
                tar.add(combined_dir, arcname='all_project_chats')
            
            print("\n" + "="*60)
            print("EXPORT ABGESCHLOSSEN")
            print("="*60)
            print(f"\nGesamt: {len(all_indices)} Conversations")
            print(f"Dauer: {int(elapsed//60)}m {int(elapsed%60)}s")
            print(f"Output: {output_archive}")
            
            # Statistics
            total_messages = sum(item['messages'] for item in all_indices)
            print(f"\nStatistik:")
            for project in PROJECTS:
                items = [item for item in all_indices if item['project'] == project['name']]
                count = len(items)
                msgs = sum(item['messages'] for item in items)
                print(f"  - {project['name']}: {count} Chats, {msgs} Messages")
            
            print(f"\nGesamt Messages: {total_messages}")
                
    finally:
        # Cleanup temp directory
        try:
            shutil.rmtree(temp_dir)
            print(f"\nTemp-Verzeichnis geloescht: {temp_dir}")
        except Exception as e:
            print(f"Warnung: Konnte Temp-Verzeichnis nicht loeschen: {e}")


if __name__ == '__main__':
    asyncio.run(main())
