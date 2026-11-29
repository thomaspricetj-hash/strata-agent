/// Tunable weights for cognitive evaluation.
#[derive(Debug, Clone)]
pub struct ThinkingWeights {
    pub activation_weight: f32,
    pub urgency_weight: f32,
    pub sentiment_weight: f32,
    pub recency_weight: f32,
}

impl ThinkingWeights {
    pub fn default() -> Self {
        Self {
            activation_weight: 1.0,
            urgency_weight: 0.7,
            sentiment_weight: 0.5,
            recency_weight: 0.4,
        }
    }
}
