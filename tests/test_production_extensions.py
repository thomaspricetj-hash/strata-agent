"""Tests for production extension building blocks."""
import tempfile
from pathlib import Path
from strata_agent.production_extensions import (
    HealthChecker,
    MultiAgentOrchestrator,
    RAGIndex,
    SecurityCompliance,
    SelfImprovement,
    TelemetryMetrics,
    ToolFactory,
)


def test_telemetry_metrics_record_and_summary():
    t = TelemetryMetrics()
    t.record("model-x", prompt_tokens=10, completion_tokens=5, latency_ms=12.0, cost_per_1k=0.01)
    s = t.summary()
    assert s["total_calls"] == 1
    assert s["tokens_in"] == 10
    assert s["tokens_out"] == 5
    assert s["cost_usd"] > 0


def test_rag_index_search():
    r = RAGIndex(window_size=10)
    r.add_doc("doc1", "python code")
    r.add_doc("doc2", "javascript react")
    assert r.search("python", top_k=1) == ["doc1"]
    assert r.search("javascript", top_k=1) == ["doc2"]


def test_mult_agent_orchestrator_decompose_and_run():
    o = MultiAgentOrchestrator(max_workers=2)

    def worker(task):
        return task.upper()

    results = o.run_parallel(["task one", "task two"], worker)
    assert len(results) == 2
    assert all(r["status"] == "ok" for r in results)


def test_self_improvement_records_and_suggests():
    s = SelfImprovement()
    s.record_feedback("explain_code", success=True, latency=0.5)
    s.record_feedback("explain_code", success=True, latency=0.4)
    assert s.suggest_improvements() == []


def test_security_compliance_sast_scan():
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "evil.py"
        p.write_text("import os\nos.system('ls')\n")
        findings = SecurityCompliance.sast_scan(Path(tmp))
        assert any("Unsafe call" in f["issue"] for f in findings)


def test_tool_factory_create_and_test(tmp_path=None):
    factory = ToolFactory(tools_dir=Path(tempfile.mkdtemp()))
    path = factory.create_tool("demo_tool", template="file_tool")
    assert path.exists()
    res = factory.test_tool("demo_tool")
    assert res["ok"] is True
    assert factory.register_tool("demo_tool2") is True
