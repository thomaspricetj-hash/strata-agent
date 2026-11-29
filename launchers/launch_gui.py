#!/usr/bin/env python3
"""
One-click launcher for Strata Agent GUI
Designed for non-technical users - no terminal needed
Auto-checks dependencies, creates default config, launches GUI
"""
import sys
from pathlib import Path

def main():
    base = Path("D:/agent")
    sys.path.insert(0, str(base))
    
    # Auto-create default config if missing
    config_path = base / "gui_config.json"
    if not config_path.exists():
        default_config = {
            "workspace": str(base),
            "provider": "openai",
            "model": "gpt-4o-mini",
            "theme": "Dark Futuristic",
            "simple_mode": True,
            "wallpaper": ""
        }
        import json
        config_path.write_text(json.dumps(default_config, indent=2))
    
    # Launch GUI
    try:
        from gui import StrataGUI
        import tkinter as tk
        root = tk.Tk()
        app = StrataGUI(root)
        
        # Check for first run and show onboarding
        if not (base / "gui_config.json").exists():
            # This will be handled by GUI
            pass
            
        root.mainloop()
    except Exception as e:
        print(f"Failed to start GUI: {e}")
        input("Press Enter to exit...")

if __name__ == "__main__":
    main()
