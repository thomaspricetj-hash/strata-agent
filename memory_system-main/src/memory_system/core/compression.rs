use anyhow::Result;
use std::path::PathBuf;
use std::fs;
use std::process::Command;

/// CompressionMemory: abstraction over compression backends.
#[derive(Debug, Clone)]   // <-- REQUIRED: tests expect clone()
pub struct CompressionMemory {
    bfls_path: Option<PathBuf>,
}

impl CompressionMemory {
    pub fn new() -> Self {
        // Try to locate BFLS binary at common default locations
        let default_paths = [
            PathBuf::from("D:/agent/-BFLS-Bitdrop-fold-layer-slide-main/bfls/target/release/bfls.exe"),
            PathBuf::from("/usr/local/bin/bfls"),
            PathBuf::from("bfls.exe"),
        ];
        let bfls_path = default_paths.iter().find(|p| p.exists()).cloned();
        Self { bfls_path }
    }

    /// Create a CompressionMemory that uses BFLS binary at the given path if available.
    pub fn with_bfls_path<P: Into<PathBuf>>(path: P) -> Self {
        Self { bfls_path: Some(path.into()) }
    }

    /// Helper to check if BFLS is usable.
    fn bfls_available(&self) -> bool {
        if let Some(p) = &self.bfls_path {
            p.exists()
        } else {
            false
        }
    }

    pub fn compress(&self, data: Vec<u8>) -> Vec<u8> {
        // Try BFLS first if configured
        if self.bfls_available() {
            if let Some(comp) = self.compress_bfls(&data) {
                // Only use BFLS if it actually reduces size
                if comp.len() < data.len() {
                    return comp;
                }
                // If BFLS expands, fall through to zstd
            }
        }
        // Default: zstd if enabled, else passthrough.
        #[cfg(feature = "compression")]
        {
            zstd::encode_all(&data[..], 3).unwrap_or(data)
        }
        #[cfg(not(feature = "compression"))]
        {
            data
        }
    }

    fn compress_bfls(&self, data: &[u8]) -> Option<Vec<u8>> {
        let bfls = self.bfls_path.as_ref()?;
        // Use temp files in system temp dir
        let tmp_dir = std::env::temp_dir();
        let in_name = format!("bfls_in_{}.bin", std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().subsec_nanos());
        let out_name = format!("bfls_out_{}.bfls", std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().subsec_nanos());
        let in_path = tmp_dir.join(&in_name);
        let out_path = tmp_dir.join(&out_name);
        // Write input
        if let Err(_) = fs::write(&in_path, data) {
            return None;
        }
        // Run bfls compress
        let status = Command::new(bfls)
            .arg("compress")
            .arg(&in_path)
            .arg(&out_path)
            .status();
        // Cleanup input
        let _ = fs::remove_file(&in_path);
        if let Ok(s) = status {
            if s.success() && out_path.exists() {
                if let Ok(out_data) = fs::read(&out_path) {
                    let _ = fs::remove_file(&out_path);
                    return Some(out_data);
                }
            }
        }
        let _ = fs::remove_file(&out_path);
        None
    }

    pub fn decompress(&self, data: Vec<u8>) -> Result<Vec<u8>> {
        // Try BFLS decompress first if available; bfls.exe will fail gracefully on non-BFLS data
        if self.bfls_available() {
            if let Some(decomp) = self.decompress_bfls(&data) {
                return Ok(decomp);
            }
        }
        #[cfg(feature = "compression")]
        {
            Ok(zstd::decode_all(&data[..])?)
        }
        #[cfg(not(feature = "compression"))]
        {
            Ok(data)
        }
    }

    fn decompress_bfls(&self, data: &[u8]) -> Option<Vec<u8>> {
        let bfls = self.bfls_path.as_ref()?;
        let tmp_dir = std::env::temp_dir();
        let in_name = format!("bfls_in_{}.bfls", std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().subsec_nanos());
        let out_name = format!("bfls_out_{}.bin", std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().subsec_nanos());
        let in_path = tmp_dir.join(&in_name);
        let out_path = tmp_dir.join(&out_name);
        if let Err(_) = fs::write(&in_path, data) {
            return None;
        }
        let status = Command::new(bfls)
            .arg("decompress")
            .arg(&in_path)
            .arg(&out_path)
            .status();
        let _ = fs::remove_file(&in_path);
        if let Ok(s) = status {
            if s.success() && out_path.exists() {
                if let Ok(out_data) = fs::read(&out_path) {
                    let _ = fs::remove_file(&out_path);
                    return Some(out_data);
                }
            }
        }
        let _ = fs::remove_file(&out_path);
        None
    }
}
