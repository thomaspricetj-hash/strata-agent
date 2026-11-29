import time
from pathlib import Path
from strata_agent.config import AgentConfig
from strata_agent.layered_agent import LayeredAgent
import gc

cfg = AgentConfig(workspace=Path('.'), memory_file=Path('tmp_bench_auto.json'))

def run(parallel):
    la = LayeredAgent(cfg, num_layers=2, window_size=3, sub_agent_parallel=parallel)
    t0 = time.perf_counter()
    la.process_task('please lint the code and validate the files')
    t1 = time.perf_counter()
    return t1-t0

for p in [False, True]:
    times = []
    for _ in range(1):
        times.append(run(p))
        gc.collect()
    print(f'parallel={p} time={sum(times)/len(times):.3f}s')

# Compare auto layers vs fixed
la_fixed = LayeredAgent(cfg, num_layers=3, window_size=3)
t0 = time.perf_counter()
la_fixed.process_task('please lint the code')
t1 = time.perf_counter()
print(f'fixed 3 layers time={t1-t0:.3f}s')

la_auto = LayeredAgent(cfg, num_layers=0, window_size=3)
t0 = time.perf_counter()
la_auto.process_task('please lint the code')
t1 = time.perf_counter()
print(f'auto layers time={t1-t0:.3f}s, layers={la_auto.num_layers}')
