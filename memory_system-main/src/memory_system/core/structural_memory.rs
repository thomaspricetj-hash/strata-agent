use std::collections::{HashMap, HashSet};
use crate::core::MemoryId;
use crate::structure::chapters::ChapterStore;
use crate::structure::chapters::ChapterId;
use crate::structure::pages::PageId;

/// Structural memory links memory items to chapters, pages and bulletins for hierarchical reasoning.
#[derive(Debug)]
pub struct StructuralMemory {
    chapter_store: ChapterStore,
    // Map MemoryId -> structural node type
    item_to_chapter: HashMap<MemoryId, ChapterId>,
    item_to_page: HashMap<MemoryId, PageId>,
    // Reverse indexes for fast retrieval
    chapter_items: HashMap<ChapterId, HashSet<MemoryId>>,
    page_items: HashMap<PageId, HashSet<MemoryId>>,
    // Token budget and summarization state
    token_budget_per_layer: usize,
    summary_cache: HashMap<MemoryId, String>,
}

impl StructuralMemory {
    pub fn new(token_budget: usize) -> Self {
        Self {
            chapter_store: ChapterStore::new(),
            item_to_chapter: HashMap::new(),
            item_to_page: HashMap::new(),
            chapter_items: HashMap::new(),
            page_items: HashMap::new(),
            token_budget_per_layer: token_budget,
            summary_cache: HashMap::new(),
        }
    }

    /// Link an item to a chapter with structural dedupe.
    pub fn link_to_chapter(&mut self, item_id: MemoryId, chapter_id: ChapterId) -> bool {
        if self.item_to_chapter.contains_key(&item_id) {
            // Cross-layer dedupe: skip if already linked
            return false;
        }
        self.item_to_chapter.insert(item_id, chapter_id);
        self.chapter_items.entry(chapter_id).or_default().insert(item_id);
        true
    }

    /// Summarize before relay: store summary and enforce token budget.
    pub fn summarize_and_budget(&mut self, item_id: MemoryId, content: &str) -> String {
        // Cheap summarizer: truncate to token budget ~ 4 chars per token
        let max_chars = self.token_budget_per_layer * 4;
        let summary = if content.len() > max_chars {
            content[..max_chars].to_string() + "..."
        } else {
            content.to_string()
        };
        self.summary_cache.insert(item_id, summary.clone());
        summary
    }

    /// Prune dead windows: remove items with no recent references.
    pub fn prune_dead(&mut self, dead_ids: &[MemoryId]) {
        for id in dead_ids {
            self.item_to_chapter.remove(id);
            self.item_to_page.remove(id);
            self.summary_cache.remove(id);
            // Remove from chapter_items
            for set in self.chapter_items.values_mut() {
                set.remove(id);
            }
            for set in self.page_items.values_mut() {
                set.remove(id);
            }
        }
    }

    /// Relevance-first retrieval: return top-k items from a chapter.
    pub fn get_relevant_from_chapter(&self, chapter_id: ChapterId, k: usize) -> Vec<MemoryId> {
        if let Some(set) = self.chapter_items.get(&chapter_id) {
            let mut items: Vec<MemoryId> = set.iter().copied().collect();
            // Simple heuristic rank by summary length
            items.sort_by_key(|id| self.summary_cache.get(id).map(|s| s.len()).unwrap_or(0));
            items.truncate(k);
            items
        } else {
            Vec::new()
        }
    }

    pub fn chapter_store_mut(&mut self) -> &mut ChapterStore {
        &mut self.chapter_store
    }

    pub fn token_budget(&self) -> usize {
        self.token_budget_per_layer
    }

    pub fn set_token_budget(&mut self, budget: usize) {
        self.token_budget_per_layer = budget;
    }
}
