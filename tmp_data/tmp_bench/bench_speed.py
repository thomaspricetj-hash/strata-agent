import time
from pathlib import Path
from strata_agent.config import AgentConfig
from strata_agent.layered_agent import LayeredAgent
import gc

cfg = AgentConfig(workspace=Path('.'), memory_file=Path('tmp_bench3.json'))

results = []
for n in [3, 0]:
    la = LayeredAgent(cfg, num_layers=n)
    # warm up
    t0 = time.perf_counter()
    la.process_task('bench speed test')
    t1 = time.perf_counter()
    results.append((n, la.num_layers, t1 - t0))
    gc.collect()

print(results)
for n, layers, t in results:
    print(f"num_layers param={n}, actual layers={layers}, time={t:.3f}s")
if len(results) == 2:
    t3, tauto = results[0][2], results[1][2]
    improvement = (t3 - tauto) / t3 * 100
    print(f"Speed improvement auto vs fixed 3 layers: {improvement:.1f}%")
