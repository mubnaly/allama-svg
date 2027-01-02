# -*- coding: utf-8 -*-
"""الدفعة التانية (رياضيات)."""
import math
from contract import ACC, INK


def angle_acute(c):
    c.line(120, 380, 400, 380); c.line(120, 380, 350, 170)
    c.arc(120, 380, 90, -math.pi * 0.25, 0, ACC["orange"])


def protractor(c):
    c.arc(256, 340, 170, math.pi, 2 * math.pi)
    c.line(86, 340, 426, 340)
    for i in range(-3, 4):
        a = -math.pi / 2 + i * math.pi / 8
        c.line(256 + 146 * math.cos(a), 340 + 146 * math.sin(a),
               256 + 170 * math.cos(a), 340 + 170 * math.sin(a), ACC["blue"])


def ruler(c):
    c.poly([(90, 210), (422, 210), (422, 300), (90, 300)], closed=True)
    for i in range(7):
        x = 120 + i * 50
        c.line(x, 210, x, 250 if i % 2 else 270, ACC["blue"])


def compass_draw(c):
    c.line(256, 120, 186, 360); c.line(256, 120, 326, 360)
    c.circle(256, 108, 18)
    c.line(186, 360, 176, 400); c.line(326, 360, 336, 400)
    c.arc(256, 400, 76, math.pi, 2 * math.pi, ACC["orange"])


def calculator(c):
    c.poly([(150, 100), (362, 100), (362, 412), (150, 412)], closed=True)
    c.poly([(178, 130), (334, 130), (334, 200), (178, 200)], closed=True)
    for r in range(3):
        for k in range(3):
            c.dot(198 + k * 60, 250 + r * 54, 12, ACC["blue"])


def fraction(c):
    c.poly([(110, 190), (402, 190), (402, 322), (110, 322)], closed=True)
    c.line(207, 190, 207, 322); c.line(305, 190, 305, 322)
    for i in range(4):
        c.line(122 + i * 24, 322, 134 + i * 24, 190, ACC["orange"])


def venn(c):
    c.circle(196, 256, 116); c.circle(316, 256, 116)
    c.dot(256, 256, 10, ACC["orange"])


def matrix(c):
    c.line(150, 130, 120, 130); c.line(120, 130, 120, 382); c.line(120, 382, 150, 382)
    c.line(362, 130, 392, 130); c.line(392, 130, 392, 382); c.line(392, 382, 362, 382)
    for r in range(3):
        for k in range(2):
            c.dot(196 + k * 90, 176 + r * 78, 11, ACC["blue"])


def sigma(c):
    c.poly([(330, 140), (190, 140), (276, 256), (190, 372), (330, 372)], smooth=False)


def square_shape(c):
    c.poly([(140, 140), (372, 140), (372, 372), (140, 372)], closed=True)
    c.line(140, 140, 372, 372, ACC["blue"])


def parallelogram(c):
    c.poly([(120, 372), (300, 372), (392, 160), (212, 160)], closed=True)
    c.line(120, 372, 212, 160, ACC["orange"])


def trapezoid(c):
    c.poly([(110, 372), (402, 372), (330, 160), (182, 160)], closed=True)
    c.line(256, 160, 256, 372, ACC["blue"])


def pentagon(c):
    c.regular(256, 256, 150, 5, rot=-math.pi / 2)
    c.line(256, 256, 256, 106, ACC["blue"])


def hexagon(c):
    c.regular(256, 256, 150, 6, rot=0)
    c.line(256, 256, 406, 256, ACC["orange"])


def cone(c):
    c.poly([(256, 110), (150, 340), (362, 340)], closed=True)
    c.ellipse(256, 340, 106, 34, 0)
    c.line(256, 110, 256, 340, ACC["blue"])


def pyramid(c):
    c.poly([(256, 100), (120, 320), (392, 320)], closed=True)
    c.line(256, 100, 256, 372, ACC["blue"])
    c.line(256, 372, 392, 320, ACC["blue"])


def sine_wave(c):
    c.arrow(96, 280, 96, 100, ACC["blue"])
    c.arrow(96, 280, 430, 280, ACC["blue"])
    pts = [(110 + 320 * i / 48, 280 - 110 * math.sin(2 * math.pi * i / 24)) for i in range(49)]
    c.stroke(pts, ACC["orange"], amp=0.3)


def scatter(c):
    c.arrow(96, 400, 96, 110, ACC["blue"])
    c.arrow(96, 400, 420, 400, ACC["blue"])
    for x, y in ((160, 340), (196, 300), (240, 322), (286, 240), (330, 262), (368, 190)):
        c.dot(x, y, 11, ACC["orange"])


def coordinate_point(c):
    c.arrow(96, 400, 96, 110, ACC["blue"])
    c.arrow(96, 400, 420, 400, ACC["blue"])
    c.line(300, 400, 300, 200, ACC["teal"]); c.line(96, 200, 300, 200, ACC["teal"])
    c.dot(300, 200, 13, ACC["orange"])


def triangle_area(c):
    c.poly([(120, 372), (400, 372), (256, 150)], closed=True)
    c.line(256, 150, 256, 372, ACC["blue"])
    c.poly([(256, 372), (256, 348), (280, 348), (280, 372)], ACC["blue"])


def histogram(c):
    c.line(110, 400, 420, 400); c.line(110, 400, 110, 140)
    for i, h in enumerate((120, 190, 250, 180, 90)):
        x = 130 + i * 56
        c.poly([(x, 400), (x, 400 - h), (x + 52, 400 - h), (x + 52, 400)], closed=True)
