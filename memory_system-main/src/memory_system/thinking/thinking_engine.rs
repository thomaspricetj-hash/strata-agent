// src/memory_system/thinking/thinking_engine.rs
//
// Borrow-checker and module-path safe version: this file avoids relying on
// local `use` re-exports that may not exist and instead uses fully-qualified
// paths in signatures and bodies so it compiles regardless of where the
// parent module re-exports types.

#[derive(Debug)]
pub struct ThinkingEngine {
    pub weights: crate::memory_system::thinking::ThinkingWeights,
}

impl ThinkingEngine {
    pub fn new() -> Self {
        Self {
            weights: crate::memory_system::thinking::ThinkingWeights::default(),
        }
    }

    /// Extract raw cognitive signals from agent input.
    fn extract_state(
        &self,
        ctx: &crate::memory_system::AgentContext,
    ) -> crate::memory_system::thinking::ThinkingState {
        let mut state = crate::memory_system::thinking::ThinkingState::new();

        // Keywords
        state.keywords = ctx
            .input_text
            .split_whitespace()
            .map(|s| s.to_lowercase())
            .collect();

        // Urgency heuristic
        if ctx.input_text.contains("urgent") || ctx.input_text.contains("now") {
            state.urgency = 1.0;
        }

        // Sentiment heuristic
        if ctx.input_text.contains("good") {
            state.sentiment = 0.7;
        } else if ctx.input_text.contains("bad") {
            state.sentiment = -0.7;
        }

        state
    }

    /// Build review state from activation overlay.
    fn review(
        &self,
        mem: &crate::memory_system::MemorySystem,
    ) -> crate::memory_system::thinking::ReviewState {
        crate::memory_system::thinking::ReviewState::from_overlay(
            &mem.activation_overlay.read(),
            |id: crate::memory_system::core::MemoryId| {
                mem.short_term
                    .read()
                    .get(id)
                    .cloned()
                    .or_else(|| mem.long_term.read().get(id).cloned())
            },
            5,
        )
    }

    /// Compute confidence score.
    fn compute_confidence(
        &self,
        activation: f32,
        urgency: f32,
        sentiment: f32,
    ) -> f32 {
        activation * self.weights.activation_weight
            + urgency * self.weights.urgency_weight
            + sentiment * self.weights.sentiment_weight
    }

    /// Main cognitive loop.
    pub fn review_and_decide(
        &mut self,
        mem: &crate::memory_system::MemorySystem,
        ctx: &crate::memory_system::AgentContext,
    ) -> crate::memory_system::thinking::Decision {
        let state = self.extract_state(ctx);
        let review = self.review(mem);

        let selected = review.top_items.first().cloned();
        let activation = review.ranked.first().map(|(_, net)| *net).unwrap_or(0.0);

        let confidence = self.compute_confidence(activation, state.urgency, state.sentiment);

        let rationale = format!(
            "activation={:.2}, urgency={:.2}, sentiment={:.2}",
            activation, state.urgency, state.sentiment
        );

        crate::memory_system::thinking::Decision::new(selected, confidence, rationale)
    }
}

