#!/usr/bin/env python3
"""
DEBUG v2: Robuster mit Error-Handling
"""
import asyncio
import json
from pathlib import Path
from playwright.async_api import async_playwright

PROJECT_UUID = '019a5ab8-9f4b-702c-8646-6b06d21b5c59'  # Projekt #16

async def debug_api():
    """Debuggt die API-Responses"""
    
    user_data_dir = Path.home() / '.playwright_claude_session'
    
    async with async_playwright() as p:
        print("Starte Browser...")
        browser = await p.chromium.launch_persistent_context(
            user_data_dir=str(user_data_dir),
            headless=False,
            viewport={'width': 1280, 'height': 720}
        )
        
        page = await browser.new_page()
        
        # Login check
        print("Navigiere zu claude.ai...")
        await page.goto('https://claude.ai', wait_until='domcontentloaded', timeout=60000)
        await asyncio.sleep(5)
        
        current_url = page.url
        print(f"Aktuelle URL: {current_url}")
        
        if 'login' in current_url.lower() or 'auth' in current_url.lower():
            print("\n⚠️ LOGIN erforderlich - 90 Sekunden Zeit")
            await asyncio.sleep(90)
            current_url = page.url
            print(f"URL nach Login: {current_url}")
        
        # Zum Projekt navigieren
        project_url = f"https://claude.ai/project/{PROJECT_UUID}"
        print(f"\nNavigiere zu {project_url}")
        await page.goto(project_url, wait_until='domcontentloaded', timeout=60000)
        await asyncio.sleep(5)
        
        print(f"Projekt-URL geladen: {page.url}")
        
        # Check ob wir auf der Projekt-Seite sind
        page_title = await page.title()
        print(f"Page Title: {page_title}")
        
        # Test 1: Einfacher API-Test
        print("\n=== Test 1: Organizations API ===")
        try:
            result = await page.evaluate("""
                async () => {
                    try {
                        const response = await fetch('/api/organizations');
                        const text = await response.text();
                        
                        // Prüfe ob JSON oder HTML
                        if (text.startsWith('<!DOCTYPE') || text.startsWith('<html')) {
                            return { error: 'Got HTML instead of JSON', html: text.substring(0, 200) };
                        }
                        
                        const data = JSON.parse(text);
                        return { success: true, data: data };
                    } catch (e) {
                        return { error: e.toString() };
                    }
                }
            """)
            
            if result.get('error'):
                print(f"❌ Fehler: {result['error']}")
                if 'html' in result:
                    print(f"   HTML-Start: {result['html']}")
            else:
                orgs = result['data']
                print(f"✅ Organizations API funktioniert: {len(orgs)} orgs")
                org_uuid = orgs[0]['uuid']
                print(f"   Org UUID: {org_uuid}")
                
                # Test 2: Conversations API
                print("\n=== Test 2: Conversations API ===")
                conv_result = await page.evaluate(f"""
                    async () => {{
                        try {{
                            const url = '/api/organizations/{org_uuid}/chat_conversations?project_uuid={PROJECT_UUID}';
                            console.log('Fetching:', url);
                            
                            const response = await fetch(url);
                            const text = await response.text();
                            
                            if (text.startsWith('<!DOCTYPE') || text.startsWith('<html')) {{
                                return {{ error: 'Got HTML', html: text.substring(0, 200) }};
                            }}
                            
                            const data = JSON.parse(text);
                            console.log('Conversations:', data.length);
                            
                            return {{ 
                                success: true, 
                                count: data.length,
                                first: data[0] || null,
                                sample_keys: data[0] ? Object.keys(data[0]) : []
                            }};
                        }} catch (e) {{
                            return {{ error: e.toString() }};
                        }}
                    }}
                """)
                
                if conv_result.get('error'):
                    print(f"❌ Conversations API Fehler: {conv_result['error']}")
                    if 'html' in conv_result:
                        print(f"   HTML: {conv_result['html']}")
                else:
                    print(f"✅ Conversations API: {conv_result['count']} chats")
                    print(f"   Keys in Conversation: {conv_result['sample_keys']}")
                    
                    first = conv_result.get('first')
                    if first:
                        print(f"   Name: {first.get('name', 'N/A')}")
                        print(f"   UUID: {first.get('uuid', 'N/A')}")
                        
                        # Check chat_messages
                        if 'chat_messages' in first:
                            msgs = first.get('chat_messages', [])
                            print(f"   chat_messages in response: JA ({len(msgs)} messages)")
                            
                            if len(msgs) > 0:
                                msg = msgs[0]
                                print(f"\n   ✅ Messages gefunden!")
                                print(f"   Erste Message Keys: {list(msg.keys())}")
                                print(f"   Sender: {msg.get('sender')}")
                                text = msg.get('text', '')[:100]
                                print(f"   Text: {text}")
                            else:
                                print(f"   ⚠️ chat_messages ist leeres Array")
                        else:
                            print(f"   ❌ KEIN chat_messages Feld!")
                            print(f"   Alle Keys: {list(first.keys())}")
                            
                            # Test 3: Einzelne Conversation laden
                            conv_uuid = first.get('uuid')
                            print(f"\n=== Test 3: Einzelne Conversation laden ===")
                            print(f"   UUID: {conv_uuid}")
                            
                            single_result = await page.evaluate(f"""
                                async () => {{
                                    try {{
                                        const url = '/api/organizations/{org_uuid}/chat_conversations/{conv_uuid}';
                                        console.log('Fetching single:', url);
                                        
                                        const response = await fetch(url);
                                        const text = await response.text();
                                        
                                        if (text.startsWith('<!DOCTYPE') || text.startsWith('<html')) {{
                                            return {{ error: 'Got HTML', html: text.substring(0, 200) }};
                                        }}
                                        
                                        const data = JSON.parse(text);
                                        
                                        return {{
                                            success: true,
                                            keys: Object.keys(data),
                                            has_messages: 'chat_messages' in data,
                                            message_count: data.chat_messages ? data.chat_messages.length : 0,
                                            first_message: data.chat_messages && data.chat_messages[0] ? {{
                                                sender: data.chat_messages[0].sender,
                                                text_preview: (data.chat_messages[0].text || '').substring(0, 100)
                                            }} : null
                                        }};
                                    }} catch (e) {{
                                        return {{ error: e.toString() }};
                                    }}
                                }}
                            """)
                            
                            if single_result.get('error'):
                                print(f"   ❌ Fehler: {single_result['error']}")
                            else:
                                print(f"   Keys: {single_result['keys']}")
                                print(f"   has_messages: {single_result['has_messages']}")
                                print(f"   message_count: {single_result['message_count']}")
                                
                                if single_result.get('first_message'):
                                    msg = single_result['first_message']
                                    print(f"\n   ✅ SUCCESS! Messages sind da!")
                                    print(f"   Sender: {msg['sender']}")
                                    print(f"   Text: {msg['text_preview']}")
                                else:
                                    print(f"\n   ❌ Auch einzeln: KEINE Messages")
        
        except Exception as e:
            print(f"❌ Exception: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            print("\nBrowser bleibt offen - prüfe manuell die Network-Requests")
            print("Drücke Enter zum Beenden...")
            input()
            await browser.close()

if __name__ == '__main__':
    asyncio.run(debug_api())
