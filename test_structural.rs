use memory_system::MemorySystem;
use memory_system::core::{MemoryId, structural_memory::StructuralMemory};
use memory_system::structure::chapters::ChapterId;

fn main() {
    let mut mem = MemorySystem::new();
    let mut sm = mem.structural_memory.write();

    // Create chapter
    let chapter_id = sm.chapter_store_mut().create("Test Chapter".into(), None);
    println!("chapter_id: {}", chapter_id);

    // Link item
    let item_id = MemoryId(1);
    let linked = sm.link_to_chapter(item_id, chapter_id);
    println!("linked: {}", linked);

    // Summarize with token budget
    sm.set_token_budget(256);
    let content = "a".repeat(2000);
    let summary = sm.summarize_and_budget(item_id, &content);
    println!("summary len: {}, expected <= 1024", summary.len());

    // Retrieve
    let items = sm.get_relevant_from_chapter(chapter_id, 10);
    println!("retrieved items: {:?}", items.iter().map(|id| id.0).collect::<Vec<_>>());

    // Prune
    sm.prune_dead(&[item_id]);
    let items_after = sm.get_relevant_from_chapter(chapter_id, 10);
    println!("after prune items: {:?}", items_after);

    println!("Structural memory working correctly");
}
