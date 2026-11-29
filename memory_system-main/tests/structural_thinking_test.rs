use memory_system::MemorySystem;
use memory_system::core::MemoryId;
use memory_system::thinking::structural_thinking::StructuralThinkingEngine;

#[test]
fn structural_thinking_works() {
    let mut mem = MemorySystem::new();
    let mut sm = mem.structural_memory.write();

    let chapter_id = sm.chapter_store_mut().create("Thinking".into(), None);
    let item_id = MemoryId(42);
    sm.link_to_chapter(item_id, chapter_id);

    let engine = StructuralThinkingEngine::new(256);
    let content = "validate file format and summarize results".to_string();
    let summary = engine.think(&mut sm, item_id, &content);

    // Should be summarized and budget adjusted for simple work
    assert!(!summary.is_empty());
    assert_eq!(sm.token_budget(), 128, "simple work should halve budget");

    // Retrieve relevant
    let items = engine.retrieve_relevant(&sm, chapter_id, 5);
    assert!(items.contains(&item_id));

    // Prune
    engine.prune(&mut sm, &[item_id]);
    let items_after = engine.retrieve_relevant(&sm, chapter_id, 5);
    assert!(!items_after.contains(&item_id));
}
