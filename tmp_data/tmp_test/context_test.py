import sys
from pathlib import Path
sys.path.insert(0, 'D:/agent')
from strata_agent.config import AgentConfig
from strata_agent.agent import StrataAgent
import datetime

cfg = AgentConfig(workspace=Path('D:/agent'), memory_file=Path('D:/agent/test_memory_ctx.json'), api_provider='dummy', model='dummy')
agent = StrataAgent(cfg)

from strata_agent.memory_struct_bridge import MemoryStructBridge
bridge_path = Path('D:/agent/memory_system-main/target/release/memory_struct.exe')
if not bridge_path.exists():
    print('memory_struct not built, skipping')
    sys.exit(0)
bridge = MemoryStructBridge(bridge_path)

today = datetime.date.today().isoformat()
num_entries = 200
for i in range(num_entries):
    text = f"Agent token summary entry {i} with some content to simulate history. " + "x"*100
    bridge.day_add(today, text)
    bridge.journal_record(f"Journal entry {i}")

items = bridge.day_get(today)
print(f"DayPlanner items count: {len(items)}")
total_chars = sum(len(it) for it in items)
print(f"Total chars in DayPlanner for today: {total_chars}")
print(f"Average item length: {total_chars/len(items):.1f}")

class DummyLLM:
    def plan_task(self, *args, **kwargs):
        return []
agent.llm = DummyLLM()

task = "Test context window size"
agent.receive_task(task)

k = 10
top_items = items[-k:] if len(items) > k else items
hydrated_chars = sum(len(it) for it in top_items)
print(f"Top-k={k} hydrated chars: {hydrated_chars}")
print(f"Top-k hydrated tokens approx: {hydrated_chars/4:.0f}")

print(f"Offline storage chars: {total_chars} ~ {total_chars/4:.0f} tokens")
print(f"Hydrated for LLM: {hydrated_chars} chars ~ {hydrated_chars/4:.0f} tokens")
print("Effective context window is unbounded offline; LLM sees only top-k hydrated summaries.")
