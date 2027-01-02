# -*- coding: utf-8 -*-
"""الدفعة التانية من الرسومات (علوم)."""
import math
from contract import ACC, INK


def petri_dish(c):
    c.ellipse(256, 240, 150, 52, 0)
    c.arc(256, 240, 150, 0, math.pi, squash=1.0)
    c.line(106, 240, 106, 300); c.line(406, 240, 406, 300)
    c.arc(256, 300, 150, 0, math.pi)
    c.dot(210, 250, 9, ACC["teal"]); c.dot(268, 262, 7, ACC["teal"]); c.dot(316, 246, 8, ACC["teal"])


def pipette(c):
    c.poly([(226, 96), (286, 96), (286, 250), (262, 300), (250, 300), (226, 250)], closed=True)
    c.line(226, 130, 286, 130)
    c.line(240, 96, 240, 130); c.line(272, 96, 272, 130)
    c.line(256, 300, 256, 372, ACC["teal"])
    c.circle(256, 392, 20, ACC["teal"])


def graduated_cylinder(c):
    c.poly([(196, 120), (316, 120), (316, 392), (196, 392)], closed=True)
    c.ellipse(256, 392, 60, 18, 0)
    c.line(196, 120, 176, 104)
    for i, y in enumerate((200, 250, 300)):
        c.line(316, y, 288, y, ACC["blue"])
    c.line(196, 330, 316, 330, ACC["teal"])


def funnel(c):
    c.poly([(120, 130), (392, 130), (280, 300), (232, 300)], closed=True)
    c.line(232, 300, 232, 380); c.line(280, 300, 280, 380)
    c.line(120, 130, 392, 130)
    c.line(232, 340, 280, 340, ACC["teal"])


def balance(c):
    c.line(256, 120, 256, 380)
    c.line(140, 380, 372, 380)
    c.line(110, 176, 402, 176)
    c.arc(150, 176, 44, 0, math.pi, ACC["orange"])
    c.line(106, 176, 106, 176)
    c.arc(362, 176, 44, 0, math.pi, ACC["blue"])
    c.dot(256, 120, 10)


def spring(c):
    pts = [(256, 120)]
    for i in range(9):
        y = 140 + i * 26
        pts.append((256 + (44 if i % 2 == 0 else -44), y))
    pts.append((256, 372))
    c.stroke(pts, INK, amp=0.6)
    c.line(206, 104, 306, 104); c.line(206, 388, 306, 388)


def pulley(c):
    c.circle(256, 170, 72)
    c.dot(256, 170, 9)
    c.line(256, 98, 256, 64); c.line(196, 64, 316, 64)
    c.line(184, 170, 184, 330); c.line(328, 170, 328, 300)
    c.poly([(300, 300), (356, 300), (356, 356), (300, 356)], closed=True, color=ACC["orange"])

def lever(c):
    c.poly([(96, 320), (416, 240)], smooth=False)
    c.poly([(236, 320), (276, 320), (256, 388)], closed=True)
    c.line(236, 320, 276, 320)
    c.poly([(120, 280), (160, 280), (160, 316), (120, 316)], closed=True, color=ACC["blue"])
    c.dot(400, 248, 14, ACC["orange"])


def inclined_plane(c):
    c.poly([(110, 380), (400, 380), (400, 180)], closed=True)
    c.poly([(196, 268), (240, 268), (240, 312), (196, 312)], closed=True, color=ACC["blue"])
    c.line(110, 380, 400, 380)
    c.arc(400, 380, 60, math.pi, math.pi * 1.25, ACC["orange"])


def pendulum(c):
    c.line(120, 120, 392, 120)
    c.line(256, 120, 176, 340)
    c.circle(176, 358, 26, ACC["orange"])
    c.arc(256, 120, 140, math.pi * 0.78, math.pi * 0.5, ACC["blue"])


def circuit(c):
    c.poly([(140, 180), (372, 180), (372, 372), (140, 372)], closed=True, smooth=False)
    c.line(196, 160, 196, 200); c.line(196, 160, 232, 160)
    c.circle(300, 276, 40, ACC["gold"])
    c.line(284, 260, 316, 292, ACC["gold"]); c.line(316, 260, 284, 292, ACC["gold"])


