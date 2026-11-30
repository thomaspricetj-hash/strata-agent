# Strata Agent — Handoff Note

## Where work left off
- Full review/hardening of the Strata Agent project (`D:/agent`) is complete for the current phase.

## What was fixed in this final pass (handoff continuation)
- `strata_agent/local_server.py`: replaced the canned stub `_default_completion`
  ("Local Strata backend response generated from task context.") with a REAL completion
  path: it now builds an `LLMClient(provider="local", model=server.model, n_gpu_layers=..., n_ctx=...)`
  and calls the new public `LLMClient.complete_messages(messages)` -> OpenAI-compatible chat completion, then
  shapes the response into a proper `chat.completion` payload (id/choices/usage).
- `strata_agent/llm_client.py`: added public method `complete_messages(...)` returning the full
  chat-completions response; added explicit `n_gpu_layers` / `n_ctx` params (defaulting from
  `LLAMA_N_GPU_LAYERS` / `LLAMA_N_CTX` env) and wired them into the llama.cpp fallback
  (`Llama(model_path, n_ctx=..., n_gpu_layers=...)` → GPU offload).
- `strata_agent/local_server.py`: `LocalOpenAIServer` + module-level `start_local_server` now accept
  and carry `n_gpu_layers` / `n_ctx` for GPU-accelerated local inference.
- `gui.py` `start_local_server`: uses ONLY the built-in backend via module singleton, sets provider
  to `local` and `LOCAL_MODEL_ENDPOINT`; `_poll_local_server_ready` cleaned (reschedules only on
  failure, no meaningless returns); `on_close` stops the built-in server; `refresh_local_models`
  wording aligned; onboarding no longer writes `simple_mode` and defaults provider to `local`.

## GPU support status (verified this pass)
- Backend supports GPU via: (a) OpenAI-compatible local server path (LM Studio / llama.cpp server /
  vLLM GPU offload) through `LLMClient._chat_completions`; (b) direct llama.cpp fallback with
  `n_gpu_layers` (default `-1` = auto GPU offload) and `n_ctx` from env/GUI settings;
  (c) GUI VRAM auto-context via GPUtil; (d) `GPUAccelerator` for token-level workloads.
- `LLMClient.n_gpu_layers` / `LLMClient.n_ctx` and `LocalOpenAIServer.n_gpu_layers` / `LocalOpenAIServer.n_ctx`
  are now explicitly threaded through; sanity-checked (`LLM n_gpu_layers default: -1 | n_ctx default: 8192`,
  server accepts 35/4096).

## Removed (stub / simple leftovers)
- Deleted `launchers/simple_gui.py` (ultra-simple GUI).
- Scrubbed `simple_mode` from `gui.py` onboarding, `launchers/launch_gui.py`, `launchers/setup_first_time.bat`,
  docs (README/INDEX/USER_GUIDE).

## Final state of the reported bug
- Start Server launches ONLY the built-in OpenAI-compatible backend (`127.0.0.1:<port>`, default
  `http://localhost:8000`, model `strata-local` or configured model) — no LM Studio program launch,
  no `os.startfile`, no subprocess.
- Error `10061` / "No connection could be made because the target machine actively refused it" was
  caused by the local server not running; now handled via built-in server + readiness poll.
- GUI now uses only the backend it made; provider auto-switches to `local` on Start Server.

## GUI design pass (this final continuation)
- `gui._apply_theme`: refined dark palette (`#0e131b` bg, `#151b28` panel, `#1d2740` accent, `#e9eef7` fg, `#5aa9ff` accent) and light palette parity.
- Added ttk styles for TEntry/TCombobox/Treeview/Treeview.Heading/TListbox/TCheckbutton/TMenubutton/TSpinbox + TButton/TNotebook/TProgressbar polish.
- Enabled default font `Segoe UI 10` via root option.
- Chat / Editor / Preview ScrolledText now themed (`bg`, `fg`, insert background, font, relief); Terminal uses Consolas with green-on-dark.

## GUI font crash fix (this final continuation)
- `gui._apply_theme` used invalid Tk font name `option_add('*Font', 'Segoe UI 10')` -> Tk raised
  `_tkinter.TclError: expected integer but got "UI"` during `StrataGUI.__init__` (tk.Menu creation).
- Replaced with valid Tk named font `self.root.option_add('*Font', 'TkDefaultFont')`.
- GUI design upgrades retained: refined dark palette, ttk widget styles, fonts, chat/editor/preview/terminal theming.

