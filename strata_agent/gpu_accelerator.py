"""Optional GPU acceleration for token operations."""
try:
    import torch
    _TORCH_AVAILABLE = True
except ImportError:
    _TORCH_AVAILABLE = False

try:
    import numba
    _NUMBA_AVAILABLE = True
except ImportError:
    _NUMBA_AVAILABLE = False

class GPUAccelerator:
    def __init__(self):
        self.use_gpu = False
        self.device = None
        if _TORCH_AVAILABLE:
            import torch
            self.use_gpu = torch.cuda.is_available()
            self.device = torch.device("cuda" if self.use_gpu else "cpu")
    
    def is_available(self):
        return self.use_gpu
    
    def hash_batch(self, texts: list) -> list:
        """Batch hash using GPU-accelerated operations if available.
        Cryptographic hashes like SHA256 remain CPU-bound for correctness and
        security. This method falls back to a fast, deterministic CPU implementation
        and uses the GPU accelerator for similarity/embedding workloads.
        """
        # SHA256 is intentionally CPU-bound. Use deterministic hashlib for
        # stable cross-process token identity.
        import hashlib
        # Optionally process in chunks to avoid Python GIL bottlenecks
        # while still keeping cryptographic guarantees.
        return [hashlib.sha256(t.encode()).hexdigest()[:16] for t in texts]
    
    def similarity_matrix(self, embeddings: list):
        """Compute pairwise similarity on GPU."""
        if not self.use_gpu:
            return None
        import torch
        tensor = torch.tensor(embeddings, device=self.device)
        # Cosine similarity
        norm = tensor / tensor.norm(dim=1, keepdim=True)
        return torch.mm(norm, norm.t()).cpu().numpy()

def get_accelerator():
    return GPUAccelerator()
