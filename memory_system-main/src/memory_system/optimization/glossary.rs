use std::collections::HashMap;
use crate::core::MemoryId;
use crate::activation::ActivationOverlay;

/// A single glossary entry: definition, aliases, examples, tags.
#[derive(Debug, Clone)]
pub struct GlossaryEntry {
    pub term: String,
    pub definition: String,
    pub aliases: Vec<String>,
    pub examples: Vec<String>,
    pub tags: Vec<String>,
    pub strength: f32, // reinforced by reuse + activation
}

impl GlossaryEntry {
    pub fn new<T: Into<String>>(term: T, definition: T) -> Self {
        Self {
            term: term.into(),
            definition: definition.into(),
            aliases: Vec::new(),
            examples: Vec::new(),
            tags: Vec::new(),
            strength: 1.0,
        }
    }

    pub fn reinforce(&mut self, amount: f32) {
        self.strength = (self.strength + amount).min(10.0);
    }

    pub fn decay(&mut self, amount: f32) {
        self.strength = (self.strength * (1.0 - amount)).max(0.01);
    }
}

/// Glossary: semantic anchor for the entire memory system.
/// AI agents use this to ensure consistent meaning.
#[derive(Debug)]
pub struct Glossary {
    entries: HashMap<String, GlossaryEntry>,
    alias_map: HashMap<String, String>, // alias → canonical term
    base_reinforce: f32,
    base_decay: f32,
}

impl Glossary {
    pub fn new() -> Self {
        Self {
            entries: HashMap::new(),
            alias_map: HashMap::new(),
            base_reinforce: 0.10,
            base_decay: 0.02,
        }
    }

    /// Add a new glossary term.
    pub fn add_entry(&mut self, entry: GlossaryEntry) {
        let term = entry.term.clone();
        self.entries.insert(term.clone(), entry);
    }

    /// Add alias for a term.
    pub fn add_alias<T: Into<String>>(&mut self, alias: T, canonical: T) {
        self.alias_map.insert(alias.into(), canonical.into());
    }

    /// Resolve alias → canonical term.
    fn resolve_term<'a>(&'a self, term: &'a str) -> &'a str {
        self.alias_map.get(term).map(|s| s.as_str()).unwrap_or(term)
    }

    /// Lookup glossary entry by term or alias.
    pub fn get(&self, term: &str) -> Option<&GlossaryEntry> {
        let canonical = {
            let c = self.resolve_term(term);
            c.to_string()
        };
        self.entries.get(&canonical)
    }

    pub fn get_mut(&mut self, term: &str) -> Option<&mut GlossaryEntry> {
        let canonical = {
            let c = self.resolve_term(term);
            c.to_string()
        };
        self.entries.get_mut(&canonical)
    }

    /// Fuzzy lookup: find closest term by prefix or alias.
    pub fn fuzzy_lookup(&self, query: &str) -> Option<&GlossaryEntry> {
        let q = query.to_lowercase();

        // direct match
        if let Some(e) = self.get(&q) {
            return Some(e);
        }

        // alias match
        if let Some(canonical) = self.alias_map.get(&q) {
            return self.entries.get(canonical);
        }

        // prefix match
        for (term, entry) in &self.entries {
            if term.to_lowercase().starts_with(&q) {
                return Some(entry);
            }
        }

        None
    }

    /// Reinforce glossary entry based on activation overlay.
    pub fn reinforce_term(&mut self, term: &str, overlay: &ActivationOverlay, id: MemoryId) {
        let canonical = {
            let c = self.resolve_term(term);
            c.to_string()
        };

        if let Some(entry) = self.entries.get_mut(&canonical) {
            let net = overlay.net_for(id);
            let factor = if net >= 0.0 {
                self.base_reinforce * (1.0 + net.min(5.0))
            } else {
                self.base_reinforce * (1.0 - (-net).min(0.9))
            };
            entry.reinforce(factor);
        }
    }

    /// Apply decay to glossary entries.
    pub fn decay_all(&mut self) {
        for entry in self.entries.values_mut() {
            entry.decay(self.base_decay);
        }
    }

    /// List all glossary terms.
    pub fn terms(&self) -> Vec<String> {
        self.entries.keys().cloned().collect()
    }

    /// List all entries.
    pub fn entries(&self) -> Vec<&GlossaryEntry> {
        self.entries.values().collect()
    }
}

