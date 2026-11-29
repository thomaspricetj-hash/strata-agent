use crate::core::MemoryId;
use crate::core::structural_memory::StructuralMemory;
use crate::structure::chapters::ChapterId;

/// Structural thinking engine that uses structural memory for hierarchical reasoning
/// with speed optimizations: summarize-before-relay, token budget, pruning, relevance-first.
pub struct StructuralThinkingEngine {
    token_budget: usize,
}

impl StructuralThinkingEngine {
    pub fn new(token_budget: usize) -> Self {
        Self { token_budget }
    }

    /// Think structurally: summarize, enforce budget, prune dead windows, relevance-first retrieval.
    pub fn think(
        &self,
        structural_mem: &mut StructuralMemory,
        item_id: MemoryId,
        content: &str,
    ) -> String {
        // Summarize before relay with token budget
        let summary = structural_mem.summarize_and_budget(item_id, content);
        // Adaptive window: shrink budget for cheap tasks
        let is_simple = is_simple_work(content);
        if is_simple {
            structural_mem.set_token_budget(self.token_budget / 2);
        } else {
            structural_mem.set_token_budget(self.token_budget);
        }
        // Cross-layer dedupe already handled in link_to_chapter
        summary
    }

    /// Relevance-first retrieval from a chapter with top-k and lazy hydration.
    pub fn retrieve_relevant(
        &self,
        structural_mem: &StructuralMemory,
        chapter_id: ChapterId,
        k: usize,
    ) -> Vec<MemoryId> {
        structural_mem.get_relevant_from_chapter(chapter_id, k)
    }

    /// Prune dead windows with reference counting heuristic.
    pub fn prune(&self, structural_mem: &mut StructuralMemory, dead_ids: &[MemoryId]) {
        structural_mem.prune_dead(dead_ids);
    }
}

fn is_simple_work(content: &str) -> bool {
    let lower = content.to_lowercase();
    matches!(lower.as_str().find("lint"), Some(_)) 
        || lower.contains("format")
        || lower.contains("validate")
        || lower.contains("summarize")
        || lower.contains("check")
        || lower.contains("review")
        || lower.contains("test")
        || lower.contains("verify")
}
