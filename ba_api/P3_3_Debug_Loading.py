"""
P3.3: Debug Tool Loading
Check what's actually loaded in ba.loaded_tools
"""

import sys
from pathlib import Path

# Add BA directory to path
BA_PATH = Path("E:/Building_Agent")
sys.path.insert(0, str(BA_PATH))

print("="*60)
print("P3.3: DEBUG TOOL LOADING")
print("="*60)
print()

print("1. Importing BA10...")
from ba1_0_v3_with_tools import BA10

print("2. Creating BA10 instance...")
ba = BA10()

print("\n3. Checking loaded_tools details...")
print(f"   Total tools: {len(ba.loaded_tools)}")
print()

# Check first tool in detail
if ba.loaded_tools:
    first_tool_name = list(ba.loaded_tools.keys())[0]
    first_tool = ba.loaded_tools[first_tool_name]
    
    print(f"4. Inspecting first tool: {first_tool_name}")
    print(f"   Type: {type(first_tool)}")
    print(f"   Manifest keys: {list(first_tool.manifest.keys())}")
    print(f"   Execution config:")
    if 'execution' in first_tool.manifest:
        exec_config = first_tool.manifest['execution']
        for key, value in exec_config.items():
            print(f"      {key}: {value}")
    print()
    
    # Try to load the module
    print("5. Testing module loading...")
    try:
        first_tool._load_module()
        print(f"   ✅ Module loaded: {first_tool._module}")
        print(f"   Module attributes: {[a for a in dir(first_tool._module) if not a.startswith('_')][:10]}")
    except Exception as e:
        print(f"   ❌ Module load failed: {e}")
        import traceback
        traceback.print_exc()
    print()
    
    # Try to instantiate class
    print("6. Testing class instantiation...")
    try:
        first_tool._instantiate_class()
        print(f"   ✅ Class instantiated: {first_tool._instance}")
        print(f"   Instance type: {type(first_tool._instance)}")
        if first_tool._instance:
            methods = [m for m in dir(first_tool._instance) if not m.startswith('_')]
            print(f"   Instance methods: {methods}")
    except Exception as e:
        print(f"   ❌ Instantiation failed: {e}")
        import traceback
        traceback.print_exc()
    print()
    
    # Try to execute
    print("7. Testing execution (if ba_memory_stats)...")
    if first_tool_name == "ba_memory_stats":
        try:
            result = first_tool.execute()
            print(f"   Result: {result}")
        except Exception as e:
            print(f"   ❌ Execution failed: {e}")

print()
print("="*60)
print("DEBUG COMPLETE")
print("="*60)
