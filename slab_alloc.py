#!/usr/bin/env python3
"""slab_alloc - Slab allocator for fixed-size object pools (Bonwick design)."""
import sys, json

class Slab:
    def __init__(self, obj_size, count):
        self.obj_size = obj_size; self.count = count
        self.free_list = list(range(count)); self.used = set()
    
    def alloc(self):
        if not self.free_list: return None
        idx = self.free_list.pop(); self.used.add(idx); return idx
    
    def free(self, idx):
        if idx in self.used:
            self.used.discard(idx); self.free_list.append(idx); return True
        return False
    
    @property
    def full(self): return len(self.free_list) == 0
    @property
    def empty(self): return len(self.used) == 0

class Cache:
    def __init__(self, name, obj_size, slab_count=16):
        self.name = name; self.obj_size = obj_size; self.slab_count = slab_count
        self.slabs_partial = []; self.slabs_full = []; self.slabs_empty = []
        self._add_slab()
    
    def _add_slab(self):
        s = Slab(self.obj_size, self.slab_count)
        self.slabs_partial.append(s); return s
    
    def alloc(self):
        for s in self.slabs_partial:
            idx = s.alloc()
            if idx is not None:
                if s.full:
                    self.slabs_partial.remove(s); self.slabs_full.append(s)
                return (id(s), idx)
        if self.slabs_empty:
            s = self.slabs_empty.pop(); self.slabs_partial.append(s)
        else:
            s = self._add_slab()
        return (id(s), s.alloc())
    
    def free(self, handle):
        sid, idx = handle
        for slist in [self.slabs_full, self.slabs_partial]:
            for s in slist:
                if id(s) == sid:
                    was_full = s.full; s.free(idx)
                    if was_full:
                        self.slabs_full.remove(s); self.slabs_partial.append(s)
                    if s.empty:
                        self.slabs_partial.remove(s); self.slabs_empty.append(s)
                    return True
        return False
    
    def stats(self):
        return {"name": self.name, "obj_size": self.obj_size,
                "partial": len(self.slabs_partial), "full": len(self.slabs_full),
                "empty": len(self.slabs_empty)}

class SlabAllocator:
    def __init__(self):
        self.caches = {}
    
    def create_cache(self, name, obj_size, slab_count=16):
        c = Cache(name, obj_size, slab_count); self.caches[name] = c; return c
    
    def report(self):
        return {name: c.stats() for name, c in self.caches.items()}

def main():
    sa = SlabAllocator()
    print("Slab allocator demo\n")
    inode = sa.create_cache("inode", 128, slab_count=8)
    dentry = sa.create_cache("dentry", 64, slab_count=8)
    handles = []
    for i in range(20):
        handles.append(inode.alloc())
    print(f"After 20 inode allocs: {json.dumps(inode.stats(), indent=2)}")
    for h in handles[:12]:
        inode.free(h)
    print(f"After freeing 12: {json.dumps(inode.stats(), indent=2)}")
    dh = [dentry.alloc() for _ in range(5)]
    print(f"\nAll caches: {json.dumps(sa.report(), indent=2)}")

if __name__ == "__main__":
    main()
