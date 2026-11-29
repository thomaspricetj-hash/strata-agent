use memory_system::MemorySystem;
use memory_system::core::MemoryId;

#[test]
fn structural_memory_basic() {
    let mut mem = MemorySystem::new();
    let mut sm = mem.structural_memory.write();

    // Create chapter
    let chapter_id = sm.chapter_store_mut().create("Test Chapter".into(), None);
    assert!(chapter_id > 0);

    let item_id = MemoryId(1);
    // Link
    let linked = sm.link_to_chapter(item_id, chapter_id);
    assert!(linked, "first link should succeed");

    // Dedupe
    let linked_again = sm.link_to_chapter(item_id, chapter_id);
    assert!(!linked_again, "duplicate link should be deduped");

    // Summarize with budget
    sm.set_token_budget(256);
    let content = "a".repeat(2000);
    let summary = sm.summarize_and_budget(item_id, &content);
    // 256 tokens ~ 1024 chars
    assert!(summary.len() <= 1028, "summary should respect token budget");

    // Retrieve
    let items = sm.get_relevant_from_chapter(chapter_id, 10);
    assert!(items.contains(&item_id), "item should be retrievable");

    // Prune
    sm.prune_dead(&[item_id]);
    let items_after = sm.get_relevant_from_chapter(chapter_id, 10);
    assert!(!items_after.contains(&item_id), "item should be pruned");
}
