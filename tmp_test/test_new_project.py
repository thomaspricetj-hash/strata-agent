import sys
sys.path.insert(0, 'D:/agent')
from pathlib import Path
import tempfile

# Simulate new project creation logic
parent = Path(tempfile.gettempdir())
name = "test_strata_project"
new_path = parent / name
print(f"Parent: {parent}")
print(f"New path: {new_path}")
new_path.mkdir(parents=True, exist_ok=True)
print(f"Exists: {new_path.exists()}")
# List files
print("Created successfully")
# Cleanup
import shutil
shutil.rmtree(new_path)
print("Cleaned up")
