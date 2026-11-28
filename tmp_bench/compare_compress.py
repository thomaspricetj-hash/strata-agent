import time, zlib
from pathlib import Path
from strata_agent.bfls_compressor import BFLSCompressor

# Sample data
text = ' '.join(['The quick brown fox jumps over the lazy dog']*2000)
data = text.encode('utf-8')

# zlib
t0 = time.perf_counter()
z = zlib.compress(data)
t1 = time.perf_counter()
z_time = t1 - t0
z_size = len(z)

# BFLS
bfls_path = Path("D:/agent/-BFLS-Bitdrop-fold-layer-slide-main/bfls/target/release/bfls.exe")
compressor = BFLSCompressor(bfls_path)
t0 = time.perf_counter()
b = compressor.compress_string(text)
t1 = time.perf_counter()
b_time = t1 - t0
b_size = len(b) if b else 0

print(f'Original size: {len(data)} bytes')
print(f'zlib size: {z_size} bytes, time {z_time:.4f}s, ratio {len(data)/z_size:.2f}x')
if b:
    print(f'BFLS size: {b_size} bytes, time {b_time:.4f}s, ratio {len(data)/b_size:.2f}x')
else:
    print('BFLS not available')
