import numpy as np
from PIL import Image, ImageDraw

def render_points(P, W=256, H=256):
    """Render cloth mass points and mesh lines to an image frame."""
    x = P[..., 0]
    y = P[..., 1]

    # Normalize world coordinates to pixel coordinates
    xs = ((x - x.min()) / (x.max() - x.min() + 1e-8) * (W - 1)).astype(int)
    ys = ((y - y.min()) / (y.max() - y.min() + 1e-8) * (H - 1)).astype(int)
    # Flip Y so up in the world is up in the image
    ys = (H - 1) - ys

    img = Image.new('RGB', (W, H), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    ny, nx = P.shape[0], P.shape[1]

    # Draw horizontal mesh lines
    for j in range(ny):
        for i in range(nx - 1):
            draw.line([(xs[j, i], ys[j, i]), (xs[j, i + 1], ys[j, i + 1])],
                      fill=(60, 90, 160), width=1)

    # Draw vertical mesh lines
    for j in range(ny - 1):
        for i in range(nx):
            draw.line([(xs[j, i], ys[j, i]), (xs[j + 1, i], ys[j + 1, i])],
                      fill=(60, 90, 160), width=1)

    # Draw mass points on top
    arr = np.array(img)
    arr[ys, xs] = (0, 0, 0)

    return arr