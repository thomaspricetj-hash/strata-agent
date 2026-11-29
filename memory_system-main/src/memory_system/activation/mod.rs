//! Activation layer:
//! - Heat map (activation intensity)
//! - Cold map (suppression / dormancy)
//! - Overlay (combined view + utilities)

pub mod heat_map;
pub mod cold_map;
pub mod overlay;

pub use heat_map::HeatMap;
pub use cold_map::ColdMap;
pub use overlay::ActivationOverlay;
