import sys
sys.path.insert(0, 'D:/agent')
from pathlib import Path
from strata_agent.scratchpad import ScratchpadManager

sp = ScratchpadManager(layer_size=100, base_path=Path('D:/agent/test_scratchpad.json'))
N = 10000
for i in range(N):
    sp.append(f"Message {i} with some content " + "x"*200)

stats = sp.stats()
print(stats)
context = sp.build_context(max_items=1000)
chars = len(context)
tokens = chars/4
print(f"Context chars: {chars}, tokens approx: {tokens:.0f}")
print(f"Num layers: {stats['num_layers']}, total items: {stats['total_items']}")
