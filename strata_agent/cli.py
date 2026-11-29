"""CLI interface."""
import argparse
from pathlib import Path
from .config import AgentConfig
from .agent import StrataAgent

def main():
    parser = argparse.ArgumentParser(description="Strata coding agent")
    parser.add_argument("--task", required=True, help="Task description")
    parser.add_argument("--workspace", default=".", help="Workspace path")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    parser.add_argument("--memory-file", default="data/memory/memory.json", help="Memory file path")
    parser.add_argument("--config", default=None, help="Config JSON file path")
    parser.add_argument("--layers", type=int, default=1, help="Number of layers for layered agent. 0 = auto-estimate")
    parser.add_argument("--window", type=int, default=5, help="Sliding window size between layers")
    parser.add_argument("--sub-layers", type=int, default=1, help="Sub-agent layers for simple work. 0 = disabled")
    parser.add_argument("--sub-model", type=str, default=None, help="Model for sub-agents. Auto-select cheaper if not set")
    parser.add_argument("--token-cache", type=str, default=None, help="Path to token cache file for persistence")
    parser.add_argument("--adviser", action="store_true", help="Enable session adviser that reads whole session history")
    parser.add_argument("--adviser-model", type=str, default=None, help="Model for adviser, auto-select cheaper if not set")
    parser.add_argument("--adviser-layers", type=int, default=None, help="Adviser layers, auto-tuned if not set")
    parser.add_argument("--adviser-window", type=int, default=None, help="Adviser window size, auto-tuned if not set")
    parser.add_argument("--token-budget", type=int, default=None, help="Token budget per relay, auto-tuned if not set")
    args = parser.parse_args()
    
    if args.config:
        from .config_loader import load_config
        config = load_config(Path(args.config))
    else:
        config = AgentConfig(workspace=Path(args.workspace), memory_file=Path(args.memory_file))
    
    if args.layers > 1:
        from .layered_agent import LayeredAgent
        agent = LayeredAgent(
            config,
            num_layers=args.layers,
            window_size=args.window,
            sub_agent_layers=args.sub_layers,
            sub_agent_model=args.sub_model,
            token_cache_file=Path(args.token_cache) if args.token_cache else None,
            adviser_enabled=args.adviser,
            adviser_model=args.adviser_model,
            adviser_layers=args.adviser_layers,
            adviser_window=args.adviser_window,
            token_budget=args.token_budget
        )
        print("Receiving task via layered agent...")
        result = agent.process_task(args.task)
        if args.json:
            import json
            print(json.dumps(result))
        else:
            print(f"Layers: {result['num_layers']}, Window: {result['window_size']}")
            for k,v in result['results'].items():
                print(f"\n{k}:")
                print(v[:500])
            print("\nWindows:", result['windows'])
        return
    
    agent = StrataAgent(config)
    
    print("Receiving task...")
    plan_text = agent.receive_task(args.task)
    if args.json:
        import json
        output = {"plan": plan_text, "task": args.task}
        print(json.dumps(output))
        return
    print(plan_text)
    
    print("\nExecuting plan...")
    # Parse plan steps from text
    steps = [line.strip() for line in plan_text.splitlines() if line.strip() and line[0].isdigit()]
    results = agent.execute_plan(steps)
    print(results)
    
    print("\nSummary:")
    summary = agent.summarize_results(args.task, results)
    print(summary)

if __name__ == "__main__":
    main()
