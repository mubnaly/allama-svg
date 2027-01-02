# -*- coding: utf-8 -*-
"""مشهد تجربة: شخصية مستوى ١.٥ + رسمة، بمقاسات الفيديو ١٩٢٠×١٠٨٠."""
import os, sys, re

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "app"))
import resvg_py
from PIL import Image

DATA = os.path.join(HERE, "..", "data", "svg")
W, H = 1920, 1080
BG = "#222E33"


def inner(path):
    """جسم الـsvg الداخلي (بدون الغلاف) + محتوى الـstyle."""
    t = open(path, encoding="utf-8").read()
    style = "".join(re.findall(r"<style[^>]*>.*?</style>", t, re.S))
    style = style.replace("<style", '<style type="text/css"')
    body = t.split(">", 1)[1].rsplit("</svg>", 1)[0]
    body = re.sub(r"<style[^>]*>.*?</style>", "", body, flags=re.S)
    defs = "".join(re.findall(r"<defs>.*?</defs>", body, re.S))
    body = re.sub(r"<defs>.*?</defs>", "", body, flags=re.S)
    return style, defs, body


def place(path, x, y, w, h):
    style, defs, body = inner(path)
    return ('<svg x="%d" y="%d" width="%d" height="%d" viewBox="0 0 512 512" '
            'preserveAspectRatio="xMidYMax meet">%s%s%s</svg>'
            % (x, y, w, h, style, defs, body))


def build(char, drawing, out_png):
    parts = [place(os.path.join(DATA, char + ".svg"), 240, 210, 700, 700),
             place(os.path.join(DATA, drawing + ".svg"), 900, 380, 500, 500)]
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" '
           'width="%d" height="%d"><rect width="%d" height="%d" fill="%s"/>%s</svg>'
           % (W, H, W, H, W, H, BG, "".join(parts)))
    svg = re.sub(r"var\(--chalk,\s*#[0-9A-Fa-f]{3,6}\)", "#F6F2E7", svg)
    svg = re.sub(r"var\(--[a-z0-9]+,\s*(#[0-9A-Fa-f]{3,6})\)", r"\1", svg)
    tmp = "/tmp/_scene.svg"
    open(tmp, "w", encoding="utf-8").write(svg)
    b = resvg_py.svg_to_bytes(svg_path=tmp, width=W, height=H)
    im = Image.open(__import__("io").BytesIO(bytes(b))).convert("RGB")
    im.resize((1280, 720), Image.LANCZOS).save(out_png)
    return out_png


if __name__ == "__main__":
    print(build("person-pointing-l15", "axes", "/downloads/scene-l15.png"))