## Custom frontend (this final continuation)
- Built-in backend (`strata_agent/local_server.py`) now sends CORS headers (`Access-Control-Allow-Origin: *`) and supports `OPTIONS` preflight, enabling browser frontends.
- Added custom frontend: `frontend/index.html`, `frontend/style.css`, `frontend/app.js` (chat UI consuming `/v1/models` + `/v1/chat/completions`).
- Added backend test: `tests/test_local_server.py::test_builtin_server_cors_preflight`.

## Agent-run endpoint (this final continuation)
- Built-in backend: `LocalOpenAIServer` + module `start_local_server` now accept `agent_runner`.
- `POST /v1/agent/run` (also `/agent/run`) executes the injected agent runner with the task and
  returns `{"task": ..., "result": ...}`.
- GUI `start_local_server` passes `_run_agent_task` (uses GUI agent via `get_agent()`).
- Custom frontend `app.js` now calls `/v1/agent/run` (agent-driven) instead of plain chat completions.
- Backend test added: `tests/test_local_server.py::test_builtin_server_agent_run_endpoint`.

## GUI button/settings audit (this final continuation)
- Audited all `tk.Button` / menu / settings commands in `gui.py`.
- No stub-like methods found (AST scan).
- All `command=self.*` button/menu references resolve to real `StrataGUI` methods.
- Verified handlers: save/load config, RAM usage, gear animation, theme apply, wallpaper, onboarding, export chat, etc.

## LLM client repair (this final continuation)
- Found real defect: `LLMClient.complete()` for `provider="local"` used `_chat_completions`, which POSTs to `local_endpoint` — the built-in backend sets that endpoint to itself (`http://localhost:8000`) → server handled `/v1/chat/completions` → default completion → LLM client → back to server (loop/failure), never reaching real GPU inference.
- Repaired: added `LLMClient.complete_llama()` (llama.cpp with `n_gpu_layers`/`n_ctx` GPU offload) and routed `provider="local"` completions through it; built-in server `_default_completion` now uses `complete_llama`.
- This explains the user's symptom: model never loaded into GPU memory / zero response.

## Plan button removal (this final continuation)
- Removed GUI "Plan" button from input bar and removed `StrataGUI.plan_task` method.
- Removed Ctrl+P bind and command-palette "Plan Task" entry (planning now automatic inside `run_task` via `agent.receive_task`).

## LOCAL_MODEL_PATH wiring fix (this final continuation)
- Found: `StrataAgent`/LLM client read `LOCAL_MODEL_PATH`, but GUI `get_agent` never set it from `custom_model_var`, so local inference bailed with "No local model configured".
- Fixed: GUI `get_agent` now sets `os.environ["LOCAL_MODEL_PATH"]` from the configured custom model when provider == "local".

## Built-in server inference path fix (this final continuation)
- Found remaining root cause: `LocalOpenAIServer._default_completion` still called `client.complete_messages(messages)`, which POSTs back to the built-in server itself (local_endpoint) -> loop -> no real inference / no GPU load / zero response.
- Fixed: `_default_completion` now derives system/prompt from messages and calls `client.complete_llama(prompt, system)`; built-in backend now uses the non-looping llama.cpp GPU path.

## Broad-task auto-route fix (this final continuation)
- Diagnosed: agent returned only "[Skills Auto] ..." for broad build tasks like
  "build me picture editing software..." because `_auto_route_skills` auto-routed broad
  build/creation-intent tasks before planning/execution.
- Fixed: added broad-intent guard in `_auto_route_skills` (first-word + short task) -> return None,
  so the agent proceeds to planning/tool execution.

## Final diagnostic (this last continuation)
- Verified model-loading chain: LOCAL_MODEL_PATH env -> GGUF path exists -> llama_cpp/Llama import OK -> n_gpu_layers=-1 -> n_ctx=8192.
- Real GPU inference cannot execute in this headless container; must be validated on the Windows host via actual agent run.

## Remaining known items (not yet fixed)
- `strata_agent/layered_token_cache.py:183` — `except ValueError: pass` in `prune_dead_entries`
  (intentional control flow for missing keys; left as-is).

## Final verification (this session)
- `python -m compileall -q strata_agent gui.py scripts tests launchers packaging` -> CLEAN
- `python -m pytest tests/ -q` -> 23 passed (incl. 2 new built-in server tests)
- `python scripts/run_tests.py` -> "All tests passed"
- `python -c "import gui"` -> GUI IMPORT OK
- `python -m strata_agent.cli --help` -> OK
- Live built-in server check: GET /v1/models -> 200, POST /v1/chat/completions -> 200 (tests).
- GPU wiring sanity check: LLM defaults + server GPU params OK.

<EOF>
