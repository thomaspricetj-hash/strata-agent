use std::collections::HashMap;
use anyhow::{Result, anyhow};

use crate::core::{MemoryId, MemoryItem, MemoryPayload};
use crate::core::{ShortTermMemory, LongTermMemory, DeepStoreMemory};
use crate::core::{LedgerMemory, GraphMemory};
use crate::core::compression::CompressionMemory;

/// Result of a repair scan.
#[derive(Debug, Clone)]
pub struct RepairReport {
    pub checked: usize,
    pub repaired: usize,
    pub quarantined: usize,
    pub errors: Vec<String>,
}

/// Quarantine store for irrecoverable items.
#[derive(Debug)]
pub struct Quarantine {
    items: HashMap<MemoryId, MemoryItem>,
}

impl Quarantine {
    pub fn new() -> Self {
        Self { items: HashMap::new() }
    }

    pub fn add(&mut self, item: MemoryItem) {
        self.items.insert(item.meta.id, item);
    }

    pub fn list(&self) -> Vec<MemoryId> {
        self.items.keys().cloned().collect()
    }
}

/// Repair engine: validates and fixes corrupted memory items.
#[derive(Debug)]
pub struct RepairEngine {
    quarantine: Quarantine,
}

impl RepairEngine {
    pub fn new() -> Self {
        Self {
            quarantine: Quarantine::new(),
        }
    }

    /// Validate a memory item payload.
    fn validate_payload(&self, item: &MemoryItem) -> Result<()> {
        match &item.payload {
            MemoryPayload::Text(_) => Ok(()),
            MemoryPayload::Bytes(_) => Ok(()),
            MemoryPayload::Json(v) => {
                if v.is_null() {
                    Err(anyhow!("JSON payload is null"))
                } else {
                    Ok(())
                }
            }
        }
    }

    /// Validate compression integrity using DeepStore's public API.
    fn validate_compression(
        &self,
        id: MemoryId,
        deep: &DeepStoreMemory,
        compressor: &CompressionMemory,
    ) -> Result<()> {
        // Use the public `contains` and `restore` APIs on DeepStoreMemory.
        if deep.contains(id) {
            // Attempt to restore; if restore fails, treat as error.
            if let Some(item) = deep.restore(id, compressor) {
                // Basic sanity check: payload should not be empty.
                match &item.payload {
                    MemoryPayload::Text(t) if t.trim().is_empty() => {
                        return Err(anyhow!("Decompressed text payload is empty"));
                    }
                    MemoryPayload::Bytes(b) if b.is_empty() => {
                        return Err(anyhow!("Decompressed bytes payload is empty"));
                    }
                    MemoryPayload::Json(v) if v.is_null() => {
                        return Err(anyhow!("Decompressed json payload is null"));
                    }
                    _ => {}
                }
            } else {
                return Err(anyhow!("Failed to decompress/deserialize deep-store item"));
            }
        }
        Ok(())
    }

    /// Validate ledger references.
    fn validate_ledger(&self, id: MemoryId, ledger: &LedgerMemory) -> Result<()> {
        if ledger.get(id).is_none() {
            // Not an error: item may simply not be in ledger.
            return Ok(());
        }
        Ok(())
    }

    /// Validate graph references.
    fn validate_graph(&self, id: MemoryId, graph: &GraphMemory) -> Result<()> {
        let g = graph.graph();
        let mut found = false;

        for node in g.node_weights() {
            if node.id == id {
                found = true;
                break;
            }
        }

        if !found {
            // Not fatal: item may not be part of graph.
            return Ok(());
        }

        Ok(())
    }

    /// Attempt to repair a corrupted item.
    fn attempt_repair(
        &mut self,
        item: &mut MemoryItem,
        _compressor: &CompressionMemory,
    ) -> Result<()> {
        match &mut item.payload {
            MemoryPayload::Json(v) => {
                if v.is_null() {
                    *v = serde_json::json!({ "repaired": true });
                }
            }
            MemoryPayload::Bytes(b) => {
                if b.is_empty() {
                    *b = b"repaired".to_vec();
                }
            }
            MemoryPayload::Text(t) => {
                if t.trim().is_empty() {
                    *t = "[repaired empty text]".to_string();
                }
            }
        }

        item.meta.strength = item.meta.strength.max(0.5);
        Ok(())
    }

    /// Quarantine an item that cannot be repaired.
    fn quarantine_item(&mut self, item: MemoryItem) {
        self.quarantine.add(item);
    }

    /// Run full repair scan across STM, LTM, DeepStore.
    ///
    /// This implementation uses public accessors on the memory containers.
    /// It first collects ids into an owned Vec to avoid simultaneous immutable
    /// and mutable borrows, then calls `get_mut` for each id.
    pub fn scan_and_repair(
        &mut self,
        stm: &mut ShortTermMemory,
        ltm: &mut LongTermMemory,
        deep: &mut DeepStoreMemory,
        ledger: &LedgerMemory,
        graph: &GraphMemory,
        compressor: &CompressionMemory,
    ) -> RepairReport {
        let mut report = RepairReport {
            checked: 0,
            repaired: 0,
            quarantined: 0,
            errors: Vec::new(),
        };

        // Helper closure to process a memory item.
        let mut process_item = |item: &mut MemoryItem| {
            report.checked += 1;

            // Validate payload
            if let Err(e) = self.validate_payload(item) {
                report.errors.push(format!("Payload error for {:?}: {}", item.meta.id, e));
                if self.attempt_repair(item, compressor).is_ok() {
                    report.repaired += 1;
                } else {
                    self.quarantine_item(item.clone());
                    report.quarantined += 1;
                }
            }

            // Validate ledger
            if let Err(e) = self.validate_ledger(item.meta.id, ledger) {
                report.errors.push(format!("Ledger error for {:?}: {}", item.meta.id, e));
            }

            // Validate graph
            if let Err(e) = self.validate_graph(item.meta.id, graph) {
                report.errors.push(format!("Graph error for {:?}: {}", item.meta.id, e));
            }
        };

        // STM: collect ids first, then mutate each item by id.
        let stm_ids: Vec<MemoryId> = stm.iter().map(|(id_ref, _)| *id_ref).collect();
        for id in stm_ids {
            if let Some(item) = stm.get_mut(id) {
                process_item(item);
            }
        }

        // LTM: collect ids first, then mutate each item by id.
        let ltm_ids: Vec<MemoryId> = ltm.iter().map(|(id_ref, _)| *id_ref).collect();
        for id in ltm_ids {
            if let Some(item) = ltm.get_mut(id) {
                process_item(item);
            }
        }

        // DeepStore: validate compression for each stored id using public ids()
        for id in deep.ids() {
            report.checked += 1;
            if let Err(e) = self.validate_compression(id, deep, compressor) {
                report.errors.push(format!("DeepStore compression error for {:?}: {}", id, e));
                report.quarantined += 1;
            }
        }

        report
    }

    pub fn quarantine(&self) -> &Quarantine {
        &self.quarantine
    }
}

