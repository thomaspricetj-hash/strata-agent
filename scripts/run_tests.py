"""Run the agent test suites."""
import importlib
import pathlib
import sys
import traceback

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

TEST_DIR = pathlib.Path(__file__).resolve().parent.parent / "tests"
TEST_MODULES = sorted(
    f"tests.{p.stem}"
    for p in TEST_DIR.glob("test_*.py")
    if p.suffix == ".py" and p.stem != "test_structural"
)


def run() -> int:
    failures = 0
    for module_name in TEST_MODULES:
        try:
            module = importlib.import_module(module_name)
        except Exception as e:
            print(f"FAIL {module_name}: {e}")
            failures += 1
            continue
        for name in sorted(dir(module)):
            if not name.startswith("test_"):
                continue
            func = getattr(module, name)
            if not callable(func):
                continue
            try:
                func()
            except Exception as e:
                failures += 1
                print(f"FAIL {module_name}.{name}: {e}")
                traceback.print_exc()
            else:
                print(f"OK {module_name}.{name}")
    if failures:
        print(f"{failures} test(s) failed")
        return 1
    print("All tests passed")
    return 0

if __name__ == "__main__":
    sys.exit(run())
