"""Auto-generate documentation from code."""
import os
from pathlib import Path
import inspect
import importlib.util

def generate_module_docs(module_path: Path, output_path: Path, package_root: Path = None):
    # Try import by package name first to support relative imports
    try:
        if package_root:
            rel = module_path.relative_to(package_root.parent)
            module_name = str(rel.with_suffix('')).replace(os.sep, '.')
            # Ensure top-level package name
            if module_name.startswith('strata_agent'):
                import importlib
                module = importlib.import_module(module_name)
            else:
                raise ImportError('Not a package module')
        else:
            raise ImportError('No package root')
    except Exception:
        # Fallback to spec load for stand-alone files
        try:
            spec = importlib.util.spec_from_file_location("module", module_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
        except Exception as e:
            output_path.write_text(f"# Documentation for {module_path.name}\n\nError loading module: {e}", encoding="utf-8")
            return
    
    lines = [
        f"# Documentation for {module_path.name}",
        "",
        f"Module: {module_path}",
        "",
        "## Classes and Functions",
        ""
    ]
    
    for name, obj in inspect.getmembers(module):
        if inspect.isclass(obj) or inspect.isfunction(obj):
            doc = inspect.getdoc(obj) or "No docstring"
            lines.append(f"### {name}")
            lines.append("")
            lines.append(doc)
            lines.append("")
    
    output_path.write_text("\n".join(lines), encoding="utf-8")

def generate_docs_for_package(package_dir: Path, output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)
    for py_file in package_dir.rglob("*.py"):
        if py_file.name.startswith("_"):
            continue
        rel = py_file.relative_to(package_dir)
        out_file = output_dir / (rel.stem + ".md")
        out_file.parent.mkdir(parents=True, exist_ok=True)
        generate_module_docs(py_file, out_file, package_root=package_dir)
