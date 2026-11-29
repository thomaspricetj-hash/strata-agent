//! Optimization layer:
//! - ReuseEngine
//! - DecayEngine
//! - Glossary (semantic anchor)

pub mod reuse;
pub mod decay;
pub mod glossary;

pub use reuse::ReuseEngine;
pub use decay::DecayEngine;
pub use glossary::{Glossary, GlossaryEntry};
