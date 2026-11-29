//! Workspace layer:
//! - Scratchpad
//! - Journal
//! - Diary
//! - SummaryWorkspace
//! - SkimmingWorkspace

pub mod scratchpad;
pub mod journal;
pub mod diary;
pub mod summary;
pub mod skimming;
pub mod day_planner;

pub use scratchpad::Scratchpad;
pub use journal::Journal;
pub use diary::Diary;
pub use summary::SummaryWorkspace;
pub use skimming::SkimmingWorkspace;
pub use day_planner::DayPlanner;
