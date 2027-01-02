# -*- coding: utf-8 -*-
"""عقد الستايل v1 — الأرقام في مكان واحد، وكل حاجة بتتحقق منها هنا."""

CONTRACT = {
    "size": 512,
    "stroke": 7,                 # 7/512 = 1.37% من العرض
    "cap": "round",
    "join": "round",
    "ink": "#1F2937",
    "accents": ["#E4572E", "#2E7D6B", "#3B6FB6", "#C9A227"],
    "max_paths": 12,
    "max_colors": 3,             # حبر + 2 أكسنت
    "min_feature": 12,           # أصغر تفصيلة على 512
    "wobble": 1.4,
}
FORBIDDEN = ("text", "tspan", "image", "filter", "linearGradient",
             "radialGradient", "pattern", "mask", "use", "foreignObject")
INK = CONTRACT["ink"]
ACC = dict(orange=CONTRACT["accents"][0], teal=CONTRACT["accents"][1],
           blue=CONTRACT["accents"][2], gold=CONTRACT["accents"][3])
