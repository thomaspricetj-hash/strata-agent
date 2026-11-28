import time
from pathlib import Path
from strata_agent.config import AgentConfig
from strata_agent.layered_agent import LayeredAgent
import gc

cfg = AgentConfig(workspace=Path('.'), memory_file=Path('tmp_bench_sub.json'))

for sub in [0, 1]:
    la = LayeredAgent(cfg, num_layers=2, window_size=3, sub_agent_layers=sub)
    t0 = time.perf_counter()
    la.process_task('bench sub agents')
    t1 = time.perf_counter()
    print(f'sub_agent_layers={sub}, layers={la.num_layers}, time={t1-t0:.3f}s')
    gc.collect()
