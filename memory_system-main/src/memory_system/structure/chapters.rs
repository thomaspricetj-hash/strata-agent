use std::collections::HashMap;
use crate::core::MemoryId;

pub type ChapterId = u64;

#[derive(Debug, Clone)]
pub struct Chapter {
    pub id: ChapterId,
    pub title: String,
    pub description: Option<String>,
    pub pages: Vec<MemoryId>,
}

#[derive(Debug)]
pub struct ChapterStore {
    chapters: HashMap<ChapterId, Chapter>,
    next_id: ChapterId,
}

impl ChapterStore {
    pub fn new() -> Self {
        Self {
            chapters: HashMap::new(),
            next_id: 1,
        }
    }

    fn alloc_id(&mut self) -> ChapterId {
        let id = self.next_id;
        self.next_id += 1;
        id
    }

    pub fn create(&mut self, title: String, description: Option<String>) -> ChapterId {
        let id = self.alloc_id();
        let chapter = Chapter {
            id,
            title,
            description,
            pages: Vec::new(),
        };
        self.chapters.insert(id, chapter);
        id
    }

    pub fn add_page(&mut self, chapter_id: ChapterId, page_id: MemoryId) {
        if let Some(ch) = self.chapters.get_mut(&chapter_id) {
            ch.pages.push(page_id);
        }
    }

    pub fn get(&self, id: ChapterId) -> Option<&Chapter> {
        self.chapters.get(&id)
    }

    pub fn get_mut(&mut self, id: ChapterId) -> Option<&mut Chapter> {
        self.chapters.get_mut(&id)
    }

    pub fn list(&self) -> Vec<&Chapter> {
        self.chapters.values().collect()
    }
}
