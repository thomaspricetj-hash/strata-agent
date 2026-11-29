//! Structure layer:
//! - Chapters
//! - Pages
//! - Bulletins
//! - Table of Contents (TOC)

pub mod chapters;
pub mod pages;
pub mod bulletins;
pub mod toc;

pub use chapters::{Chapter, ChapterId};
pub use pages::{Page, PageId};
pub use bulletins::{Bulletin, BulletinId};
pub use toc::TableOfContents;
