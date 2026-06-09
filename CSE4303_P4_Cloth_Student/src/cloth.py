import numpy as np

class Cloth:
    def __init__(self, nx, ny, dx=0.02, gravity=(0,-9.8,0)):
        self.nx, self.ny = nx, ny
        X, Y = np.meshgrid(np.arange(nx), np.arange(ny))
        self.pos = np.stack([X*dx, -Y*dx, np.zeros_like(X)], axis=-1).astype(np.float32)
        self.prev = self.pos.copy()
        self.acc = np.zeros_like(self.pos)
        self.gravity = np.array(gravity, np.float32)
        self.pins = [(0,0), (nx-1,0)]
        # Capture pin target positions BEFORE any simulation steps
        self._pin_targets = {p: self.pos[p[1], p[0]].copy() for p in self.pins}
        # neighbor offsets
        self.struct = [(1,0),(0,1),(-1,0),(0,-1)]
        self.shear  = [(1,1),(-1,1),(1,-1),(-1,-1)]
        self.bend   = [(2,0),(0,2),(-2,0),(0,-2)]
        self.k = 5000.0

    def step(self, dt):
        """Integrate one time step using Verlet; accumulate forces; enforce constraints."""
        # Gravity is the only external force
        self.acc[...] = self.gravity

        # Verlet integration with light damping
        damping = 0.01
        velocity = (self.pos - self.prev) * (1.0 - damping)
        new_pos = self.pos + velocity + self.acc * (dt * dt)
        self.prev = self.pos.copy()
        self.pos = new_pos

        # Satisfy constraints iteratively (Jakobsen-style relaxation)
        for _ in range(8):
            self._springs(self.struct, 1.0)           # structural
            self._springs(self.shear,  np.sqrt(2.0))  # shear (diagonals)
            self._springs(self.bend,   2.0)           # bend (two apart)
            self._collide_plane(np.array([0.0, 1.0, 0.0], np.float32), -0.6)
            self._collide_sphere(np.array([(self.nx - 1) * 0.02 * 0.5, -0.3, 0.08], np.float32), 0.12)
            self._pin()

    def _springs(self, deltas, scale):
        """Distance constraints between each node and its neighbors in `deltas`."""
        dx = 0.02
        rest = dx * scale
        ny, nx = self.ny, self.nx
        for ox, oy in deltas:
            x0s = max(0, -ox); x1s = nx - max(0, ox)
            y0s = max(0, -oy); y1s = ny - max(0, oy)
            x0d = max(0,  ox); x1d = nx - max(0, -ox)
            y0d = max(0,  oy); y1d = ny - max(0, -oy)

            a = self.pos[y0s:y1s, x0s:x1s]
            b = self.pos[y0d:y1d, x0d:x1d]

            diff = b - a
            dist = np.linalg.norm(diff, axis=-1, keepdims=True)
            dist_safe = np.where(dist < 1e-8, 1e-8, dist)
            offset = diff * ((dist - rest) / dist_safe * 0.5)

            self.pos[y0s:y1s, x0s:x1s] = a + offset
            self.pos[y0d:y1d, x0d:x1d] = b - offset

    def _pin(self):
        """Keep pinned nodes fixed at their initial positions."""
        for (ix, iy) in self.pins:
            self.pos[iy, ix] = self._pin_targets[(ix, iy)]
            self.prev[iy, ix] = self._pin_targets[(ix, iy)]

    def _collide_plane(self, n, h):
        """Project points that crossed the plane n . p = h back onto it."""
        n = np.asarray(n, dtype=np.float32)
        d = np.einsum('ijk,k->ij', self.pos, n) - h
        mask = d < 0.0
        if np.any(mask):
            self.pos[mask] -= n * d[mask][:, None]

    def _collide_sphere(self, c, r):
        """Push any particle inside the sphere back onto its surface."""
        c = np.asarray(c, dtype=np.float32)
        diff = self.pos - c
        dist = np.linalg.norm(diff, axis=-1)
        mask = dist < r
        if np.any(mask):
            safe = np.where(dist < 1e-8, 1e-8, dist)
            direction = diff / safe[..., None]
            self.pos[mask] = c + direction[mask] * r