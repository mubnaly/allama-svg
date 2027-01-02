# -*- coding: utf-8 -*-
"""الدفعة التانية (عام)."""
import math
from contract import ACC, INK


def chalkboard(c):
    c.poly([(80, 110), (432, 110), (432, 340), (80, 340)], closed=True)
    c.poly([(104, 134), (408, 134), (408, 316), (104, 316)], closed=True)
    c.line(150, 356, 150, 400); c.line(362, 356, 362, 400)
    c.line(110, 356, 402, 356, ACC["gold"])
    c.line(160, 200, 300, 200, ACC["gold"]); c.line(160, 250, 260, 250, ACC["gold"])


def backpack(c):
    c.quad((176, 384), (176, 240), (182, 186))
    c.quad((176, 240), (256, 172), (208, 178))
    c.quad((256, 172), (336, 240), (324, 178))
    c.quad((336, 240), (336, 384), (330, 186))
    c.line(176, 384, 336, 384)
    c.poly([(214, 384), (214, 308), (298, 308), (298, 384)], closed=True, color=ACC["orange"])
    c.arc(256, 172, 28, math.pi, 2 * math.pi, ACC["blue"])

def desk(c):
    c.line(90, 240, 422, 240)
    c.line(120, 240, 120, 400); c.line(392, 240, 392, 400)
    c.poly([(180, 240), (270, 240), (270, 200), (180, 200)], closed=True, color=ACC["blue"])
    c.line(300, 200, 340, 200, ACC["gold"])


def desk_lamp(c):
    c.line(160, 400, 348, 400)
    c.line(206, 400, 240, 296); c.line(240, 296, 318, 244)
    c.poly([(298, 200), (362, 246), (302, 272)], closed=True, color=ACC["gold"])
    c.line(292, 292, 268, 320, ACC["orange"]); c.line(322, 306, 310, 340, ACC["orange"])

def bell(c):
    c.arc(256, 250, 110, math.pi, 2 * math.pi)
    c.line(146, 250, 146, 300); c.line(366, 250, 366, 300)
    c.line(146, 300, 366, 300)
    c.circle(256, 330, 22, ACC["orange"])
    c.line(256, 140, 256, 110)


def trophy(c):
    c.poly([(176, 120), (336, 120), (316, 260), (196, 260)], closed=True)
    c.arc(176, 170, 46, -math.pi / 2, math.pi / 2, ACC["gold"])
    c.arc(336, 170, 46, math.pi / 2, math.pi * 1.5, ACC["gold"])
    c.line(256, 260, 256, 330)
    c.poly([(196, 330), (316, 330), (316, 372), (196, 372)], closed=True)
    c.line(176, 396, 336, 396)


def medal(c):
    c.circle(256, 300, 96)
    c.circle(256, 300, 62, ACC["orange"])
    c.poly([(200, 130), (312, 130), (280, 226), (232, 226)], closed=True, color=ACC["blue"])
    c.dot(256, 300, 12, ACC["orange"])


def certificate(c):
    c.poly([(100, 130), (412, 130), (412, 340), (100, 340)], closed=True)
    c.line(140, 190, 340, 190, ACC["blue"]); c.line(140, 240, 300, 240, ACC["blue"])
    c.circle(330, 300, 30, ACC["gold"])
    c.line(310, 322, 300, 396, ACC["gold"]); c.line(350, 322, 360, 396, ACC["gold"])


def folder(c):
    c.poly([(100, 160), (210, 160), (240, 200), (412, 200), (412, 380), (100, 380)], closed=True)
    c.line(100, 200, 412, 200, ACC["blue"])


def envelope(c):
    c.poly([(90, 170), (422, 170), (422, 350), (90, 350)], closed=True)
    c.line(90, 170, 256, 290, ACC["blue"]); c.line(422, 170, 256, 290, ACC["blue"])


def speech_bubble(c):
    c.quad((110, 150), (402, 150), (256, 100))
    c.quad((402, 150), (402, 330), (410, 240))
    c.quad((402, 330), (110, 330), (256, 400))
    c.quad((110, 330), (110, 150), (100, 240))
    c.poly([(180, 330), (170, 400), (240, 340)], closed=True)


def checkmark(c):
    c.poly([(120, 260), (216, 356), (392, 156)], smooth=False)


def cross_mark(c):
    c.line(150, 150, 362, 362, ACC["orange"]); c.line(362, 150, 150, 362, ACC["orange"])


def star(c):
    pts = []
    for i in range(10):
        r = 150 if i % 2 == 0 else 62
        a = -math.pi / 2 + i * math.pi / 5
        pts.append((256 + r * math.cos(a), 256 + r * math.sin(a)))
    c.poly(pts, closed=True, color=ACC["gold"])


def hourglass(c):
    c.poly([(160, 110), (352, 110), (160, 396), (352, 396)], closed=True)
    c.line(150, 110, 362, 110); c.line(150, 396, 362, 396)
    c.poly([(196, 356), (316, 356), (256, 286)], closed=True, color=ACC["orange"])


def sun(c):
    c.circle(256, 256, 92, ACC["gold"])
    for i in range(8):
        a = 2 * math.pi * i / 8
        c.line(256 + 116 * math.cos(a), 256 + 116 * math.sin(a),
               256 + 156 * math.cos(a), 256 + 156 * math.sin(a), ACC["orange"])


def arrow_cycle(c):
    c.arc(256, 256, 122, 0.45, 2.85)
    c.poly([(256 + 122 * math.cos(2.85), 256 + 122 * math.sin(2.85) - 6),
            (256 + 168 * math.cos(2.72), 256 + 168 * math.sin(2.72)),
            (256 + 150 * math.cos(3.12), 256 + 150 * math.sin(3.12))], closed=True)
    c.arc(256, 256, 122, 3.59, 5.99)
    c.poly([(256 + 122 * math.cos(5.99), 256 + 122 * math.sin(5.99) + 6),
            (256 + 168 * math.cos(5.86), 256 + 168 * math.sin(5.86)),
            (256 + 150 * math.cos(6.26), 256 + 150 * math.sin(6.26))], closed=True)
