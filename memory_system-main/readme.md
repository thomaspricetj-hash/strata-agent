SyntheticMind Memory System

A modular, layered cognitive memory engine designed for AI agents, autonomous systems, and reasoning pipelines. It provides short‑term recall, long‑term persistence, compressed deep storage, graph‑based relational memory, truth‑tracking, indexing, decay, and agent‑driven access patterns — all in a single unified Rust crate.



This system is built for developers who want real cognitive memory behavior inside their agents: promotion, decay, reinforcement, compression, retrieval, and structural linking.



Features

🧠 Short‑Term Memory (STM)

Fast, volatile working memory for active items.



📚 Long‑Term Memory (LTM)

Persistent memory with reinforcement, decay, and metadata tracking.



📦 DeepStore

Compressed archival storage using pluggable compression backends.



🔗 Graph Memory

Relational memory graph linking items by meaning, context, or agent‑defined edges.



🔍 Index Memory

Token‑based inverted index for fast text/tag lookup.



✔ Ledger Memory

Truth‑state tracking (True, False, Unknown, Deprecated) for reasoning engines.



🧩 Compression Engine

Zstd‑backed (optional) or passthrough compression.



⏳ Decay Engine

Time‑based weakening of memory strength for realistic cognitive behavior.



🤖 SimpleAgent

Minimal agent implementation demonstrating memory‑driven decision flow.



Installation

1\. Add to your Cargo.toml

toml

\[dependencies]

memory\_system = { git = "https://github.com/YOUR\_USERNAME/memory\_system.git" }

If you want compression enabled:



toml

memory\_system = { git = "https://github.com/YOUR\_USERNAME/memory\_system.git", features = \["compression"] }

Basic Usage

Create a MemorySystem

rust

use memory\_system::MemorySystem;



let mem = MemorySystem::new();

Store Text in STM

rust

use memory\_system::src::api::add\_stm\_text;



let id = add\_stm\_text(\&mem, "hello world".into());

Retrieve it:



rust

use memory\_system::src::api::get\_stm\_item;



let item = get\_stm\_item(\&mem, id).unwrap();

println!("STM payload: {:?}", item.payload);

Promote to Long‑Term Memory

rust

let item = get\_stm\_item(\&mem, id).unwrap();



{

&#x20;   let mut ltm = mem.long\_term.write();

&#x20;   ltm.insert(item.clone());

}



let stored = mem.long\_term.read().get(id).unwrap();

Archive to DeepStore

rust

let comp = mem.compression.clone();



{

&#x20;   let mut deep = mem.deep\_store.write();

&#x20;   deep.save(id, \&item, \&comp).unwrap();

}



let restored = mem.deep\_store.read().restore(id, \&comp).unwrap();

Add to Graph Memory

rust

{

&#x20;   let mut graph = mem.graph.write();

&#x20;   graph.add(item.clone());

}



assert!(mem.graph.read().get(id).is\_some());

Decay a Memory Item

rust

use std::time::{SystemTime, Duration};



let mut item = item.clone();

item.meta.last\_accessed = SystemTime::now() - Duration::from\_secs(3600);



mem.decay\_engine.apply\_decay\_to\_item(\&mut item, Duration::from\_secs(3600));

Truth Tracking with Ledger

rust

use memory\_system::core::{TruthState};



{

&#x20;   let mut ledger = mem.ledger.write();

&#x20;   ledger.set\_state(id, TruthState::True, Some("agent".into()), None);

}



assert!(mem.ledger.read().is\_true(id));

Indexing

rust

{

&#x20;   let mut index = mem.index.write();

&#x20;   index.index\_item(\&item);

}



let results = mem.index.read().search("hello");

Full Example: End‑to‑End Agent Flow

rust

use memory\_system::{MemorySystem, SimpleAgent};



let mem = MemorySystem::new();

let agent = SimpleAgent::default();



// Add STM item

let id = add\_stm\_text(\&mem, "integration test".into());



// Agent thinks using memory

let decision = agent.think(\&mem, \&Default::default());

println!("Agent decision: {:?}", decision);

Project Structure

Code

memory\_system/

│

├── core/

│   ├── short\_term.rs

│   ├── long\_term.rs

│   ├── deep\_store.rs

│   ├── graph.rs

│   ├── index.rs

│   ├── ledger.rs

│   ├── compression.rs

│   ├── mod.rs

│

├── optimization/

│   ├── decay.rs

│   ├── reuse.rs

│

├── thinking/

│   ├── decision.rs

│

├── src/api/

│   ├── helpers.rs

│

└── simple\_agent.rs

