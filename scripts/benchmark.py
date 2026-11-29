"""Benchmark suite for Strata Agent."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import time
import tempfile
from strata_agent.memory import Memory
from strata_agent.config import AgentConfig
from strata_agent.layered_agent import LayeredAgent
from strata_agent.layered_token_cache import LayeredTokenCache
from strata_agent.ast_analyzer import ASTAnalyzer
from strata_agent.repo_analyzer import RepoAnalyzer

def bench_memory():
    print("=== Memory Delta Benchmark ===")
    tmp = Path(tempfile.mkdtemp())
    f = tmp / "mem.json"
    start = time.perf_counter()
    m = Memory(f)
    for i in range(100):
        m.add_task(f"task {i}")
    elapsed = time.perf_counter() - start
    # Verify correctness
    m2 = Memory(f)
    assert len(m2.data["tasks"]) == 100
    print(f"100 tasks written/read in {elapsed:.4f}s - OK")

def bench_layered_agent():
    print("\n=== Layered Agent Benchmark ===")
    tmp_dir = Path(tempfile.mkdtemp())
    mem_file = tmp_dir / "memory.json"
    cfg = AgentConfig(workspace=Path('.'), memory_file=mem_file)
    start = time.perf_counter()
    la = LayeredAgent(cfg, num_layers=3, window_size=5)
    res = la.process_task("Benchmark layered agent task")
    elapsed = time.perf_counter() - start
    assert res["num_layers"] == 3
    assert "token_cache_stats" in res
    print(f"Layered agent processed in {elapsed:.4f}s - OK")

def bench_token_cache():
    print("\n=== Layered Token Cache Benchmark ===")
    start = time.perf_counter()
    c = LayeredTokenCache(layer_size=10)
    for i in range(500):
        c.store(f"token chunk {i} with some content")
    elapsed = time.perf_counter() - start
    stats = c.stats()
    assert stats["unique_chunks"] == 500
    assert stats["num_layers"] >= 1
    print(f"500 tokens stored in {elapsed:.4f}s - OK")
    print(f"Layers: {stats['num_layers']}, Unique: {stats['unique_chunks']}")

def bench_ast():
    print("\n=== AST Analyzer Benchmark ===")
    analyzer = ASTAnalyzer()
    files = list(Path("strata_agent").rglob("*.py"))[:10]
    start = time.perf_counter()
    for f in files:
        analyzer.analyze_file(f)
    elapsed = time.perf_counter() - start
    print(f"AST analyzed {len(files)} files in {elapsed:.4f}s - OK")

def bench_repo():
    print("\n=== Repo Analyzer Benchmark ===")
    ra = RepoAnalyzer(Path('.'))
    start = time.perf_counter()
    summary = ra.summarize()
    elapsed = time.perf_counter() - start
    assert "Repository Analysis" in summary
    print(f"Repo analyzed in {elapsed:.4f}s - OK")

if __name__ == "__main__":
    bench_memory()
    bench_layered_agent()
    bench_token_cache()
    bench_ast()
    bench_repo()
    print("\n=== All benchmarks passed ===")
