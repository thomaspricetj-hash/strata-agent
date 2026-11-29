use crate::structure::{Chapter, Page, Bulletin};

#[derive(Debug, Clone)]
pub struct TableOfContents {
    pub chapters: Vec<Chapter>,
    pub pages: Vec<Page>,
    pub bulletins: Vec<Bulletin>,
}

impl TableOfContents {
    pub fn new() -> Self {
        Self {
            chapters: Vec::new(),
            pages: Vec::new(),
            bulletins: Vec::new(),
        }
    }

    pub fn add_chapter(&mut self, chapter: Chapter) {
        self.chapters.push(chapter);
    }

    pub fn add_page(&mut self, page: Page) {
        self.pages.push(page);
    }

    pub fn add_bulletin(&mut self, bulletin: Bulletin) {
        self.bulletins.push(bulletin);
    }

    pub fn summarize(&self) -> String {
        let mut out = String::new();

        out.push_str("=== Table of Contents ===\n");

        out.push_str("\n-- Chapters --\n");
        for ch in &self.chapters {
            out.push_str(&format!("  [{}] {}\n", ch.id, ch.title));
        }

        out.push_str("\n-- Pages --\n");
        for pg in &self.pages {
            out.push_str(&format!("  [{}] {}\n", pg.id, pg.title));
        }

        out.push_str("\n-- Bulletins --\n");
        for b in &self.bulletins {
            out.push_str(&format!("  [{}] {}\n", b.id, b.title));
        }

        out
    }
}
