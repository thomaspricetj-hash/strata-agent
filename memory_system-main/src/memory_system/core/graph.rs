use petgraph::graph::{Graph, NodeIndex};
use petgraph::Directed;

use crate::core::{MemoryId, MemoryItem};

#[derive(Debug, Clone)]
pub struct GraphNode {
    pub id: MemoryId,
    pub label: String,
    pub item: Option<MemoryItem>,   // NEW: store MemoryItem when needed
}

#[derive(Debug, Clone)]
pub struct GraphEdge {
    pub label: String,
}

#[derive(Debug)]
pub struct GraphMemory {
    graph: Graph<GraphNode, GraphEdge, Directed>,
    id_map: std::collections::HashMap<MemoryId, NodeIndex>,   // NEW: fast lookup
}

impl GraphMemory {
    pub fn new() -> Self {
        Self {
            graph: Graph::new(),
            id_map: std::collections::HashMap::new(),
        }
    }

    /// Existing API: add a node with a label
    pub fn add_node(&mut self, id: MemoryId, label: String) -> NodeIndex {
        let idx = self.graph.add_node(GraphNode {
            id,
            label,
            item: None,
        });
        self.id_map.insert(id, idx);
        idx
    }

    /// Existing API: add an edge
    pub fn add_edge(
        &mut self,
        from: NodeIndex,
        to: NodeIndex,
        label: String,
    ) {
        self.graph.add_edge(from, to, GraphEdge { label });
    }

    /// NEW: Required by tests — add a MemoryItem directly
    pub fn add(&mut self, item: MemoryItem) {
        let id = item.meta.id;

        let idx = self.graph.add_node(GraphNode {
            id,
            label: format!("item:{id:?}"),
            item: Some(item),
        });

        self.id_map.insert(id, idx);
    }

    /// NEW: Required by tests — get MemoryItem by MemoryId
    pub fn get(&self, id: MemoryId) -> Option<&MemoryItem> {
        let idx = self.id_map.get(&id)?;
        let node = self.graph.node_weight(*idx)?;
        node.item.as_ref()
    }

    /// Existing API: expose raw graph
    pub fn graph(&self) -> &Graph<GraphNode, GraphEdge, Directed> {
        &self.graph
    }
}
