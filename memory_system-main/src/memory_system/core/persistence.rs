// src/memory_system/core/persistence.rs

use std::fs::{self, File};
use std::io::{Read, Write};
use std::path::{Path, PathBuf};

use anyhow::{Result, anyhow};
use serde_json;

use crate::core::{MemoryId, MemoryItem};
use crate::core::compression::CompressionMemory;

/// Unified persistence interface.
pub trait PersistenceAdapter: Send + Sync {
    fn save(&self, id: MemoryId, item: &MemoryItem) -> Result<()>;
    fn load(&self, id: MemoryId) -> Result<Option<MemoryItem>>;
    fn delete(&self, id: MemoryId) -> Result<()>;
}

/// ------------------------------
/// Disk Adapter
/// ------------------------------
#[derive(Debug)]
pub struct DiskAdapter {
    root: PathBuf,
    compressor: CompressionMemory,
}

impl DiskAdapter {
    pub fn new<P: Into<PathBuf>>(root: P, compressor: CompressionMemory) -> Self {
        let root = root.into();
        fs::create_dir_all(&root).ok();
        Self { root, compressor }
    }

    fn path_for(&self, id: MemoryId) -> PathBuf {
        self.root.join(format!("{}.json.zstd", id.0))
    }

    /// Ensure the parent directory for `path` exists.
    /// Uses `Path` (previously unused) to inspect the parent and create it if needed.
    fn ensure_parent_exists(path: &Path) -> Result<()> {
        if let Some(parent) = path.parent() {
            fs::create_dir_all(parent)?;
        }
        Ok(())
    }
}

impl PersistenceAdapter for DiskAdapter {
    fn save(&self, id: MemoryId, item: &MemoryItem) -> Result<()> {
        let path = self.path_for(id);
        // Ensure parent directory exists (uses Path)
        Self::ensure_parent_exists(&path)?;

        let raw = serde_json::to_vec(item)?;
        let compressed = self.compressor.compress(raw);

        let mut file = File::create(&path)
            .map_err(|e| anyhow!("Failed to create persistence file {:?}: {}", path, e))?;
        file.write_all(&compressed)
            .map_err(|e| anyhow!("Failed to write persistence file {:?}: {}", path, e))?;
        Ok(())
    }

    fn load(&self, id: MemoryId) -> Result<Option<MemoryItem>> {
        let path = self.path_for(id);
        if !path.exists() {
            return Ok(None);
        }

        let mut file = File::open(&path)
            .map_err(|e| anyhow!("Failed to open persistence file {:?}: {}", path, e))?;
        let mut buf = Vec::new();
        file.read_to_end(&mut buf)
            .map_err(|e| anyhow!("Failed to read persistence file {:?}: {}", path, e))?;

        let decompressed = self.compressor.decompress(buf)?;
        let item: MemoryItem = serde_json::from_slice(&decompressed)
            .map_err(|e| anyhow!("Failed to deserialize persisted item {:?}: {}", path, e))?;
        Ok(Some(item))
    }

    fn delete(&self, id: MemoryId) -> Result<()> {
        let path = self.path_for(id);
        if path.exists() {
            fs::remove_file(&path)
                .map_err(|e| anyhow!("Failed to remove persistence file {:?}: {}", path, e))?;
        }
        Ok(())
    }
}

/// ------------------------------
/// S3 Adapter (feature-gated)
/// ------------------------------
#[cfg(feature = "persistence")]
use rusoto_core::Region;
#[cfg(feature = "persistence")]
use rusoto_s3::{S3Client, S3, PutObjectRequest, GetObjectRequest, DeleteObjectRequest};

#[cfg(feature = "persistence")]
#[derive(Debug)]
pub struct S3Adapter {
    bucket: String,
    prefix: String,
    client: S3Client,
    compressor: CompressionMemory,
}

#[cfg(feature = "persistence")]
impl S3Adapter {
    pub fn new(bucket: String, prefix: String, compressor: CompressionMemory) -> Self {
        Self {
            bucket,
            prefix,
            client: S3Client::new(Region::UsEast1),
            compressor,
        }
    }

    fn key_for(&self, id: MemoryId) -> String {
        format!("{}/{}.json.zstd", self.prefix, id.0)
    }
}

#[cfg(feature = "persistence")]
impl PersistenceAdapter for S3Adapter {
    fn save(&self, id: MemoryId, item: &MemoryItem) -> Result<()> {
        let raw = serde_json::to_vec(item)?;
        let compressed = self.compressor.compress(raw);

        let req = PutObjectRequest {
            bucket: self.bucket.clone(),
            key: self.key_for(id),
            body: Some(compressed.into()),
            ..Default::default()
        };

        self.client.put_object(req).sync()
            .map_err(|e| anyhow!("S3 put_object failed for key {}: {}", self.key_for(id), e))?;
        Ok(())
    }

    fn load(&self, id: MemoryId) -> Result<Option<MemoryItem>> {
        let req = GetObjectRequest {
            bucket: self.bucket.clone(),
            key: self.key_for(id),
            ..Default::default()
        };

        let output = self.client.get_object(req).sync();
        if let Err(_) = output {
            return Ok(None);
        }

        let obj = output?;
        let stream = obj.body.ok_or_else(|| anyhow!("Empty S3 body for key {}", self.key_for(id)))?;
        let bytes = stream.concat2().sync()
            .map_err(|e| anyhow!("Failed to read S3 body for key {}: {}", self.key_for(id), e))?;

        let decompressed = self.compressor.decompress(bytes.to_vec())?;
        let item: MemoryItem = serde_json::from_slice(&decompressed)
            .map_err(|e| anyhow!("Failed to deserialize S3 item for key {}: {}", self.key_for(id), e))?;
        Ok(Some(item))
    }

    fn delete(&self, id: MemoryId) -> Result<()> {
        let req = DeleteObjectRequest {
            bucket: self.bucket.clone(),
            key: self.key_for(id),
            ..Default::default()
        };

        self.client.delete_object(req).sync()
            .map_err(|e| anyhow!("S3 delete_object failed for key {}: {}", self.key_for(id), e))?;
        Ok(())
    }
}

/// ------------------------------
/// Adapter Factory
/// ------------------------------
pub enum AdapterKind {
    Disk { root: PathBuf },
    #[cfg(feature = "persistence")]
    S3 { bucket: String, prefix: String },
}

pub struct AdapterFactory;

impl AdapterFactory {
    pub fn build(kind: AdapterKind, compressor: CompressionMemory) -> Box<dyn PersistenceAdapter> {
        match kind {
            AdapterKind::Disk { root } => {
                Box::new(DiskAdapter::new(root, compressor))
            }

            #[cfg(feature = "persistence")]
            AdapterKind::S3 { bucket, prefix } => {
                Box::new(S3Adapter::new(bucket, prefix, compressor))
            }
        }
    }
}