Integrating With Your AI or Agent

1\. Use STM for active conversation or reasoning context

Agents write new observations into STM.



2\. Promote important items to LTM

Based on confidence, reinforcement, or agent rules.



3\. Archive old items into DeepStore

Keeps memory lightweight while preserving history.



4\. Build relational meaning with GraphMemory

Link memories by:



semantic similarity



temporal order



causal relationships



agent‑defined edges



5\. Use Ledger for truth‑tracking

Perfect for:



reasoning



contradiction detection



fact validation



6\. Use IndexMemory for fast lookup

Ideal for:



keyword search



tag‑based retrieval



semantic routing



7\. Apply decay for realistic cognitive behavior

Old memories weaken unless reinforced.



Running Tests

bash

cargo test -- --nocapture

All subsystems include full unit tests and a complete integration test.

## Structural Memory & Structural Thinking

The Memory System now includes structural memory for hierarchical reasoning and structural thinking with agent speed optimizations.

- **StructuralMemory** links MemoryItems to Chapters/Pages/Bulletins with cross-layer dedupe, summarize-before-relay with token budget, adaptive window sizing, and relevance-first retrieval.
- **StructuralThinkingEngine** provides `think` with cheap-task detection, token budget auto-tuning, pruning of dead windows, and top-k relevance retrieval.
- Speed improvements ported from Strata agents:
  * Summarize before relay with token budget per layer
  * Adaptive window size based on task simplicity
  * Prune dead windows and token cache entries
  * Relevance-first retrieval with top-k hydration
  * Cross-layer semantic dedupe
  * Batch operations via StructuralMemory

## BFLS Compression Integration

The Memory System now supports BitDrop Fold-Layer-Slide (BFLS) compression for DeepStore and in-memory token caches.

- Automatic detection: `CompressionMemory::new()` automatically locates `bfls.exe` at default paths including `D:/agent/-BFLS-Bitdrop-fold-layer-slide-main/bfls/target/release/bfls.exe`.
- Hybrid strategy: BFLS is tried first for compression; if the output is larger than input, the system falls back to zstd (or passthrough).
- Decompression magic detection: data starting with `BFLS` is routed to BFLS decompression, otherwise zstd is used.
- Strata Agent Integration: The Strata coding agent uses the same BFLS binary for persistent memory storage, token cache, and DeepStore archival, ensuring consistent compression across the Python agent and Rust memory system.

Usage with explicit BFLS path:

```rust
use memory_system::core::CompressionMemory;

let comp = CompressionMemory::with_bfls_path("D:/agent/-BFLS-Bitdrop-fold-layer-slide-main/bfls/target/release/bfls.exe");
```

The default `MemorySystem::new()` will automatically use BFLS when the binary is available, providing higher compression ratios for repetitive agent memory data while maintaining lossless round-trip guarantees.

## Recent Updates (Nov 2026)

### Layered Memory System
- `src/memory_system/layered/mod.rs` implements `LayeredMemorySystem` with fixed-size layers, sliding windows, token-cache dedupe, adaptive token budget, reference-counted pruning, and `chunk_group` clustering.
- Benchmark: 1,000 items across 4 layers in ~1.8 ms.
- Layers grow in depth with fixed size; sliding windows relay summaries up.

### Journal / Diary / Day Planner
- Workspaces added: `Journal`, `Diary`, `DayPlanner`.
- `memory_struct` binary exposes commands: `journal_record`, `journal_last`, `diary_add`, `diary_list`, `day_add`, `day_get`, `day_dates`.
- Python bridge `MemoryStructBridge` provides full API.
- Integrated with Strata Agent for automatic task recording and agent-owned token storage.

### Agent Integration
- Strata Agent uses structural memory via `MemoryStructBridge` for automatic summarization before relay.
- Model gating skips LLM for simple tasks; agent-owned tokens generated offline and stored in DayPlanner/Journal.
- Effective context window extended via BFLS compression and agent tokens; top-k summaries hydrated for LLM.

### Using with Your Models
1. Build bridges:
```bash
cargo build --release --bin memory_struct
cargo build --release --bin memory_compress
```
2. Configure agent with `config.json` specifying `api_provider` and `model`.
3. Run agent with `--layers 0 --window 5 --token-budget 512`.
4. Access workspaces via Python bridge or CLI binary.

### Performance Improvements
- Chunk grouping and clustering for memory items.
- Sliding window relay with token cache dedupe.
- Adaptive token budget based on content length.
- Pruning of dead windows reduces memory footprint.
- Structural summarization reduces LLM calls for simple work.

