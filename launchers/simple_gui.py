"""
Ultra simple GUI for absolute beginners - no settings, just chat
"""
import tkinter as tk
from tkinter import scrolledtext, messagebox
from pathlib import Path
import sys
sys.path.insert(0, 'D:/agent')
from strata_agent.config import AgentConfig
from strata_agent.agent import StrataAgent

class SimpleGUI:
    def __init__(self, root):
        root.title("Strata Agent - Simple Mode")
        root.geometry("800x600")
        root.configure(bg='#0f1115')
        
        tk.Label(root, text="Strata Agent - Simple Mode", fg='#4da3ff', bg='#0f1115', font=('Segoe UI', 16, 'bold')).pack(pady=10)
        
        # Workspace
        ws_frame = tk.Frame(root, bg='#0f1115')
        ws_frame.pack(fill=tk.X, padx=20)
        tk.Label(ws_frame, text="Workspace:", fg='white', bg='#0f1115').pack(side=tk.LEFT)
        self.ws = tk.StringVar(value=str(Path('D:/agent')))
        tk.Entry(ws_frame, textvariable=self.ws, width=60).pack(side=tk.LEFT, padx=5)
        
        # Chat
        self.chat = scrolledtext.ScrolledText(root, wrap=tk.WORD, bg='#151922', fg='white')
        self.chat.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        self.chat.insert('1.0', "Welcome! Type a task below and press Enter.\nExamples:\n- Explain this file\n- Find bugs in my project\n- Create tests\n\n")
        
        # Input
        inp_frame = tk.Frame(root, bg='#0f1115')
        inp_frame.pack(fill=tk.X, padx=20, pady=10)
        self.task = tk.StringVar()
        tk.Entry(inp_frame, textvariable=self.task, font=('Segoe UI', 12)).pack(side=tk.LEFT, fill=tk.X, expand=True)
        tk.Button(inp_frame, text="Run", command=self.run, bg='#4da3ff', fg='white', font=('Segoe UI', 12)).pack(side=tk.LEFT, padx=5)
        
        # Quick buttons
        quick = tk.Frame(root, bg='#0f1115')
        quick.pack(fill=tk.X, padx=20, pady=5)
        for name, prompt in [("Explain File","Explain this file"),("Find Bugs","Find and fix bugs"),("Create Tests","Create unit tests")]:
            tk.Button(quick, text=name, command=lambda p=prompt: self.quick(p), bg='#1f2635', fg='white').pack(side=tk.LEFT, padx=5)
        
        self.agent = None
    
    def get_agent(self):
        if not self.agent:
            cfg = AgentConfig(workspace=Path(self.ws.get()), memory_file=Path('D:/agent/data/memory/memory.json'))
            self.agent = StrataAgent(cfg)
        return self.agent
    
    def log(self, msg):
        self.chat.insert(tk.END, f"\n{msg}\n")
        self.chat.see(tk.END)
    
    def run(self):
        task = self.task.get().strip()
        if not task:
            return
        self.log(f"> You: {task}")
        try:
            agent = self.get_agent()
            result = agent.receive_task(task)
            self.log(f"Agent:\n{result}")
        except Exception as e:
            messagebox.showerror("Error", str(e))
            self.log(f"Error: {e}")
    
    def quick(self, prompt):
        self.task.set(prompt)
        self.run()

if __name__ == "__main__":
    root = tk.Tk()
    app = SimpleGUI(root)
    root.mainloop()
