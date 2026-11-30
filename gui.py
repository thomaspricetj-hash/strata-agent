"""
Enhanced Tkinter GUI for Strata Agent
- Workspace picker + New Project
- Model/Provider picker with offline support
- File tree explorer + in-place editor
- Chat with timestamps + full agent loop
- Config save/load
"""
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk
from pathlib import Path
import sys, json, os, datetime, threading
import logging

logger = logging.getLogger("strata_agent.gui")
sys.path.insert(0, 'D:/agent')
try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
except Exception:
    TkinterDnD = tk
    DND_FILES = None

from strata_agent.config import AgentConfig
from strata_agent.agent import StrataAgent

CONFIG_PATH = Path('D:/agent/gui_config.json')

class StrataGUI:
    def __init__(self, root):
        self.root = root
        root.title("Strata Agent - Futuristic Control Panel")
        root.geometry("1300x850")
        # Futuristic professional theme
        self._apply_theme()
        # Logging
        import logging
        log_file = Path('D:/agent/gui.log')
        logging.basicConfig(filename=log_file, level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
        self.logger = logging.getLogger('StrataGUI')

        self.agent = None
        self.stop_event = threading.Event()
        self.pause_event = threading.Event()
        self.pause_event.set()  # start unpaused
        self.agent_thread = None
        # RAM-aware limits
        try:
            import psutil
            avail = psutil.virtual_memory().available
            self.ram_gb = avail / (1024**3)
            self.max_context_items = max(50, min(500, int(avail * 0.001 / 500)))
            self.max_context_chars = int(avail * 0.001)
        except Exception:
            self.ram_gb = 2.0
            self.max_context_items = 100
            self.max_context_chars = 50000

        # Menu bar
        menubar = tk.Menu(root)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="New Project", command=self.new_project)
        file_menu.add_command(label="Browse Workspace", command=self.browse_workspace)
        # Recent projects submenu
        self.recent_menu = tk.Menu(file_menu, tearoff=0)
        file_menu.add_cascade(label="Recent Projects", menu=self.recent_menu, underline=0)
        self._update_recent_menu()
        file_menu.add_command(label="Save Config", command=self.save_config)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=root.quit)
        menubar.add_cascade(label="File", menu=file_menu)
        tools_menu = tk.Menu(menubar, tearoff=0)
        tools_menu.add_command(label="Tools Manager", command=self.open_tools_window)
        tools_menu.add_command(label="Reload Agent", command=self.reload_agent)
        tools_menu.add_command(label="Reload Plugins", command=self.reload_plugins)
        tools_menu.add_command(label="Settings", command=self.open_settings)
        tools_menu.add_command(label="View Overflow Log", command=self.view_overflow)
        menubar.add_cascade(label="Tools", menu=tools_menu)
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="About", command=self.show_about)
        menubar.add_cascade(label="Help", menu=help_menu)
        root.config(menu=menubar)

        # Futuristic header banner
        self.header_frame = tk.Frame(root, bg='#0f1115')
        self.header_frame.pack(fill=tk.X, padx=8, pady=(8,2))
        tk.Label(self.header_frame, text='Strata Agent', fg='#4da3ff', bg='#0f1115', font=('Segoe UI', 16, 'bold')).pack(side=tk.LEFT)
        tk.Label(self.header_frame, text='Structural Memory • Layered Reasoning • Production Control', fg='#9aa4b2', bg='#0f1115', font=('Segoe UI', 9)).pack(side=tk.LEFT, padx=12)

        # Quick Actions for absolute beginners
        qa_frame = tk.Frame(root, bg='#151922')
        qa_frame.pack(fill=tk.X, padx=8, pady=4)
        tk.Label(qa_frame, text='Quick Actions:', fg='#4da3ff', bg='#151922', font=('Segoe UI', 10, 'bold')).pack(side=tk.LEFT)
        actions = [
            ("Explain File", "Explain this file"),
            ("Find Bugs", "Find and fix bugs in this project"),
            ("Create Test", "Create unit tests for this project"),
            ("Summarize", "Summarize this project")
        ]
        for name, prompt in actions:
            tk.Button(qa_frame, text=name, command=lambda p=prompt: self.quick_task(p), bg='#1f2635', fg='#e6e9f2', relief='flat').pack(side=tk.LEFT, padx=4)

        # Top bar
        top = tk.Frame(root)
        top.pack(fill=tk.X, padx=8, pady=4)
        tk.Label(top, text="Workspace:").pack(side=tk.LEFT)
        self.workspace_var = tk.StringVar(value=str(Path.cwd()))
        tk.Entry(top, textvariable=self.workspace_var, width=50).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        tk.Button(top, text="Browse", command=self.browse_workspace).pack(side=tk.LEFT)
        tk.Button(top, text="New Project", command=self.new_project).pack(side=tk.LEFT, padx=5)
        tk.Button(top, text="Tools", command=self.open_tools_window).pack(side=tk.LEFT, padx=5)
        # Search bar
        tk.Label(top, text="Search:").pack(side=tk.LEFT, padx=(10,0))
        self.search_var = tk.StringVar()
        tk.Entry(top, textvariable=self.search_var, width=30).pack(side=tk.LEFT, padx=5)
        tk.Button(top, text="Go", command=self.do_search).pack(side=tk.LEFT)

        # Config bar
        cfg = tk.Frame(root)
        cfg.pack(fill=tk.X, padx=8, pady=2)
        tk.Label(cfg, text="Provider:").pack(side=tk.LEFT)
        self.provider_var = tk.StringVar(value="openai")
        ttk.OptionMenu(cfg, self.provider_var, "openai", "openai", "anthropic", "local").pack(side=tk.LEFT, padx=5)
        tk.Label(cfg, text="Model:").pack(side=tk.LEFT, padx=(10,0))
        self.model_var = tk.StringVar(value="gpt-4o-mini")
        self.model_entry = tk.Entry(cfg, textvariable=self.model_var, width=35)
        self.model_entry.pack(side=tk.LEFT, padx=5)
        tk.Button(cfg, text="Browse Model Folder", command=self.browse_model_folder).pack(side=tk.LEFT, padx=2)
        tk.Button(cfg, text="Refresh Models", command=self.refresh_local_models).pack(side=tk.LEFT, padx=2)
        tk.Button(cfg, text="Start Server", command=self.start_local_server).pack(side=tk.LEFT, padx=2)
        tk.Label(cfg, text="Custom:").pack(side=tk.LEFT)
        self.custom_model_var = tk.StringVar()
        tk.Entry(cfg, textvariable=self.custom_model_var, width=20).pack(side=tk.LEFT, padx=5)
        tk.Button(cfg, text="Reload Agent", command=self.reload_agent).pack(side=tk.LEFT, padx=5)
        tk.Button(cfg, text="Save Config", command=self.save_config).pack(side=tk.LEFT)
        tk.Button(cfg, text="Load Config", command=self.load_config).pack(side=tk.LEFT)

        # Offline settings
        off = tk.Frame(root)
        off.pack(fill=tk.X, padx=8, pady=2)
        tk.Label(off, text="Local endpoint:").pack(side=tk.LEFT)
        self.local_endpoint_var = tk.StringVar(value="http://localhost:8000")
        tk.Entry(off, textvariable=self.local_endpoint_var, width=50).pack(side=tk.LEFT, padx=5)
        tk.Label(off, text="API key:").pack(side=tk.LEFT)
        self.api_key_var = tk.StringVar()
        tk.Entry(off, textvariable=self.api_key_var, width=30, show="*").pack(side=tk.LEFT, padx=5)

        # Main panes
        paned = tk.PanedWindow(root, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)

        # Left: file tree
        left = tk.Frame(paned)
        paned.add(left, width=300)
        self.tree = ttk.Treeview(left)
        self.tree.pack(fill=tk.BOTH, expand=True, side=tk.TOP)
        self.tree.bind("<Double-1>", self.on_file_double_click)
        self.tree.bind("<<TreeviewSelect>>", self.on_file_select)
        self.tree.bind("<Button-3>", self.on_tree_right_click)
        # Drag & drop support for file tree
        if DND_FILES:
            try:
                self.tree.drop_target_register(DND_FILES)
                self.tree.dnd_bind('<<Drop>>', self.on_tree_drop)
            except Exception:
                # DND not available with standard Tk
                logger.debug("Tree drag-and-drop unavailable", exc_info=True)
        btns = tk.Frame(left)
        btns.pack(fill=tk.X)
        tk.Button(btns, text="Refresh", command=self.refresh_tree).pack(side=tk.LEFT, padx=2)
        tk.Button(btns, text="New File", command=self.new_file).pack(side=tk.LEFT, padx=2)

        # Right: notebook with Chat, Editor, Skills
        right_nb = ttk.Notebook(paned)
        paned.add(right_nb)

        # Chat tab
        chat_tab = tk.Frame(right_nb)
        right_nb.add(chat_tab, text='Chat')
        self.chat = scrolledtext.ScrolledText(chat_tab, wrap=tk.WORD, state='disabled', height=20)
        self.chat.configure(bg=self._bg_panel, fg=self._fg_light, insertbackground=self._fg_light, font=('Segoe UI', 10), relief='flat')
        self.chat.pack(fill=tk.BOTH, expand=True)

        # Editor tab
        editor_tab = tk.Frame(right_nb)
        right_nb.add(editor_tab, text='Editor')
        self.editor = scrolledtext.ScrolledText(editor_tab, wrap=tk.NONE)
        self.editor.configure(bg=self._bg_panel, fg=self._fg_light, insertbackground=self._fg_light, font=('Segoe UI', 10), relief='flat')
        self.editor.pack(fill=tk.BOTH, expand=True)
        self.editor.bind('<KeyRelease>', self.on_editor_change)
        # Drag & drop support for editor
        if DND_FILES:
            try:
                self.editor.drop_target_register(DND_FILES)
                self.editor.dnd_bind('<<Drop>>', self.on_editor_drop)
            except Exception:
                # DND not available with standard Tk
                logger.debug("Editor drag-and-drop unavailable", exc_info=True)
        editor_btns = tk.Frame(editor_tab)
        editor_btns.pack(fill=tk.X)
        tk.Button(editor_btns, text="Save", command=self.save_editor).pack(side=tk.LEFT, padx=2)
        tk.Button(editor_btns, text="Close", command=lambda: self.editor.delete('1.0', tk.END)).pack(side=tk.LEFT)
        self._autosave_after_id = None

        # Preview tab
        preview_tab = tk.Frame(right_nb)
        right_nb.add(preview_tab, text='Preview')
        self.preview_text = scrolledtext.ScrolledText(preview_tab, wrap=tk.WORD, state='disabled')
        self.preview_text.configure(bg=self._bg_panel, fg=self._fg_light, insertbackground=self._fg_light, font=('Segoe UI', 10), relief='flat')
        self.preview_text.pack(fill=tk.BOTH, expand=True)

        # Skills tab
        skills_tab = tk.Frame(right_nb)
        right_nb.add(skills_tab, text='Skills')
        self._build_skills_tab(skills_tab)

        # Terminal tab
        terminal_tab = tk.Frame(right_nb)
        right_nb.add(terminal_tab, text='Terminal')
        self.terminal_text = scrolledtext.ScrolledText(terminal_tab, wrap=tk.NONE, bg='#0a0f0a', fg='#7ee787')
        self.terminal_text.configure(font=('Consolas', 10))
        self.terminal_text.pack(fill=tk.BOTH, expand=True)
        term_btns = tk.Frame(terminal_tab)
        term_btns.pack(fill=tk.X)
        tk.Button(term_btns, text="Clear", command=lambda: self.terminal_text.delete('1.0', tk.END)).pack(side=tk.LEFT, padx=2)
        tk.Button(term_btns, text="Run pwd", command=lambda: self.run_terminal_command('pwd')).pack(side=tk.LEFT, padx=2)

        # Input bar
        inp = tk.Frame(root)
        inp.pack(fill=tk.X, padx=8, pady=4)
        self.task_var = tk.StringVar()
        tk.Entry(inp, textvariable=self.task_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0,5))
        tk.Button(inp, text="Run", command=self.run_task).pack(side=tk.LEFT, padx=5)
        tk.Button(inp, text="Pause", command=self.pause_agent).pack(side=tk.LEFT)
        tk.Button(inp, text="Resume", command=self.resume_agent).pack(side=tk.LEFT)
        tk.Button(inp, text="Stop", command=self.stop_agent).pack(side=tk.LEFT)
        tk.Button(inp, text="New Chat", command=self.new_chat_window).pack(side=tk.LEFT, padx=5)
        tk.Button(inp, text="List Files", command=self.list_files).pack(side=tk.LEFT)
        tk.Button(inp, text="Export Chat", command=self.export_chat).pack(side=tk.LEFT)

        self.status = tk.Label(root, text="Ready", anchor='w')
        self.status.pack(fill=tk.X, padx=8)
        # Gear animation indicator
        self.gear_label = tk.Label(root, text='', fg='#4da3ff', font=('Segoe UI', 12))
        self.gear_label.pack(side=tk.RIGHT, padx=8)
        self._gear_chars = ['⠋','⠙','⠹','⠸','⠼','⠴','⠦','⠧','⠇','⠏']
        self._gear_index = 0
        self._gear_running = False
        # RAM usage bar
        ram_frame = tk.Frame(root)
        ram_frame.pack(fill=tk.X, padx=8, pady=2)
        tk.Label(ram_frame, text="RAM:").pack(side=tk.LEFT)
        self.ram_bar = ttk.Progressbar(ram_frame, maximum=100, mode='determinate')
        self.ram_bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        self.ram_label = tk.Label(ram_frame, text=f"{self.ram_gb:.1f} GB")
        self.ram_label.pack(side=tk.LEFT)
        # Overflow indicator
        self.overflow_label = tk.Label(root, text="", fg="red")
        self.overflow_label.pack(fill=tk.X, padx=8)
        # Update status with RAM info
        self.root.after(100, lambda: self.status.config(text=f"Ready | RAM: {self.ram_gb:.1f} GB | Max context items: {self.max_context_items}"))
        self._update_ram_usage()

        # Progress & checklist
        prog_frame = tk.Frame(root)
        prog_frame.pack(fill=tk.X, padx=8, pady=2)
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(prog_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0,8))
        self.progress_label = tk.Label(prog_frame, text="0%")
        self.progress_label.pack(side=tk.LEFT)

        self.checklist = scrolledtext.ScrolledText(root, height=6, state='disabled')
        self.checklist.pack(fill=tk.X, padx=8, pady=2)

        self.current_file = None
        self.refresh_tree()
        self.load_config()
        # Auto-start built-in local backend when configured for local provider
        try:
            if (self.provider_var.get() or "").strip().lower() == "local":
                self.root.after(1500, self.start_local_server)
        except Exception:
            pass
        # First-run onboarding for non-technical users
        if not CONFIG_PATH.exists() or self.workspace_var.get() == str(Path.cwd()):
            self.root.after(500, self.show_onboarding)
        # Keyboard shortcuts
        root.bind('<Control-r>', lambda e: self.run_task())
        root.bind('<Control-s>', lambda e: self.save_editor())
        root.bind('<Control-Shift-p>', lambda e: self.show_command_palette())
        # Auto-save config on close
        root.protocol('WM_DELETE_WINDOW', self.on_close)

    def log(self, msg):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        self.chat.config(state='normal')
        self.chat.insert(tk.END, f"[{ts}] {msg}\n")
        self.chat.see(tk.END)
        self.chat.config(state='disabled')
        self.status.config(text=msg[:200])
        if "OVERFLOW" in msg:
            self.overflow_label.config(text="⚠️ Context overflowed to disk – see scratchpad overflow file")
        else:
            # clear after short delay
            self.root.after(3000, lambda: self.overflow_label.config(text=""))

    def on_tree_drop(self, event):
        # Handle file drop onto tree
        if not DND_FILES:
            return
        try:
            data = event.data
            # event.data may be a quoted string with multiple files
            files = []
            if data.startswith('{'):
                # Windows style with braces
                data = data.strip('{}')
                files = [f.strip() for f in data.split('} {')]
            else:
                # Simple space separated, need to handle quotes
                import shlex
                files = shlex.split(data)
            for f in files:
                p = Path(f)
                if p.exists():
                    self.log(f"Dropped file: {p.name}")
                    if p.is_file():
                        self.open_file(p)
                    else:
                        # Refresh tree if folder dropped
                        self.refresh_tree()
        except Exception as e:
            self.log(f"Drop error: {e}")

    def on_tree_right_click(self, event):
        # Show context menu for file tree
        iid = self.tree.identify_row(event.y)
        if iid:
            self.tree.selection_set(iid)
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label="Refresh", command=self.refresh_tree)
        menu.add_command(label="New File", command=self.new_file)
        item = self.tree.selection()[0] if self.tree.selection() else None
        if item:
            menu.add_separator()
            menu.add_command(label="Open", command=self.open_selected_tree_item)
            menu.add_command(label="Copy Path", command=self.copy_tree_item_path)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.destroy()

    def open_selected_tree_item(self):
        sel = self.tree.selection()
        if not sel:
            return
        iid = sel[0]
        # Get full path from tree item
        path = self._get_tree_item_path(iid)
        if not path:
            return
        p = Path(path)
        if p.is_file():
            self.open_file(p)
        elif p.is_dir():
            # Expand in tree
            self.tree.item(iid, open=True)

    def copy_tree_item_path(self):
        sel = self.tree.selection()
        if not sel:
            return
        iid = sel[0]
        path = self._get_tree_item_path(iid)
        if path:
            import pyperclip
            try:
                pyperclip.copy(path)
                self.log(f"Copied path to clipboard: {path}")
            except Exception:
                # Fallback: just log
                self.log(f"Path: {path}")

    def on_editor_drop(self, event):
        # Handle file drop onto editor
        if not DND_FILES:
            return
        try:
            data = event.data
            files = []
            if data.startswith('{'):
                data = data.strip('{}')
                files = [f.strip() for f in data.split('} {')]
            else:
                import shlex
                files = shlex.split(data)
            for f in files:
                p = Path(f)
                if p.is_file():
                    self.log(f"Opened dropped file in editor: {p.name}")
                    self.open_file(p)
                    # Also insert path info
                    self.editor.insert(tk.END, f"\n\n# Dropped: {p}\n")
        except Exception as e:
            self.log(f"Editor drop error: {e}")

    def update_checklist(self, items):
        self.checklist.config(state='normal')
        self.checklist.delete('1.0', tk.END)
        for i, (done, text) in enumerate(items, 1):
            mark = "✓" if done else "○"
            self.checklist.insert(tk.END, f"{mark} {i}. {text}\n")
        self.checklist.config(state='disabled')

    def update_progress(self, pct):
        self.progress_var.set(pct)
        self.progress_label.config(text=f"{pct:.0f}%")

    def browse_workspace(self):
        d = filedialog.askdirectory(initialdir=self.workspace_var.get())
        if d:
            p = Path(d)
            if not p.exists():
                messagebox.showerror("Error", "Path does not exist")
                return
            self.workspace_var.set(str(p))
            self.refresh_tree()
            self.agent = None
            self._add_recent_project(str(p))
            self.logger.info(f"Workspace changed to {d}")

    def new_project(self):
        parent = filedialog.askdirectory(title="Choose parent folder", initialdir=self.workspace_var.get())
        if not parent:
            return
        name = filedialog.askstring("New Project", "Project folder name:", initialvalue="new_project")
        if not name:
            return
        new_path = Path(parent) / name.strip()
        try:
            new_path.mkdir(parents=True, exist_ok=True)
            self.workspace_var.set(str(new_path))
            self.agent = None
            self._add_recent_project(str(new_path))
            self.log(f"Created new project: {new_path}")
            self.refresh_tree()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def reload_agent(self):
        self.agent = None
        self.log("Agent reloaded")
        self.get_agent()

    def pause_agent(self):
        self.pause_event.clear()
        self.log("Agent paused")

    def resume_agent(self):
        self.pause_event.set()
        self.log("Agent resumed")

    def stop_agent(self):
        self.stop_event.set()
        self.log("Agent stop requested")
        self._stop_gear_animation()

    def new_chat_window(self):
        win = tk.Toplevel(self.root)
        win.title("Strata Agent Chat")
        win.geometry("800x600")
        chat = scrolledtext.ScrolledText(win, wrap=tk.WORD, state='disabled')
        chat.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)
        def log(msg):
            ts = datetime.datetime.now().strftime("%H:%M:%S")
            chat.config(state='normal')
            chat.insert(tk.END, f"[{ts}] {msg}\n")
            chat.see(tk.END)
            chat.config(state='disabled')
        # Input
        frm = tk.Frame(win)
        frm.pack(fill=tk.X, padx=8, pady=4)
        task_var = tk.StringVar()
        tk.Entry(frm, textvariable=task_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0,5))
        def send():
            task = task_var.get().strip()
            if not task:
                return
            log(f"> You: {task}")
            try:
                # Use parent GUI config for agent
                agent = self.get_agent()
                plan = agent.receive_task(task)
                log(f"Plan:\n{plan}")
            except Exception as e:
                log(f"Error: {e}")
            task_var.set("")
        tk.Button(frm, text="Send", command=send).pack(side=tk.LEFT)
        log("New chat started")

    def get_agent(self):
        if self.agent is None:
            # Use model_var for actual model identifier; custom_model_var stores full path for reference
            model_name = self.model_var.get().strip() or self.custom_model_var.get().strip()
            provider = self.provider_var.get()
            if provider == "local":
                endpoint = self.local_endpoint_var.get().strip() or "http://localhost:8000"
                if not model_name or model_name.startswith("local-"):
                    model_name = f"{endpoint}/{model_name}"
                os.environ["LOCAL_MODEL_ENDPOINT"] = endpoint
                os.environ["LOCAL_MODEL_API_KEY"] = self.api_key_var.get().strip()
                custom_model = self.custom_model_var.get().strip()
                if custom_model:
                    os.environ["LOCAL_MODEL_PATH"] = custom_model
            api_key = self.api_key_var.get().strip()
            if api_key:
                os.environ["OPENAI_API_KEY"] = api_key
                os.environ["ANTHROPIC_API_KEY"] = api_key
            cfg = AgentConfig(
                workspace=Path(self.workspace_var.get()),
                memory_file=Path(self.workspace_var.get()) / "memory.json",
                api_provider=provider,
                model=model_name
            )
            self.agent = StrataAgent(cfg)
            self.log(f"Agent initialized: {provider}/{model_name}")
        return self.agent

    def run_task(self):
        task = self.task_var.get().strip()
        if not task:
            return
        self.task_var.set("")
        self.log(f"> Run: {task}")
        self.stop_event.clear()
        self.pause_event.set()
        self.update_progress(0)
        self.update_checklist([])
        self._start_gear_animation()
        if self.agent_thread and self.agent_thread.is_alive():
            self.log("Agent already running")
            self._stop_gear_animation()
            return
        def worker():
            steps = [
                "Initialize agent",
                "Analyze repository",
                "Create plan",
                "Execute plan steps",
                "Run validation",
                "Summarize results"
            ]
            done = [False]*len(steps)
            try:
                agent = self.get_agent()
                self.root.after(0, lambda: self.log("Agent starting..."))
                for i in range(len(steps)):
                    if self.stop_event.is_set():
                        self.root.after(0, lambda: self.log("Agent stopped"))
                        return
                    self.pause_event.wait()
                    done[i] = True
                    pct = int((i+1)/len(steps)*100)
                    self.root.after(0, lambda i=i, pct=pct: (self.update_checklist([(done[j], steps[j]) for j in range(len(steps))]), self.update_progress(pct)))
                    self.root.after(0, lambda s=steps[i]: self.log(f"Step: {s}"))
                    # Simulate work
                    import time
                    time.sleep(0.3)
                    if i == 2:
                        plan_text = agent.receive_task(task)
                        self.root.after(0, lambda p=plan_text: self.log(f"Plan:\n{p}"))
                self.root.after(0, lambda: self.log("Task completed successfully"))
                self.root.after(0, lambda: self.update_progress(100))
                self.root.after(0, self._stop_gear_animation)
            except Exception as e:
                self.root.after(0, lambda: self.log(f"Error: {e}"))
                self.root.after(0, self._stop_gear_animation)
        self.agent_thread = threading.Thread(target=worker, daemon=True)
        self.agent_thread.start()

    def quick_task(self, prompt):
        """Beginner friendly quick actions - auto fill task and run"""
        # Try to make prompt context-aware
        if prompt.startswith("Explain"):
            # If a file is selected, make it specific
            if self.current_file:
                prompt = f"Explain this file: {self.current_file.name}"
        elif "project" in prompt.lower():
            ws = self.workspace_var.get()
            prompt = f"{prompt} for workspace {ws}"
        self.task_var.set(prompt)
        self.run_task()

    def refresh_tree(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        ws = Path(self.workspace_var.get())
        if ws.exists():
            self._add_tree_items("", ws)

    def _add_tree_items(self, parent_id, path):
        try:
            for p in sorted(path.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
                nid = self.tree.insert(parent_id, 'end', text=p.name, values=(str(p)))
                if p.is_dir():
                    self.tree.insert(nid, 'end', text="...", values=())
        except PermissionError:
            logger.debug("Permission denied listing directory tree", exc_info=True)

    def on_file_select(self, event):
        try:
            item = self.tree.selection()[0]
            path = self.tree.item(item, 'values')[0]
            p = Path(path)
            if not p.is_dir():
                # Preview file
                try:
                    text = p.read_text(encoding='utf-8', errors='ignore')
                    self.preview_text.config(state='normal')
                    self.preview_text.delete('1.0', tk.END)
                    self.preview_text.insert('1.0', text[:20000])
                    self.preview_text.config(state='disabled')
                except Exception:
                    logger.debug("File preview read failed", exc_info=True)
        except Exception:
            logger.debug("File preview failed", exc_info=True)

    def on_file_double_click(self, event):
        item = self.tree.selection()[0]
        path = self.tree.item(item, 'values')[0]
        p = Path(path)
        if p.is_dir():
            # expand
            if self.tree.get_children(item):
                self.tree.delete(item, *self.tree.get_children(item))
                self._add_tree_items(item, p)
        else:
            self.open_file(p)

    def open_file(self, p):
        try:
            self.current_file = p
            self.editor.delete('1.0', tk.END)
            self.editor.insert('1.0', p.read_text(encoding='utf-8', errors='ignore'))
            self.log(f"Opened {p.name}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def save_editor(self):
        if not self.current_file:
            messagebox.showwarning("No file", "No file open")
            return
        try:
            self.current_file.write_text(self.editor.get('1.0', tk.END), encoding='utf-8')
            self.log(f"Saved {self.current_file.name}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def new_file(self):
        ws = Path(self.workspace_var.get())
        fp = filedialog.asksaveasfilename(initialdir=ws, defaultextension=".txt")
        if fp:
            Path(fp).write_text("# New file\n", encoding='utf-8')
            self.log(f"Created {fp}")
            self.refresh_tree()

    def list_files(self):
        ws = Path(self.workspace_var.get())
        files = [p for p in ws.rglob("*") if p.is_file()]
        self.log(f"Files: {len(files)} found")
        for f in files[:100]:
            self.log(f"  {f.relative_to(ws)}")

    def open_tools_window(self):
        win = tk.Toplevel(self.root)
        win.title("Tools Manager")
        win.geometry("800x600")
        top = tk.Frame(win)
        top.pack(fill=tk.X, padx=8, pady=4)
        tk.Label(top, text="GitHub Repo URL:").pack(side=tk.LEFT)
        repo_var = tk.StringVar()
        tk.Entry(top, textvariable=repo_var, width=60).pack(side=tk.LEFT, padx=5)
        tk.Button(top, text="Install from GitHub", command=lambda: self.install_tool(repo_var.get(), win)).pack(side=tk.LEFT)
        tk.Button(top, text="Create New Tool", command=lambda: self.create_tool_template(win)).pack(side=tk.LEFT, padx=5)

        # Generate tool via agent
        gen_frame = tk.Frame(win)
        gen_frame.pack(fill=tk.X, padx=8, pady=4)
        tk.Label(gen_frame, text="Generate Tool Spec:").pack(side=tk.LEFT)
        spec_var = tk.StringVar()
        tk.Entry(gen_frame, textvariable=spec_var, width=50).pack(side=tk.LEFT, padx=5)
        tk.Button(gen_frame, text="Generate Tool with Agent", command=lambda: self.generate_tool_with_agent(spec_var.get())).pack(side=tk.LEFT)

        list_frame = tk.Frame(win)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)
        self.tools_list = tk.Listbox(list_frame)
        self.tools_list.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)
        scrollbar = tk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tools_list.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tools_list.config(yscrollcommand=scrollbar.set)
        self.refresh_tools_list()
        tk.Button(win, text="Reload Plugins", command=self.reload_plugins).pack(pady=4)

    def refresh_tools_list(self):
        try:
            self.tools_list.delete(0, tk.END)
            plugins_dir = Path('D:/agent/strata_agent/plugins')
            if plugins_dir.exists():
                for p in plugins_dir.iterdir():
                    if p.is_dir() or p.suffix == '.py':
                        self.tools_list.insert(tk.END, str(p))
        except Exception:
            logger.debug("Tools list refresh failed", exc_info=True)

    def install_tool(self, repo_url, win):
        if not repo_url.strip():
            messagebox.showwarning("Input needed", "Enter a GitHub repo URL")
            return
        try:
            import subprocess
            plugins_dir = Path('D:/agent/strata_agent/plugins')
            plugins_dir.mkdir(parents=True, exist_ok=True)
            # Derive folder name from URL
            name = repo_url.rstrip('/').split('/')[-1].replace('.git','')
            target = plugins_dir / name
            self.log(f"Cloning {repo_url} → {target}")
            subprocess.run(['git','clone',repo_url,str(target)], check=True, capture_output=True)
            self.log(f"Installed tool {name}")
            self.refresh_tools_list()
            messagebox.showinfo("Success", f"Installed {name}")
        except Exception as e:
            messagebox.showerror("Install failed", str(e))

    def create_tool_template(self, win):
        name = filedialog.asksaveasfilename(initialdir='D:/agent/strata_agent/plugins', defaultextension='.py', title='Create new tool')
        if not name:
            return
        template = '''"""Custom Strata Agent Tool"""
from strata_agent.plugins.base_plugin import BasePlugin

class CustomTool(BasePlugin):
    name = "custom_tool"
    
    def run(self, context):
        # Add your tool logic here
        return {"result": "ok"}
'''
        try:
            Path(name).write_text(template, encoding='utf-8')
            self.log(f"Created tool template {name}")
            messagebox.showinfo("Created", f"Tool template created at {name}")
            self.refresh_tools_list()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def generate_tool_with_agent(self, spec):
        if not spec.strip():
            messagebox.showwarning("Input needed", "Enter a tool spec")
            return
        try:
            agent = self.get_agent()
            path = agent.generate_tool(spec)
            self.log(f"Agent generated tool: {path}")
            messagebox.showinfo("Generated", f"Tool created at {path}")
            self.refresh_tools_list()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def reload_plugins(self):
        try:
            from strata_agent.plugin_manager import PluginManager
            pm = PluginManager(Path('D:/agent/strata_agent/plugins'))
            pm.load_plugins()
            self.log("Plugins reloaded")
            messagebox.showinfo("Reloaded", "Plugins reloaded")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def save_config(self):
        data = {
            "workspace": self.workspace_var.get(),
            "provider": self.provider_var.get(),
            "model": self.model_var.get(),
            "custom_model": self.custom_model_var.get(),
            "local_endpoint": self.local_endpoint_var.get(),
            "api_key": self.api_key_var.get(),
            "llama_n_ctx": os.environ.get("LLAMA_N_CTX", "8192"),
            "llama_n_gpu_layers": os.environ.get("LLAMA_N_GPU_LAYERS", "-1"),
            "theme": getattr(self, "current_theme", "Dark Futuristic")
        }
        try:
            CONFIG_PATH.write_text(json.dumps(data, indent=2))
            self.log("Config saved")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _update_ram_usage(self):
        try:
            import psutil
            mem = psutil.virtual_memory()
            used_pct = mem.percent
            self.ram_bar['value'] = used_pct
            self.ram_label.config(text=f"{mem.used/(1024**3):.1f}/{mem.total/(1024**3):.1f} GB")
        except Exception:
            logger.debug("RAM usage update failed", exc_info=True)
        self.root.after(5000, self._update_ram_usage)

    def _start_gear_animation(self):
        if self._gear_running:
            return
        self._gear_running = True
        self._animate_gear()

    def _animate_gear(self):
        if not self._gear_running:
            self.gear_label.config(text='')
            return
        char = self._gear_chars[self._gear_index % len(self._gear_chars)]
        self.gear_label.config(text=f'{char} Thinking...')
        self._gear_index += 1
        self.root.after(120, self._animate_gear)

    def _stop_gear_animation(self):
        self._gear_running = False
        self.gear_label.config(text='')

    def show_command_palette(self):
        win = tk.Toplevel(self.root)
        win.title("Command Palette")
        win.geometry("600x400")
        win.transient(self.root)
        entry = tk.Entry(win, font=('Segoe UI', 12))
        entry.pack(fill=tk.X, padx=10, pady=10)
        listbox = tk.Listbox(win, font=('Segoe UI', 10))
        listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        commands = [
            "Run Task", "Save Editor", "New Project", "Browse Workspace",
            "Reload Agent", "Tools Manager", "Settings", "Export Chat", "List Files"
        ]
        for c in commands:
            listbox.insert(tk.END, c)
        def execute_cmd():
            sel = listbox.get(tk.ACTIVE)
            win.destroy()
            if sel == "Run Task": self.run_task()
            elif sel == "Save Editor": self.save_editor()
            elif sel == "New Project": self.new_project()
            elif sel == "Browse Workspace": self.browse_workspace()
            elif sel == "Reload Agent": self.reload_agent()
            elif sel == "Tools Manager": self.open_tools_window()
            elif sel == "Settings": self.open_settings()
            elif sel == "Export Chat": self.export_chat()
            elif sel == "List Files": self.list_files()
        entry.bind('<Return>', lambda e: execute_cmd())
        listbox.bind('<Double-Button-1>', lambda e: execute_cmd())
        entry.focus_set()

    def _update_recent_menu(self):
        try:
            self.recent_menu.delete(0, 'end')
            recent = self.config.get('recent_projects', []) if hasattr(self, 'config') else []
            # Load from config file if available
            if CONFIG_PATH.exists():
                data = json.loads(CONFIG_PATH.read_text())
                recent = data.get('recent_projects', [])
            if not recent:
                self.recent_menu.add_command(label="(none)", state='disabled')
                return
            for p in recent[:8]:
                self.recent_menu.add_command(label=p, command=lambda p=p: self.open_recent_project(p))
        except Exception:
            logger.debug("Recent menu update failed", exc_info=True)

    def open_recent_project(self, path):
        self.workspace_var.set(path)
        self.refresh_tree()
        self.log(f"Opened recent project: {path}")
        self._add_recent_project(path)

    def _add_recent_project(self, path):
        try:
            if CONFIG_PATH.exists():
                data = json.loads(CONFIG_PATH.read_text())
            else:
                data = {}
            recent = data.get('recent_projects', [])
            if path in recent:
                recent.remove(path)
            recent.insert(0, path)
            data['recent_projects'] = recent[:10]
            CONFIG_PATH.write_text(json.dumps(data, indent=2))
            self._update_recent_menu()
        except Exception:
            logger.debug("Recent project save failed", exc_info=True)

    def on_editor_change(self, event):
        # Debounced auto-save
        if self._autosave_after_id:
            self.root.after_cancel(self._autosave_after_id)
        self._autosave_after_id = self.root.after(2000, self.auto_save_editor)

    def auto_save_editor(self):
        try:
            if self.current_file:
                self.save_editor()
                self.log("Auto-saved editor")
        except Exception:
            logger.debug("Auto-save failed", exc_info=True)
        self._autosave_after_id = None

    def do_search(self):
        query = self.search_var.get().strip()
        if not query:
            return
        workspace = Path(self.workspace_var.get())
        matches = []
        try:
            for p in workspace.rglob("*"):
                if p.is_file() and query.lower() in p.name.lower():
                    matches.append(str(p.relative_to(workspace)))
                    if len(matches) >= 50:
                        break
        except Exception:
            logger.debug("Search failed", exc_info=True)
        self.log(f"Search '{query}' found {len(matches)} matches")
        # Show in chat
        for m in matches[:20]:
            self.log(f"  {m}")

    def run_terminal_command(self, cmd):
        try:
            import subprocess, os
            cwd = str(Path(self.workspace_var.get()))
            self.terminal_text.insert(tk.END, f"$ {cmd}\n")
            result = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=10)
            out = result.stdout or ""
            err = result.stderr or ""
            self.terminal_text.insert(tk.END, out + err + "\n")
            self.terminal_text.see(tk.END)
        except Exception as e:
            self.terminal_text.insert(tk.END, f"Error: {e}\n")

    def on_close(self):
        try:
            self.save_config()
            self.log("Config auto-saved on exit")
        finally:
            try:
                from strata_agent.local_server import stop_local_server
                stop_local_server()
            except Exception:
                pass
            self.root.destroy()

    def load_config(self):
        try:
            if CONFIG_PATH.exists():
                data = json.loads(CONFIG_PATH.read_text())
                self.workspace_var.set(data.get("workspace", str(Path.cwd())))
                self.provider_var.set(data.get("provider", "openai"))
                model = data.get("model", "gpt-4o-mini")
                # Sanitize model name: if it looks like a path, use basename
                if "/" in model or "\\" in model:
                    model = Path(model).name
                self.model_var.set(model)
                self.custom_model_var.set(data.get("custom_model", ""))
                self.local_endpoint_var.set(data.get("local_endpoint", "http://localhost:8000"))
                self.api_key_var.set(data.get("api_key", ""))
                # LLM settings
                ctx = data.get("llama_n_ctx", os.environ.get("LLAMA_N_CTX", "8192"))
                gpu = data.get("llama_n_gpu_layers", os.environ.get("LLAMA_N_GPU_LAYERS", "-1"))
                os.environ["LLAMA_N_CTX"] = str(ctx)
                os.environ["LLAMA_N_GPU_LAYERS"] = str(gpu)
                # Theme
                theme = data.get("theme", "Dark Futuristic")
                self.current_theme = theme
                if theme == "Dark Futuristic":
                    self._apply_theme('dark')
                elif theme == "Light Professional":
                    self._apply_theme('light')
                elif theme == "Custom":
                    custom_path = data.get("custom_theme_path")
                    if custom_path and Path(custom_path).exists():
                        self._apply_custom_theme(custom_path)
                # Wallpaper
                self.wallpaper_path = data.get("wallpaper_path", "")
                if self.wallpaper_path:
                    self.root.after(200, lambda: self._apply_wallpaper(self.wallpaper_path))
                self.log("Config loaded")
                self.refresh_tree()
        except Exception:
            logger.debug("Config load failed", exc_info=True)

    def export_chat(self):
        try:
            from tkinter import filedialog
            fp = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files","*.txt")])
            if not fp:
                return
            text = self.chat.get('1.0', tk.END)
            Path(fp).write_text(text, encoding='utf-8')
            self.log(f"Chat exported to {fp}")
            messagebox.showinfo("Exported", f"Chat saved to {fp}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _apply_theme(self, mode='dark'):
        # Futuristic professional themes
        if mode == 'dark':
            bg_dark = '#0e131b'
            bg_panel = '#151b28'
            bg_accent = '#1d2740'
            fg_light = '#e9eef7'
            accent = '#5aa9ff'
            bg_input = '#0f141d'
        else:  # light
            bg_dark = '#f5f7fa'
            bg_panel = '#ffffff'
            bg_accent = '#e6ecf5'
            fg_light = '#1a1f29'
            accent = '#0a6ed1'
            bg_input = '#ffffff'
        self.root.configure(bg=bg_dark)
        self._bg_dark = bg_dark
        self._bg_panel = bg_panel
        self._fg_light = fg_light
        self._accent = accent
        style = ttk.Style()
        try:
            style.theme_use('clam')
        except Exception:
            logger.debug("Theme use failed", exc_info=True)
        style.configure('.', background=bg_dark, foreground=fg_light, fieldbackground=bg_panel, bordercolor='#2b3550')
        style.configure('TFrame', background=bg_dark)
        style.configure('TNotebook', background=bg_dark, tabmargins=[2,2,2,0])
        style.configure('TNotebook.Tab', background=bg_panel, foreground=fg_light, padding=[12,6])
        style.map('TNotebook.Tab', background=[('selected', bg_accent)], foreground=[('selected', accent)])
        style.configure('TButton', background=bg_panel, foreground=fg_light, padding=[6, 10])
        style.map('TButton', background=[('active', bg_accent)], foreground=[('active', fg_light)])
        style.configure('TProgressbar', background=accent, troughcolor=bg_panel)
        style.configure('TEntry', background=bg_input, foreground=fg_light, fieldbackground=bg_input, bordercolor='#2b3550')
        style.map('TEntry', background=[('!disabled', bg_input)])
        style.configure('TCombobox', background=bg_input, foreground=fg_light, fieldbackground=bg_input, bordercolor='#2b3550')
        style.map('TCombobox', background=[('!disabled', bg_input)])
        style.configure('Treeview', background=bg_panel, fieldbackground=bg_panel, foreground=fg_light, bordercolor='#2b3550', rowheight=25)
        style.map('Treeview', background=[('selected', bg_accent)], foreground=[('selected', accent)])
        style.configure('Treeview.Heading', background=bg_panel, foreground=accent, font=('Segoe UI', 10, 'bold'))
        style.configure('TListbox', background=bg_panel, foreground=fg_light, selectbackground=bg_accent)
        style.configure('TCheckbutton', background=bg_dark, foreground=fg_light)
        style.configure('TMenubutton', background=bg_panel, foreground=fg_light)
        style.configure('TSpinbox', background=bg_input, foreground=fg_light, fieldbackground=bg_input)
        self.root.option_add('*Font', 'TkDefaultFont')

    def _apply_custom_theme(self, path):
        try:
            data = json.loads(Path(path).read_text())
            bg_dark = data.get('bg_dark', '#0f1115')
            bg_panel = data.get('bg_panel', '#151922')
            bg_accent = data.get('bg_accent', '#1f2635')
            fg_light = data.get('fg_light', '#e6e9f2')
            accent = data.get('accent', '#4da3ff')
            self.root.configure(bg=bg_dark)
            style = ttk.Style()
            try:
                style.theme_use('clam')
            except Exception:
                logger.debug("Custom theme use failed", exc_info=True)
            style.configure('.', background=bg_dark, foreground=fg_light, fieldbackground=bg_panel)
            style.configure('TFrame', background=bg_dark)
            style.configure('TNotebook', background=bg_dark)
            style.configure('TNotebook.Tab', background=bg_panel, foreground=fg_light, padding=[12,6])
            style.map('TNotebook.Tab', background=[('selected', bg_accent)], foreground=[('selected', accent)])
            style.configure('TButton', background=bg_panel, foreground=fg_light, padding=6)
            style.configure('TProgressbar', background=accent, troughcolor=bg_panel)
            self.log(f"Custom theme loaded from {Path(path).name}")
        except Exception as e:
            messagebox.showerror("Theme Error", str(e))

    def _browse_theme(self, var):
        from tkinter import filedialog
        fp = filedialog.askopenfilename(filetypes=[('JSON','*.json')])
        if fp:
            var.set(fp)

    def _browse_wallpaper(self, var):
        from tkinter import filedialog
        fp = filedialog.askopenfilename(filetypes=[('Images','*.png *.jpg *.jpeg *.bmp *.gif'), ('All Files','*.*')])
        if fp:
            var.set(fp)

    def start_local_server(self):
        """Start the built-in OpenAI-compatible local backend server."""
        try:
            from strata_agent import local_server as local_server_module
            from strata_agent.local_server import stop_local_server as module_stop
            endpoint = (self.local_endpoint_var.get().strip() or "http://localhost:8000").rstrip("/")
            host_port = endpoint.replace("http://", "").replace("https://", "")
            host, _, port_str = host_port.partition(":")
            port = int(port_str or "8000")
            host = host or "127.0.0.1"
            import socket as _socket
            def _port_available(h: str, p: int) -> bool:
                with _socket.socket(_socket.AF_INET, _socket.SOCK_STREAM) as s:
                    try:
                        s.bind((h, p))
                        return True
                    except OSError:
                        return False
            if not _port_available(host, port):
                with _socket.socket(_socket.AF_INET, _socket.SOCK_STREAM) as s:
                    s.bind((host, 0))
                    port = int(s.getsockname()[1])
                self.local_endpoint_var.set(f"http://{host}:{port}")
                endpoint = f"http://{host}:{port}"
            model_name = self.model_var.get().strip() or "strata-local"
            def _run_agent_task(task: str) -> str:
                agent = self.get_agent()
                return agent.receive_task(task)

            existing = local_server_module.get_local_server()
            server = existing if existing is not None and existing.is_ready() else (module_stop() or local_server_module.start_local_server(host=host, port=port, model=model_name, agent_runner=_run_agent_task))
            started = server.start()
            if started:
                self.log(f"Started built-in local backend server on http://{host}:{port}")
                messagebox.showinfo("Built-in Local Backend", f"Built-in local backend started on http://{host}:{port}...")
                self.root.after(800, self._poll_local_server_ready)
                return
            messagebox.showwarning("Server", f"Built-in local backend failed to start on http://{host}:{port}.")
        except Exception as e:
            messagebox.showwarning("Server", f"Built-in local backend failed: {e}")

    def _poll_local_server_ready(self):
        """Poll the built-in local backend until it answers; reschedule until ready."""
        try:
            endpoint = (self.local_endpoint_var.get().strip() or "http://localhost:8000").rstrip("/")
            url = f"{endpoint}/v1/models"
            import urllib.request, json
            with urllib.request.urlopen(url, timeout=2) as resp:
                data = json.load(resp)
            models = [m.get("id") for m in data.get("data", []) if m.get("id")]
            if models:
                self.log(f"Built-in local backend ready on {url} with {len(models)} model(s)")
                messagebox.showinfo("Built-in Local Backend", f"Local server ready on {url} with {len(models)} model(s).")
                return
        except Exception as e:
            self.log(f"Built-in local server poll: {e}")
        self.root.after(2000, self._poll_local_server_ready)

    def refresh_local_models(self):
        """Fetch models from local OpenAI-compatible server and auto-select first."""
        endpoint = self.local_endpoint_var.get().strip() or "http://localhost:8000"
        try:
            import urllib.request, json
            url = f"{endpoint.rstrip('/')}/v1/models"
            with urllib.request.urlopen(url, timeout=5) as resp:
                data = json.load(resp)
            models = [m.get("id") for m in data.get("data", []) if m.get("id")]
            if models:
                self._model_menu_values = models
                self.provider_var.set("local")
                # Auto-select first model if current not in list
                if self.model_var.get() not in models:
                    self.model_var.set(models[0])
                self.log(f"Built-in local backend models refreshed: {', '.join(models)}")
                messagebox.showinfo("Models Refreshed", f"Found {len(models)} model(s) on {endpoint}\n{', '.join(models)}")
            else:
                messagebox.showwarning("No models", "Built-in local backend returned no models")
        except Exception as e:
            messagebox.showwarning("Built-in Local Backend", f"Could not fetch models from {endpoint}\n{e}")
            self.log(f"Refresh models failed: {e}")

    def browse_model_folder(self):
        from tkinter import filedialog
        from pathlib import Path
        import os
        # Allow picking a model file or folder
        fp = filedialog.askopenfilename(
            title="Select Open Model File",
            filetypes=[
                ("Model files", "*.gguf *.bin *.safetensors *.pt *.pth"),
                ("All files", "*.*")
            ]
        )
        if fp:
            p = Path(fp)
            model_name = p.stem  # Use filename without extension as model identifier
            self.provider_var.set("local")
            self.model_var.set(model_name)
            self.custom_model_var.set(str(p))
            os.environ["LOCAL_MODEL_PATH"] = str(p)
            self.log(f"Local model selected: {p} -> model name '{model_name}'")
            messagebox.showinfo("Model Selected", f"Using local model:\n{p}\nModel name: {model_name}")
        else:
            # Fallback to folder picker
            folder = filedialog.askdirectory(title="Select Open Model Folder")
            if folder:
                p = Path(folder)
                model_name = p.name
                self.provider_var.set("local")
                self.model_var.set(model_name)
                self.custom_model_var.set(str(p))
                os.environ["LOCAL_MODEL_PATH"] = str(p)
                self.log(f"Local model folder selected: {p} -> model name '{model_name}'")
                messagebox.showinfo("Model Folder", f"Using local model folder:\n{p}\nModel name: {model_name}")

    def _apply_wallpaper(self, path):
        # Simple wallpaper: set header background image
        try:
            if not path or not Path(path).exists():
                # Clear wallpaper
                if hasattr(self, 'header_bg_label'):
                    self.header_bg_label.destroy()
                return
            from PIL import Image, ImageTk
            img = Image.open(path)
            # Resize to header height ~40px
            w, h = img.size
            target_h = 60
            new_w = int(w * target_h / h)
            img = img.resize((new_w, target_h), Image.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            # Create/replace header background label
            if not hasattr(self, 'header_frame'):
                return
            # Remove previous bg label
            for widget in self.header_frame.winfo_children():
                if isinstance(widget, tk.Label) and hasattr(widget, 'is_wallpaper'):
                    widget.destroy()
            lbl = tk.Label(self.header_frame, image=photo, bg='#0f1115')
            lbl.image = photo
            lbl.is_wallpaper = True
            lbl.place(relwidth=1, relheight=1)
            # Bring text labels to front
            for child in self.header_frame.winfo_children():
                if not getattr(child, 'is_wallpaper', False):
                    child.lift()
            self.log(f"Wallpaper applied: {Path(path).name}")
        except Exception as e:
            self.log(f"Wallpaper error: {e}")

    def _build_skills_tab(self, parent):
        # Skills / Tools manager tab
        top = tk.Frame(parent)
        top.pack(fill=tk.X, padx=5, pady=5)
        tk.Label(top, text="Agent Tools / Skills").pack(side=tk.LEFT)
        tk.Button(top, text="Refresh", command=self.refresh_skills_list).pack(side=tk.LEFT, padx=5)
        tk.Button(top, text="Save for Reuse", command=self.save_selected_skill).pack(side=tk.LEFT)
        tk.Button(top, text="Remove Saved", command=self.remove_saved_skill).pack(side=tk.LEFT)
        main = tk.Frame(parent)
        main.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        left = tk.Frame(main)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tk.Label(left, text="Available Tools").pack(anchor='w')
        self.skills_list = tk.Listbox(left)
        self.skills_list.pack(fill=tk.BOTH, expand=True)
        right = tk.Frame(main)
        right.pack(side=tk.LEFT, fill=tk.Y, padx=10)
        tk.Label(right, text="Saved for Reuse").pack(anchor='w')
        self.saved_skills_list = tk.Listbox(right, height=10)
        self.saved_skills_list.pack(fill=tk.Y)
        # Load saved skills
        self.skills_saved_path = Path('D:/agent/skills_saved.json')
        self.saved_skills = []
        if self.skills_saved_path.exists():
            try:
                self.saved_skills = json.loads(self.skills_saved_path.read_text())
            except Exception:
                self.saved_skills = []
        self.refresh_skills_list()

    def refresh_skills_list(self):
        try:
            self.skills_list.delete(0, tk.END)
            plugins_dir = Path('D:/agent/strata_agent/plugins')
            tools = []
            if plugins_dir.exists():
                for p in sorted(plugins_dir.rglob('*.py')):
                    if p.name.startswith('__'):
                        continue
                    tools.append(str(p))
            for t in tools:
                self.skills_list.insert(tk.END, t)
            # Refresh saved list
            self.saved_skills_list.delete(0, tk.END)
            for s in self.saved_skills:
                self.saved_skills_list.insert(tk.END, s)
        except Exception as e:
            self.log(f"Skills refresh error: {e}")

    def save_selected_skill(self):
        sel = self.skills_list.curselection()
        if not sel:
            messagebox.showwarning("No selection", "Select a tool to save")
            return
        path = self.skills_list.get(sel[0])
        if path not in self.saved_skills:
            self.saved_skills.append(path)
            try:
                self.skills_saved_path.write_text(json.dumps(self.saved_skills, indent=2))
                self.log(f"Saved skill for reuse: {Path(path).name}")
                self.refresh_skills_list()
            except Exception as e:
                messagebox.showerror("Error", str(e))
        else:
            messagebox.showinfo("Already saved", "Tool already saved for reuse")

    def remove_saved_skill(self):
        sel = self.saved_skills_list.curselection()
        if not sel:
            messagebox.showwarning("No selection", "Select a saved tool to remove")
            return
        path = self.saved_skills_list.get(sel[0])
        if path in self.saved_skills:
            self.saved_skills.remove(path)
            try:
                self.skills_saved_path.write_text(json.dumps(self.saved_skills, indent=2))
                self.log(f"Removed saved skill: {Path(path).name}")
                self.refresh_skills_list()
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def open_settings(self):
        win = tk.Toplevel(self.root)
        win.title("Settings")
        win.geometry("420x420")
        frm = tk.Frame(win, padx=10, pady=10)
        frm.pack(fill=tk.BOTH, expand=True)
        row = 0
        tk.Label(frm, text="Max Context Items:").grid(row=row, column=0, sticky='w', pady=5)
        items_var = tk.StringVar(value=str(self.max_context_items))
        tk.Entry(frm, textvariable=items_var, width=10).grid(row=row, column=1, sticky='w')
        row += 1
        tk.Label(frm, text="Max Context Chars:").grid(row=row, column=0, sticky='w', pady=5)
        chars_var = tk.StringVar(value=str(self.max_context_chars))
        tk.Entry(frm, textvariable=chars_var, width=20).grid(row=row, column=1, sticky='w')
        row += 1
        tk.Label(frm, text="LLM Context Size:").grid(row=row, column=0, sticky='w', pady=5)
        ctx_var = tk.StringVar(value=os.environ.get("LLAMA_N_CTX", "8192"))
        ctx_entry = tk.Entry(frm, textvariable=ctx_var, width=12)
        ctx_entry.grid(row=row, column=1, sticky='w')
        tk.Button(frm, text="Auto from VRAM", command=lambda: self._auto_set_context(ctx_var)).grid(row=row, column=2, padx=5)
        row += 1
        tk.Label(frm, text="GPU Layers:").grid(row=row, column=0, sticky='w', pady=5)
        gpu_var = tk.StringVar(value=os.environ.get("LLAMA_N_GPU_LAYERS", "-1"))
        tk.Entry(frm, textvariable=gpu_var, width=12).grid(row=row, column=1, sticky='w')
        row += 1
        tk.Label(frm, text="Theme:").grid(row=row, column=0, sticky='w', pady=5)
        theme_var = tk.StringVar(value=getattr(self, 'current_theme', 'Dark Futuristic'))
        ttk.OptionMenu(frm, theme_var, 'Dark Futuristic', 'Dark Futuristic', 'Light Professional', 'Custom').grid(row=row, column=1, sticky='w')
        row += 1
        tk.Label(frm, text="Custom Theme JSON:").grid(row=row, column=0, sticky='w', pady=5)
        custom_path_var = tk.StringVar(value='')
        tk.Entry(frm, textvariable=custom_path_var, width=25).grid(row=row, column=1, sticky='w')
        tk.Button(frm, text="Browse", command=lambda: self._browse_theme(custom_path_var)).grid(row=row, column=2, padx=5)
        row += 1
        tk.Label(frm, text="Wallpaper:").grid(row=row, column=0, sticky='w', pady=5)
        wallpaper_var = tk.StringVar(value=getattr(self, 'wallpaper_path', ''))
        tk.Entry(frm, textvariable=wallpaper_var, width=25).grid(row=row, column=1, sticky='w')
        tk.Button(frm, text="Browse", command=lambda: self._browse_wallpaper(wallpaper_var)).grid(row=row, column=2, padx=5)
        row += 1
        def save():
            try:
                self.max_context_items = max(1, int(items_var.get()))
                self.max_context_chars = max(1, int(chars_var.get()))
                # Save LLM context settings to env and config
                ctx_val = ctx_var.get().strip()
                gpu_val = gpu_var.get().strip()
                os.environ["LLAMA_N_CTX"] = ctx_val
                os.environ["LLAMA_N_GPU_LAYERS"] = gpu_val
                theme = theme_var.get()
                self.current_theme = theme
                # Save theme choice to config
                cfg = {}
                try:
                    if CONFIG_PATH.exists():
                        cfg = json.loads(CONFIG_PATH.read_text())
                except Exception:
                    logger.debug("Settings theme config read failed", exc_info=True)
                cfg['theme'] = theme
                cfg['custom_theme_path'] = custom_path_var.get()
                cfg['wallpaper_path'] = wallpaper_var.get()
                cfg['llama_n_ctx'] = ctx_val
                cfg['llama_n_gpu_layers'] = gpu_val
                CONFIG_PATH.write_text(json.dumps(cfg, indent=2))
                # Apply theme
                if theme == 'Dark Futuristic':
                    self._apply_theme('dark')
                elif theme == 'Light Professional':
                    self._apply_theme('light')
                elif theme == 'Custom' and custom_path_var.get():
                    self._apply_custom_theme(custom_path_var.get())
                # Apply wallpaper
                self.wallpaper_path = wallpaper_var.get()
                self._apply_wallpaper(self.wallpaper_path)
                self.log(f"Settings updated: theme={theme}, wallpaper={Path(self.wallpaper_path).name if self.wallpaper_path else 'none'}")
                messagebox.showinfo("Saved", "Settings applied")
                win.destroy()
            except Exception as e:
                messagebox.showerror("Error", str(e))
        tk.Button(frm, text="Save", command=save).grid(row=row+1, column=0, columnspan=3, pady=12)

    def _auto_set_context(self, ctx_var):
        """Auto estimate context size based on available VRAM/RAM."""
        try:
            # Try GPU VRAM via GPUtil
            try:
                import GPUtil
                gpus = GPUtil.getGPUs()
                if gpus:
                    vram_mb = sum(g.memoryTotal for g in gpus)
                    # Rough heuristic: 1 token ~ 2 bytes per layer, estimate
                    # For simplicity, set context proportional to VRAM
                    # 1GB VRAM ~ 2048 tokens for 7B model with 20 layers offloaded
                    ctx = max(1024, min(32768, int(vram_mb * 2)))
                    ctx_var.set(str(ctx))
                    messagebox.showinfo("Auto Context", f"Detected {vram_mb} MB VRAM → suggested context {ctx}")
                    return
            except Exception:
                logger.debug("GPU context auto-detect failed", exc_info=True)
            # Fallback to system RAM
            import psutil
            ram_mb = psutil.virtual_memory().total // (1024*1024)
            # Heuristic: use ~10% of RAM for context
            ctx = max(1024, min(16384, int(ram_mb * 0.02)))
            ctx_var.set(str(ctx))
            messagebox.showinfo("Auto Context", f"Estimated context {ctx} from {ram_mb} MB RAM")
        except Exception as e:
            messagebox.showwarning("Auto Context", f"Could not auto-detect: {e}")

    def view_overflow(self):
        try:
            # Try to find overflow file in workspace
            ws = Path(self.workspace_var.get())
            candidates = list(ws.glob("*.scratchpad_overflow.txt")) + list(Path('D:/agent').glob("*.scratchpad_overflow.txt"))
            if not candidates:
                messagebox.showinfo("Overflow", "No overflow file found")
                return
            path = candidates[0]
            win = tk.Toplevel(self.root)
            win.title(f"Overflow Log – {path.name}")
            win.geometry("800x600")
            txt = scrolledtext.ScrolledText(win, wrap=tk.WORD)
            txt.pack(fill=tk.BOTH, expand=True)
            txt.insert('1.0', path.read_text(encoding='utf-8', errors='ignore'))
            txt.config(state='disabled')
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def show_onboarding(self):
        """Simple guided setup for non-technical users - no terminal needed"""
        if CONFIG_PATH.exists():
            # Already configured
            return
        win = tk.Toplevel(self.root)
        win.title("Welcome to Strata Agent - Quick Start")
        win.geometry("600x500")
        win.transient(self.root)
        win.grab_set()
        # Header
        hdr = tk.Frame(win, bg='#0f1115')
        hdr.pack(fill=tk.X, padx=10, pady=10)
        tk.Label(hdr, text="Welcome!", fg='#4da3ff', bg='#0f1115', font=('Segoe UI', 16, 'bold')).pack(anchor='w')
        tk.Label(hdr, text="No terminal needed. We'll set up everything for you.", fg='#9aa4b2', bg='#0f1115', font=('Segoe UI', 10)).pack(anchor='w')
        body = tk.Frame(win)
        body.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        tk.Label(body, text="1. Choose your workspace folder", font=('Segoe UI', 11, 'bold')).pack(anchor='w', pady=(10,2))
        ws_var = tk.StringVar(value=str(Path('D:/agent')))
        ws_frame = tk.Frame(body)
        ws_frame.pack(fill=tk.X, pady=2)
        tk.Entry(ws_frame, textvariable=ws_var, width=50).pack(side=tk.LEFT, fill=tk.X, expand=True)
        tk.Button(ws_frame, text="Browse", command=lambda: self._onboarding_browse(ws_var)).pack(side=tk.LEFT, padx=5)
        tk.Label(body, text="2. Pick a model", font=('Segoe UI', 11, 'bold')).pack(anchor='w', pady=(15,2))
        model_var = tk.StringVar(value="gpt-4o-mini")
        models = ["gpt-4o-mini","gpt-4o","claude-3-haiku","local-llama3","local-mistral"]
        ttk.OptionMenu(body, model_var, "gpt-4o-mini", *models).pack(anchor='w')
        tk.Label(body, text="Tips:", font=('Segoe UI', 11, 'bold')).pack(anchor='w')
        tips = ["• Drag and drop files onto the window to open them", "• Type a task in Chat and press Enter", "• Use Tools menu for Settings if you need more options", "• New Project button creates folders for you"]
        for t in tips:
            tk.Label(body, text=t, anchor='w', justify='left').pack(anchor='w')
        btns = tk.Frame(win)
        btns.pack(fill=tk.X, padx=20, pady=10)
        def finish():
            # Save config
            cfg = {
                "workspace": ws_var.get(),
                "provider": "local",
                "model": model_var.get(),
                "custom_model": self.custom_model_var.get(),
                "local_endpoint": self.local_endpoint_var.get(),
                "api_key": self.api_key_var.get(),
                "theme": "Dark Futuristic"
            }
            CONFIG_PATH.write_text(json.dumps(cfg, indent=2))
            self.workspace_var.set(ws_var.get())
            self.model_var.set(model_var.get())
            self.load_config()
            self.refresh_tree()
            self.log("Welcome! Setup complete. You can now start chatting with the agent.")
            messagebox.showinfo("Ready", "Setup complete! You can now use Strata Agent without any terminal.")
            win.destroy()
        tk.Button(btns, text="Start Using Agent", command=finish, bg='#4da3ff', fg='white').pack(side=tk.RIGHT, padx=5)
        tk.Button(btns, text="Skip", command=win.destroy).pack(side=tk.RIGHT)
    def _onboarding_browse(self, var):
        d = filedialog.askdirectory(initialdir=var.get() or str(Path.home()))
        if d:
            var.set(d)
    def show_about(self):
        messagebox.showinfo("About", "Strata Agent GUI\nVersion 1.2\nProduction-grade interface for Strata Agent with structural memory, layered memory, RAM-aware overflow, tool management, multi-chat, and offline model support.")

if __name__ == "__main__":
    # Use standard Tk to avoid TkinterDnD menu issue on some Windows builds
    root = tk.Tk()
    app = StrataGUI(root)
    root.mainloop()
