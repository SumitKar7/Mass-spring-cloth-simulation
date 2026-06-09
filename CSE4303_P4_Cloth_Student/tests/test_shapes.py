import pytest
from cloth import Cloth

def test_shapes():
    c = Cloth(8, 6)
    assert c.pos.shape == (6, 8, 3)

def test_step_runs():
    c = Cloth(8, 6)
    c.step(0.016)
    assert c.pos.shape == (6, 8, 3)

def test_pins_stay_fixed():
    c = Cloth(8, 6)
    top_left_before = c.pos[0, 0].copy()
    top_right_before = c.pos[0, -1].copy()
    for _ in range(20):
        c.step(0.016)
    assert (c.pos[0, 0] == top_left_before).all()
    assert (c.pos[0, -1] == top_right_before).all()