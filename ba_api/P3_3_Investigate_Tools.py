"""
P3.3: BA Tools Investigation
Test if BA10 loads tools correctly
"""

import sys
from pathlib import Path

# Add BA directory to path
BA_PATH = Path("E:/Building_Agent")
sys.path.insert(0, str(BA_PATH))

print("="*60)
print("P3.3: BA TOOLS INVESTIGATION")
print("="*60)
print()

print("1. Importing BA10...")
try:
    from ba1_0_v3_with_tools import BA10
    print("   ✅ BA10 imported successfully")
except Exception as e:
    print(f"   ❌ Failed to import BA10: {e}")
    sys.exit(1)

print("\n2. Creating BA10 instance...")
try:
    ba = BA10()
    print("   ✅ BA10 instance created")
except Exception as e:
    print(f"   ❌ Failed to create BA10: {e}")
    sys.exit(1)

print("\n3. Checking BA10 attributes...")
attrs = dir(ba)
print(f"   Total attributes: {len(attrs)}")

# Check for tool-related attributes
tool_attrs = [attr for attr in attrs if 'tool' in attr.lower()]
print(f"\n   Tool-related attributes: {len(tool_attrs)}")
for attr in tool_attrs:
    print(f"     - {attr}")

print("\n4. Checking tool_handler...")
if hasattr(ba, 'tool_handler'):
    print("   ✅ ba.tool_handler exists")
    tool_handler = ba.tool_handler
    
    if tool_handler is None:
        print("   ⚠️  ba.tool_handler is None")
    else:
        print(f"   Type: {type(tool_handler)}")
        
        # Check tool_handler attributes
        if hasattr(tool_handler, 'loaded_tools'):
            print("   ✅ tool_handler.loaded_tools exists")
            loaded_tools = tool_handler.loaded_tools
            
            if loaded_tools:
                print(f"   ✅ {len(loaded_tools)} tools loaded:")
                for tool_name in loaded_tools.keys():
                    print(f"      - {tool_name}")
            else:
                print("   ⚠️  loaded_tools is empty")
        else:
            print("   ❌ tool_handler.loaded_tools not found")
            
        # Check other tool_handler attributes
        print("\n   tool_handler attributes:")
        th_attrs = [attr for attr in dir(tool_handler) if not attr.startswith('_')]
        for attr in th_attrs[:10]:  # First 10
            print(f"     - {attr}")
else:
    print("   ❌ ba.tool_handler not found")

print("\n5. Checking ba.loaded_tools (direct)...")
if hasattr(ba, 'loaded_tools'):
    print("   ✅ ba.loaded_tools exists")
    loaded_tools = ba.loaded_tools
    if loaded_tools:
        print(f"   {len(loaded_tools)} tools in ba.loaded_tools:")
        for tool_name in loaded_tools.keys():
            print(f"     - {tool_name}")
    else:
        print("   ⚠️  ba.loaded_tools is empty")
else:
    print("   ⚠️  ba.loaded_tools not found (this is expected)")

print("\n" + "="*60)
print("INVESTIGATION COMPLETE")
print("="*60)