def resistor(c):
    c.line(96, 256, 176, 256); c.line(336, 256, 416, 256)
    c.poly([(176, 216), (216, 216), (232, 296), (256, 216), (280, 296), (296, 216), (336, 216),
            (336, 296), (176, 296)], closed=True, smooth=False)


def compass_magnetic(c):
    c.circle(256, 256, 150)
    c.poly([(256, 120), (296, 256), (256, 392), (216, 256)], closed=True)
    c.line(216, 256, 296, 256)
    c.dot(256, 256, 7, ACC["orange"])
    for a in (0, 0.5, 1.0, 1.5):
        c.line(256 + 130 * math.cos(a * math.pi), 256 + 130 * math.sin(a * math.pi),
               256 + 150 * math.cos(a * math.pi), 256 + 150 * math.sin(a * math.pi), ACC["blue"])


def lens_convex(c):
    c.quad((256, 110), (256, 402), (150, 256))
    c.quad((256, 110), (256, 402), (362, 256))
    c.line(60, 256, 196, 256); c.line(316, 256, 452, 256)
    c.dot(256, 256, 7, ACC["orange"])


def eye(c):
    c.quad((96, 256), (416, 256), (256, 130))
    c.quad((96, 256), (416, 256), (256, 382))
    c.circle(256, 256, 56, ACC["blue"])
    c.circle(256, 256, 20, INK)


def brain(c):
    c.ellipse(256, 240, 138, 104, 0)
    c.line(256, 140, 256, 344, ACC["orange"])
    c.quad((198, 172), (198, 292), (152, 232), ACC["orange"])
    c.quad((314, 172), (314, 292), (360, 232), ACC["orange"])
    c.line(256, 344, 256, 386)

def lungs(c):
    c.line(256, 110, 256, 214)
    c.line(256, 214, 206, 258); c.line(256, 214, 306, 258)
    c.ellipse(188, 320, 66, 92, 0.12)
    c.ellipse(324, 320, 66, 92, -0.12)

def bone(c):
    c.line(160, 356, 352, 164)
    c.circle(150, 350, 34); c.circle(176, 372, 34)
    c.circle(362, 170, 34); c.circle(336, 148, 34)


def virus(c):
    c.circle(256, 256, 96)
    c.circle(256, 256, 34, ACC["orange"])
    for i in range(4):
        a = 2 * math.pi * i / 4 + 0.3
        c.line(256 + 96 * math.cos(a), 256 + 96 * math.sin(a),
               256 + 140 * math.cos(a), 256 + 140 * math.sin(a), ACC["orange"])
        c.dot(256 + 146 * math.cos(a), 256 + 146 * math.sin(a), 9, ACC["orange"])

def flower(c):
    c.line(256, 320, 256, 430)
    for i in range(6):
        a = 2 * math.pi * i / 6
        c.ellipse(256 + 56 * math.cos(a), 236 + 56 * math.sin(a), 34, 24, a, ACC["orange"])
    c.circle(256, 236, 24)
    c.quad((256, 340), (330, 300), (300, 356), ACC["teal"])

def tree(c):
    c.line(256, 330, 256, 430)
    c.line(256, 380, 196, 340, ACC["teal"]); c.line(256, 396, 316, 356, ACC["teal"])
    c.circle(256, 220, 106, ACC["teal"])
    c.arc(256, 430, 40, 0, math.pi, ACC["gold"])


def cloud_rain(c):
    c.quad((130, 230), (250, 230), (186, 140))
    c.quad((250, 230), (382, 230), (318, 140))
    c.line(250, 140, 250, 110)
    for x in (180, 250, 320):
        c.line(x, 250, x - 16, 320, ACC["blue"])
    c.line(110, 400, 402, 400)


def moon_phases(c):
    c.circle(140, 240, 80)
    c.arc(140, 240, 80, -math.pi / 2, math.pi / 2, ACC["blue"])
    c.circle(300, 240, 80, ACC["gold"])
    c.arc(300, 240, 80, math.pi / 2, math.pi * 1.5, INK)
    c.circle(430, 240, 46, ACC["gold"])
