"""Run basic tests."""
import sys
sys.path.insert(0, ".")
from pathlib import Path

def run():
    tests = [
        "tests.test_file_tools",
        "tests.test_memory",
    ]
    import importlib
    for t in tests:
        try:
            mod = importlib.import_module(t)
            # Run functions starting with test_
            for name in dir(mod):
                if name.startswith("test_"):
                    getattr(mod, name)()
            print(f"OK {t}")
        except Exception as e:
            print(f"FAIL {t}: {e}")
            return 1
    print("All tests passed")
    return 0

if __name__ == "__main__":
    sys.exit(run())
