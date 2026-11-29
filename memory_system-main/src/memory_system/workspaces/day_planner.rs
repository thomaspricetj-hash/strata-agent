use std::collections::HashMap;
use crate::core::MemoryItem;

/// Day planner for scheduling tasks and notes per date.
#[derive(Debug)]
pub struct DayPlanner {
    plans: HashMap<String, Vec<MemoryItem>>,
}

impl DayPlanner {
    pub fn new() -> Self {
        Self {
            plans: HashMap::new(),
        }
    }

    pub fn add(&mut self, date: &str, item: MemoryItem) {
        self.plans.entry(date.to_string()).or_default().push(item);
    }

    pub fn get(&self, date: &str) -> Option<&Vec<MemoryItem>> {
        self.plans.get(date)
    }

    pub fn all(&self) -> &HashMap<String, Vec<MemoryItem>> {
        &self.plans
    }

    pub fn list_dates(&self) -> Vec<String> {
        self.plans.keys().cloned().collect()
    }
}
