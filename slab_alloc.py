#!/usr/bin/env python3
"""Slab Allocator — fixed-size object caching (Solaris/Linux kernel style)."""

class Slab:
    def __init__(self, obj_size, count):
        self.obj_size = obj_size; self.count = count
        self.memory = bytearray(obj_size * count)
        self.free_list = list(range(count)); self.used = 0
    def alloc(self):
        if not self.free_list: return None
        idx = self.free_list.pop(); self.used += 1; return idx * self.obj_size
    def free(self, offset):
        idx = offset // self.obj_size
        self.free_list.append(idx); self.used -= 1
    def is_full(self): return not self.free_list
    def is_empty(self): return self.used == 0

class SlabAllocator:
    def __init__(self, obj_size, slab_count=16):
        self.obj_size = obj_size; self.slab_count = slab_count
        self.slabs = [Slab(obj_size, slab_count)]
        self.alloc_map = {}
    def alloc(self):
        for slab in self.slabs:
            if not slab.is_full():
                offset = slab.alloc()
                self.alloc_map[id(slab), offset] = slab
                return (id(slab), offset)
        new_slab = Slab(self.obj_size, self.slab_count)
        self.slabs.append(new_slab)
        offset = new_slab.alloc()
        self.alloc_map[id(new_slab), offset] = new_slab
        return (id(new_slab), offset)
    def free(self, handle):
        slab = self.alloc_map.pop(handle, None)
        if slab: slab.free(handle[1])
    def stats(self):
        total = sum(s.count for s in self.slabs)
        used = sum(s.used for s in self.slabs)
        return {"slabs": len(self.slabs), "total_objects": total, "used": used, "free": total - used}

if __name__ == "__main__":
    sa = SlabAllocator(obj_size=64, slab_count=4)
    handles = [sa.alloc() for _ in range(6)]
    print(f"Allocated 6 objects: {sa.stats()}")
    sa.free(handles[0]); sa.free(handles[2])
    print(f"After 2 frees: {sa.stats()}")
