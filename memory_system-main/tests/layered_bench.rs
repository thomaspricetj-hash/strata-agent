use memory_system::layered::LayeredMemorySystem;
use memory_system::core::MemoryId;
use std::time::Instant;

#[test]
fn layered_memory_benchmark() {
    let num_layers = 4;
    let window_size = 10;
    let token_budget = 512;
    let start = Instant::now();
    let mut lms = LayeredMemorySystem::new(num_layers, window_size, token_budget);
    let item_count = 1000;
    for i in 0..item_count {
        let id = MemoryId(i as u64);
        let content = format!("task content number {} with some extra text for summarization", i);
        // relay up through layers
        let mut cur_id = id;
        let mut cur_content = content.clone();
        for layer in 0..num_layers-1 {
            if let Some(summary) = lms.relay_up(layer, cur_id, &cur_content) {
                cur_content = summary;
            }
        }
    }
    let elapsed = Instant::now().duration_since(start);
    println!("Layered memory relay for {} items across {} layers in {:?}", item_count, num_layers, elapsed);
    lms.prune_dead();
    // chunk group test
    let ids: Vec<MemoryId> = (0..100).map(|i| MemoryId(i as u64)).collect();
    let groups = lms.chunk_group(0, &ids);
    println!("Chunk groups formed: {}", groups.len());
    assert_eq!(lms.num_layers(), num_layers);
}
