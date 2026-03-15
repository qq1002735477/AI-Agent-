import traceback

try:
    from src.memory.memory_system import Memory, MemorySystem
    print("Import successful!")
    print(f"Memory: {Memory}")
    print(f"MemorySystem: {MemorySystem}")
except Exception as e:
    print(f"Import failed: {e}")
    traceback.print_exc()
