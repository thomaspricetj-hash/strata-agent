use std::collections::HashMap;
use crate::core::MemoryId;

pub type BulletinId = u64;

#[derive(Debug, Clone)]
pub struct Bulletin {
    pub id: BulletinId,
    pub title: String,
    pub summary: String,
    pub related_items: Vec<MemoryId>,
}

#[derive(Debug)]
pub struct BulletinBoard {
    bulletins: HashMap<BulletinId, Bulletin>,
    next_id: BulletinId,
}

impl BulletinBoard {
    pub fn new() -> Self {
        Self {
            bulletins: HashMap::new(),
            next_id: 1,
        }
    }

    fn alloc_id(&mut self) -> BulletinId {
        let id = self.next_id;
        self.next_id += 1;
        id
    }

    pub fn create(&mut self, title: String, summary: String) -> BulletinId {
        let id = self.alloc_id();
        let bulletin = Bulletin {
            id,
            title,
            summary,
            related_items: Vec::new(),
        };
        self.bulletins.insert(id, bulletin);
        id
    }

    pub fn add_related(&mut self, bulletin_id: BulletinId, item_id: MemoryId) {
        if let Some(b) = self.bulletins.get_mut(&bulletin_id) {
            b.related_items.push(item_id);
        }
    }

    pub fn get(&self, id: BulletinId) -> Option<&Bulletin> {
        self.bulletins.get(&id)
    }

    pub fn list(&self) -> Vec<&Bulletin> {
        self.bulletins.values().collect()
    }
}
