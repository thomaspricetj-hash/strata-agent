"""Plugin manager for dynamic loading."""
import importlib.util
from pathlib import Path
from typing import List, Dict
from .plugins import BasePlugin

class PluginManager:
    def __init__(self, plugins_dir: Path):
        self.plugins_dir = Path(plugins_dir)
        self.plugins: List[BasePlugin] = []
    
    def load_plugins(self):
        if not self.plugins_dir.exists():
            return
        for file_path in self.plugins_dir.glob("*.py"):
            if file_path.name.startswith("_"):
                continue
            spec = importlib.util.spec_from_file_location(file_path.stem, file_path)
            if spec and spec.loader:
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                for attr_name in dir(module):
                    attr = getattr(module, attr_name)
                    if isinstance(attr, type) and issubclass(attr, BasePlugin) and attr is not BasePlugin:
                        plugin = attr()
                        self.plugins.append(plugin)
    
    def execute_all(self, context: dict) -> Dict:
        results = {}
        for plugin in self.plugins:
            results[plugin.name] = plugin.execute(context)
        return results
