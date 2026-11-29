use memory_system::MemorySystem;
use memory_system::core::{
    MemoryId, MemoryItem, MemoryPayload,
    ShortTermMemory, LongTermMemory, DeepStoreMemory,
    CompressionMemory, GraphMemory,
};
use memory_system::optimization::DecayEngine;
use memory_system::src::api::{add_stm_text, get_stm_item};

use std::time::{Duration, SystemTime};

//
// ─────────────────────────────────────────────────────────────
//   SHORT‑TERM MEMORY TESTS
// ─────────────────────────────────────────────────────────────
//

#[test]
fn stm_insert_and_get() {
    let mut stm = ShortTermMemory::new();

    let id = MemoryId(1);
    let item = MemoryItem::new_text(id, "hello".into());
    stm.insert(item.clone());

    let got = stm.get(id).unwrap();
    assert_eq!(got.meta.id, id);
    assert_eq!(got.payload, item.payload);
}

#[test]
fn stm_iter_and_len() {
    let mut stm = ShortTermMemory::new();
    for i in 1..=5 {
        stm.insert(MemoryItem::new_text(MemoryId(i), format!("item{i}")));
    }

    assert_eq!(stm.len(), 5);
    assert_eq!(stm.iter().count(), 5);
}

//
// ─────────────────────────────────────────────────────────────
//   LONG‑TERM MEMORY TESTS
// ─────────────────────────────────────────────────────────────
//

#[test]
fn ltm_insert_and_get() {
    let mut ltm = LongTermMemory::new();

    let id = MemoryId(10);
    let item = MemoryItem::new_text(id, "deep thought".into());
    ltm.insert(item.clone());

    let got = ltm.get(id).unwrap();
    assert_eq!(got.payload, item.payload);
}

//
// ─────────────────────────────────────────────────────────────
//   COMPRESSION TESTS
// ─────────────────────────────────────────────────────────────
//

#[test]
fn compression_round_trip() {
    let comp = CompressionMemory::new();

    let data = b"this is a test payload".to_vec();
    let compressed = comp.compress(data.clone());
    let decompressed = comp.decompress(compressed).unwrap();

    assert_eq!(decompressed, data);
}

//
// ─────────────────────────────────────────────────────────────
//   DEEP STORE TESTS
// ─────────────────────────────────────────────────────────────
//

#[test]
fn deep_store_save_restore() {
    let mut deep = DeepStoreMemory::new();
    let comp = CompressionMemory::new();

    let id = MemoryId(99);
    let item = MemoryItem::new_text(id, "persist me".into());

    deep.save(id, &item, &comp).unwrap();
    let restored = deep.restore(id, &comp).unwrap();

    assert_eq!(restored.payload, item.payload);
}

//
// ─────────────────────────────────────────────────────────────
//   DECAY ENGINE TESTS
// ─────────────────────────────────────────────────────────────
//

#[test]
fn decay_reduces_strength() {
    let mut item = MemoryItem::new_text(MemoryId(1), "hello".into());
    item.meta.last_accessed = SystemTime::now() - Duration::from_secs(3600);

    let decay = DecayEngine::new();
    decay.apply_decay_to_item(&mut item, Duration::from_secs(3600));

    assert!(item.meta.strength < 1.0);
}

//
// ─────────────────────────────────────────────────────────────
//   GRAPH MEMORY TESTS
// ─────────────────────────────────────────────────────────────
//

#[test]
fn graph_add_and_find_node() {
    let mut graph = GraphMemory::new();

    let id = MemoryId(7);
    let item = MemoryItem::new_text(id, "node".into());

    graph.add(item.clone());
    let found = graph.get(id);

    assert!(found.is_some());
    assert_eq!(found.unwrap().payload, item.payload);
}

//
// ─────────────────────────────────────────────────────────────
//   API HELPER TESTS
// ─────────────────────────────────────────────────────────────
//

#[test]
fn api_add_and_get() {
    let mem = MemorySystem::new();

    let id = add_stm_text(&mem, "hello world".into());
    let item = get_stm_item(&mem, id).unwrap();

    assert_eq!(item.payload, MemoryPayload::Text("hello world".into()));
}

//
// ─────────────────────────────────────────────────────────────
//   FULL SYSTEM INTEGRATION TEST
// ─────────────────────────────────────────────────────────────
//

#[test]
fn full_system_integration() {
    let mem = MemorySystem::new();

    // Add STM item
    let id = add_stm_text(&mem, "integration test".into());
    let item = get_stm_item(&mem, id).unwrap();
    assert_eq!(item.payload, MemoryPayload::Text("integration test".into()));

    // Promote to LTM
    {
        let mut ltm = mem.long_term.write();
        ltm.insert(item.clone());
    }
    let ltm = mem.long_term.read();
    let ltm_item = ltm.get(id).unwrap();
    assert_eq!(ltm_item.payload, item.payload);

    // DeepStore round-trip
    {
        let mut deep = mem.deep_store.write();
        let comp = mem.compression.clone();
        deep.save(id, &item, &comp).unwrap();
        let restored = deep.restore(id, &comp).unwrap();
        assert_eq!(restored.payload, item.payload);
    }

    // Graph add
    {
        let mut graph = mem.graph.write();
        graph.add(item.clone());
        assert!(graph.get(id).is_some());
    }

    // Decay
    {
        let mut item = item.clone();
        item.meta.last_accessed = SystemTime::now() - Duration::from_secs(7200);
        mem.decay_engine.apply_decay_to_item(&mut item, Duration::from_secs(7200));
        assert!(item.meta.strength < 1.0);
    }
}

