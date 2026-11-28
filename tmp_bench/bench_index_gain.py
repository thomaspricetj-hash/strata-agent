import time
from pathlib import Path
from strata_agent.config import AgentConfig
from strata_agent.layered_agent import LayeredAgent

cfg = AgentConfig(workspace=Path('.'), memory_file=Path('tmp_bench_idx.json'))

def run_with_index():
    la = LayeredAgent(cfg, num_layers=3, window_size=5)
    t0 = time.perf_counter()
    la.process_task('please lint the code and validate files')
    t1 = time.perf_counter()
    return t1-t0

def run_without_index():
    la = LayeredAgent(cfg, num_layers=3, window_size=5)
    # monkey patch to disable index augmentation
    la.get_relevant_context = lambda q, max_items=5: ''
    t0 = time.perf_counter()
    la.process_task('please lint the code and validate files')
    t1 = time.perf_counter()
    return t1-t0

print('with index')
print(run_with_index())
print('without index')
print(run_without_index())
