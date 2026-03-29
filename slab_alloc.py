#!/usr/bin/env python3
"""Slab allocator — kernel-style object caching."""
import sys

class Slab:
    def __init__(self, obj_size, count=32):
        self.obj_size = obj_size; self.count = count
        self.objects = [None] * count; self.free_list = list(range(count))
        self.used = 0
    def alloc(self):
        if not self.free_list: return None
        idx = self.free_list.pop(); self.objects[idx] = True; self.used += 1
        return idx
    def free(self, idx):
        if 0 <= idx < self.count and self.objects[idx]:
            self.objects[idx] = None; self.free_list.append(idx); self.used -= 1
    @property
    def full(self): return not self.free_list
    @property
    def empty(self): return self.used == 0

class SlabCache:
    def __init__(self, name, obj_size, slab_count=32):
        self.name = name; self.obj_size = obj_size; self.slab_count = slab_count
        self.partial = []; self.full = []; self.empty_slabs = []
        self.stats = {"allocs": 0, "frees": 0, "slabs_created": 0}
    def alloc(self):
        self.stats["allocs"] += 1
        for slab in self.partial:
            idx = slab.alloc()
            if idx is not None:
                if slab.full: self.partial.remove(slab); self.full.append(slab)
                return (id(slab), idx)
        if self.empty_slabs:
            slab = self.empty_slabs.pop()
        else:
            slab = Slab(self.obj_size, self.slab_count); self.stats["slabs_created"] += 1
        idx = slab.alloc(); self.partial.append(slab)
        if slab.full: self.partial.remove(slab); self.full.append(slab)
        return (id(slab), idx)
    def free(self, handle):
        self.stats["frees"] += 1
        slab_id, idx = handle
        for lst in [self.full, self.partial]:
            for slab in lst:
                if id(slab) == slab_id:
                    was_full = slab.full; slab.free(idx)
                    if was_full: self.full.remove(slab); self.partial.append(slab)
                    if slab.empty: self.partial.remove(slab); self.empty_slabs.append(slab)
                    return
    def show(self):
        print(f"  {self.name}: partial={len(self.partial)}, full={len(self.full)}, "
              f"empty={len(self.empty_slabs)}, {self.stats}")

if __name__ == "__main__":
    cache = SlabCache("task_struct", 256, slab_count=16)
    handles = []
    for i in range(50): handles.append(cache.alloc())
    print("After 50 allocs:"); cache.show()
    for h in handles[:30]: cache.free(h)
    print("After freeing 30:"); cache.show()
    for i in range(20): handles.append(cache.alloc())
    print("After 20 more allocs:"); cache.show()
