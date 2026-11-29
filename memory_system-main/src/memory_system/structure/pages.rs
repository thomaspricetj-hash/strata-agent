use std::collections::HashMap;
use crate::core::MemoryId;

pub type PageId = u64;

#[derive(Debug, Clone)]
pub struct Page {
    pub id: PageId,
    pub title: String,
    pub items: Vec<MemoryId>,
}

#[derive(Debug)]
pub struct PageStore {
    pages: HashMap<PageId, Page>,
    next_id: PageId,
}

impl PageStore {
    pub fn new() -> Self {
        Self {
            pages: HashMap::new(),
            next_id: 1,
        }
    }

    fn alloc_id(&mut self) -> PageId {
        let id = self.next_id;
        self.next_id += 1;
        id
    }

    pub fn create(&mut self, title: String) -> PageId {
        let id = self.alloc_id();
        let page = Page {
            id,
            title,
            items: Vec::new(),
        };
        self.pages.insert(id, page);
        id
    }

    pub fn add_item(&mut self, page_id: PageId, item_id: MemoryId) {
        if let Some(pg) = self.pages.get_mut(&page_id) {
            pg.items.push(item_id);
        }
    }

    pub fn get(&self, id: PageId) -> Option<&Page> {
        self.pages.get(&id)
    }

    pub fn get_mut(&mut self, id: PageId) -> Option<&mut Page> {
        self.pages.get_mut(&id)
    }

    pub fn list(&self) -> Vec<&Page> {
        self.pages.values().collect()
    }
}
