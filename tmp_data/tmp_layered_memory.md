# Documentation for layered_memory.py

Module: D:\agent\strata_agent\layered_memory.py

## Classes and Functions

### Any

Special type indicating an unconstrained type.

- Any is compatible with every type.
- Any assumed to have all methods.
- All values assumed to be instances of Any.

Note that all the above statements are true from the point of view of
static type checkers. At runtime, Any should not be used with instance
checks.

### LayeredMemory

No docstring

### Memory

No docstring

### MultiLayeredIndex

Fixed-size layered inverted index with sliding window propagation.
Improves search speed by indexing per layer and relaying summaries upward.

### Path

PurePath subclass that can make system calls.

Path represents a filesystem path but unlike PurePath, also offers
methods to do system calls on path objects. Depending on your system,
instantiating a Path will return either a PosixPath or a WindowsPath
object. You can also instantiate a PosixPath or WindowsPath directly,
but cannot instantiate a WindowsPath on a POSIX system or vice versa.

### _hash_item

No docstring

### deque

deque([iterable[, maxlen]]) --> deque object

A list-like sequence optimized for data accesses near its endpoints.
