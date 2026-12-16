"""Draw the program's icon in the style of Apple's app icons: a blue rounded square (superellipse)
with a soft shadow, two sheets of paper (the Chinese draft behind, the English in front) and a pencil.

    python3 tools/make_icon.py

Writes web/favicon.ico (16-256 px, also the Windows shortcut icon) and web/icon.png (512 px).
Needs Pillow and numpy. Everything is drawn at 2048 px and scaled down, so edges stay smooth."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent.parent
S = 2048                     # drawing size
K = S / 1024                 # design units are on a 1024 grid (Apple's icon grid)


def u(v):                    # design units -> pixels
    return round(v * K)


def vgrad(w, h, top, bottom):
    t = np.linspace(0, 1, h)[:, None, None]
    a, b = np.array(top, float), np.array(bottom, float)
    arr = (a + (b - a) * t).repeat(w, axis=1)
    return Image.fromarray(arr.astype("uint8"), "RGBA" if len(top) == 4 else "RGB").convert("RGBA")


def superellipse(size, n=5.0):
    """Apple-like continuous corner: |x|^n + |y|^n <= 1."""
    y, x = np.mgrid[0:size, 0:size]
    c = (size - 1) / 2
    v = np.abs((x - c) / (size / 2)) ** n + np.abs((y - c) / (size / 2)) ** n
    return Image.fromarray(((v <= 1) * 255).astype("uint8"), "L")


def shadow(layer, blur, alpha, dx=0, dy=0):
    a = layer.getchannel("A").point(lambda p: p * alpha)
    sh = Image.new("RGBA", layer.size, (10, 25, 60, 0))
    sh.putalpha(a.filter(ImageFilter.GaussianBlur(blur)))
    out = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    out.paste(sh, (dx, dy), sh)
    return out


def rounded(w, h, r):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=255)
    return m


def sheet(w, h, fill_top, fill_bottom, lines=(), r=None):
    """A sheet of paper with text lines, drawn upright on its own layer."""
    r = r or u(38)
    img = vgrad(w, h, fill_top, fill_bottom)
    img.putalpha(rounded(w, h, r))
    d = ImageDraw.Draw(img)
    for x0, y0, length, thick, color in lines:
        d.rounded_rectangle([x0, y0, x0 + length, y0 + thick], radius=thick // 2, fill=color)
    return img


def place(canvas, layer, cx, cy, angle, shadows=()):
    """Rotate `layer` about its centre and put that centre at (cx, cy), with shadows under it."""
    rot = layer.rotate(angle, resample=Image.BICUBIC, expand=True)
    full = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    full.paste(rot, (round(cx - rot.width / 2), round(cy - rot.height / 2)), rot)
    for blur, alpha, dx, dy in shadows:
        canvas.alpha_composite(shadow(full, blur, alpha, dx, dy))
    canvas.alpha_composite(full)


def pencil():
    """A pencil lying along x, tip to the right."""
    L, T = u(486), u(74)
    img = Image.new("RGBA", (L, T), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    eraser, ferrule, body, cone = u(52), u(40), u(280), u(114)
    x = 0
    d.rounded_rectangle([x, 0, x + eraser + u(20), T - 1], radius=u(22), fill=(244, 140, 150, 255))
    x += eraser
    d.rectangle([x, 0, x + ferrule, T - 1], fill=(206, 211, 219, 255))
    for k in (1, 2):                                              # ridges on the metal band
        xx = x + ferrule * k // 3
        d.line([xx, 0, xx, T - 1], fill=(170, 176, 188, 255), width=u(5))
    x += ferrule
    bodyimg = vgrad(body, T, (255, 205, 86, 255), (238, 152, 34, 255))
    img.paste(bodyimg, (x, 0))
    d.rectangle([x, T // 3, x + body, T // 3 + u(8)], fill=(255, 226, 140, 255))   # facet highlight
    x += body
    d.polygon([(x, 0), (x + cone, T / 2 - u(4)), (x + cone, T / 2 + u(4)), (x, T - 1)], fill=(243, 214, 166, 255))
    tip = u(44)
    d.polygon([(x + cone - tip, T / 2 - u(13)), (x + cone, T / 2), (x + cone - tip, T / 2 + u(13))], fill=(62, 66, 78, 255))
    return img


def draw() -> Image.Image:
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # the body: blue superellipse on the 824-of-1024 grid, light from above
    size = u(824)
    body = vgrad(size, size, (96, 176, 255, 255), (28, 92, 214, 255))
    glow = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    ImageDraw.Draw(glow).ellipse([-size * 0.2, -size * 0.75, size * 1.2, size * 0.45], fill=(255, 255, 255, 46))
    body.alpha_composite(glow.filter(ImageFilter.GaussianBlur(u(40))))
    body.putalpha(superellipse(size))
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    layer.paste(body, (u(100), u(100)), body)
    canvas.alpha_composite(shadow(layer, u(22), 0.45, 0, u(12)))
    canvas.alpha_composite(layer)

    # the Chinese draft behind: frosted, tilted
    grey = (190, 205, 228, 255)
    back = sheet(u(400), u(510), (255, 255, 255, 150), (235, 243, 255, 120),
                 lines=[(u(54), u(80 + 62 * i), u(w), u(22), (255, 255, 255, 170))
                        for i, w in enumerate([200, 290, 260, 290, 210, 250])])
    place(canvas, back, u(452), u(478), 11, shadows=[(u(16), 0.18, 0, u(8))])

    # the English in front: white paper, one line marked in amber
    lines = [(u(56), u(84), u(190), u(28), (70, 82, 104, 255))]
    for i, w in enumerate([300, 280, 300, 240, 290, 170]):
        lines.append((u(56), u(156 + 58 * i), u(w), u(20), grey))
    lines.append((u(56), u(156 + 58 * 2), u(210), u(20), (246, 182, 60, 255)))
    front = sheet(u(412), u(530), (255, 255, 255, 255), (238, 243, 250, 255), lines=lines)
    place(canvas, front, u(540), u(520), -4, shadows=[(u(26), 0.32, 0, u(18)), (u(6), 0.12, 0, u(3))])

    # the pencil across the bottom right
    place(canvas, pencil(), u(702), u(684), 48, shadows=[(u(14), 0.35, u(4), u(14))])
    return canvas


def main() -> None:
    img = draw().resize((1024, 1024), Image.LANCZOS)
    web = HERE / "web"
    img.resize((512, 512), Image.LANCZOS).save(web / "icon.png")
    img.save(web / "favicon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("wrote", web / "favicon.ico", "and", web / "icon.png")


if __name__ == "__main__":
    main()
