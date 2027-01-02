# -*- coding: utf-8 -*-
"""الرسومات — كل واحدة دالة بتاخد Canvas وترسم بالعقد."""
import math
from contract import ACC, INK
from prim import Canvas


def flask(c):
    c.line(214, 96, 214, 196); c.line(298, 96, 298, 196)
    c.line(214, 96, 298, 96)
    c.poly([(214, 196), (152, 372), (360, 372), (298, 196)], smooth=True)
    c.arc(256, 372, 104, 0, math.pi)
    c.line(186, 306, 326, 306, ACC["teal"])
    c.circle(228, 344, 11, ACC["teal"]); c.circle(284, 330, 7, ACC["teal"])


def test_tube(c):
    c.line(216, 96, 216, 330); c.line(296, 96, 296, 330)
    c.arc(256, 330, 40, 0, math.pi)
    c.line(204, 96, 308, 96)
    c.line(216, 268, 296, 268, ACC["teal"])
    c.circle(240, 300, 8, ACC["teal"])


def beaker(c):
    c.poly([(170, 116), (342, 116), (322, 400), (190, 400)], closed=True)
    c.line(170, 116, 138, 98)
    c.line(190, 300, 322, 300, ACC["teal"])
    c.line(342, 176, 318, 176); c.line(340, 236, 316, 236)

def bunsen(c):
    c.line(150, 400, 362, 400)
    c.poly([(200, 400), (206, 340), (306, 340), (312, 400)], smooth=True)
    c.line(232, 340, 232, 220); c.line(280, 340, 280, 220)
    c.line(226, 220, 286, 220)
    c.quad((256, 196), (256, 96), (206, 150), ACC["orange"])
    c.quad((256, 196), (256, 130), (300, 168), ACC["orange"])


def atom(c):
    c.circle(256, 256, 18, ACC["orange"])
    c.ellipse(256, 256, 152, 58, 0); c.ellipse(256, 256, 152, 58, math.pi / 3)
    c.ellipse(256, 256, 152, 58, -math.pi / 3)
    c.dot(408, 256, 8, ACC["orange"]); c.dot(180, 130, 8, ACC["orange"])


def water(c):
    c.circle(256, 306, 60); c.circle(158, 178, 33, ACC["blue"]); c.circle(354, 178, 33, ACC["blue"])
    c.line(194, 208, 224, 254); c.line(318, 208, 288, 254)


def dna(c):
    for k in range(2):
        pts = [(150 + 212 * i / 40, 256 + (76 if k else -76) * math.sin(2 * math.pi * i / 40 * 2.0))
               for i in range(41)]
        c.stroke(pts, INK, amp=0.4)
    for i in range(1, 7):
        t = i / 7.0
        x = 150 + 212 * t
        y = 76 * math.sin(2 * math.pi * t * 2.0)
        c.line(x, 256 - y, x, 256 + y, ACC["teal"])

def cell(c):
    c.circle(256, 258, 150)
    c.circle(228, 240, 46, ACC["blue"])
    c.ellipse(330, 320, 30, 18, 0.4, ACC["orange"])
    c.ellipse(196, 340, 24, 15, -0.5, ACC["blue"])
    c.dot(236, 232, 7, ACC["blue"])


def microscope(c):
    c.line(140, 404, 390, 404)
    c.line(200, 404, 200, 240)
    c.quad((200, 240), (330, 240), (268, 188))
    c.line(300, 240, 300, 150); c.line(340, 240, 340, 150)
    c.line(288, 150, 352, 150)
    c.poly([(302, 240), (338, 240), (332, 278), (308, 278)], closed=True)
    c.line(250, 312, 400, 312)
    c.circle(325, 362, 20, ACC["blue"])

def magnet(c):
    c.arc(256, 262, 106, math.pi, 2 * math.pi)
    c.line(150, 262, 150, 366); c.line(362, 262, 362, 366)
    c.line(150, 366, 150, 396, ACC["orange"]); c.line(362, 366, 362, 396, ACC["orange"])
    c.quad((176, 404), (336, 404), (256, 468), ACC["blue"])
    c.quad((206, 404), (306, 404), (256, 444), ACC["blue"])


def battery(c):
    c.poly([(160, 180), (352, 180), (352, 332), (160, 332)], closed=True)
    c.line(196, 180, 196, 140); c.line(196, 140, 232, 140)
    c.line(150, 220, 150, 292); c.line(172, 220, 172, 292)
    c.line(320, 236, 320, 276, ACC["orange"])
    c.line(300, 256, 340, 256, ACC["orange"])


def prism(c):
    c.poly([(170, 384), (342, 384), (256, 192)], closed=True)
    c.line(70, 300, 202, 310)
    c.line(311, 316, 450, 268, ACC["orange"])
    c.line(311, 316, 450, 364, ACC["blue"])

def wave(c):
    c.wave(80, 432, 276, 88, 2.0)
    c.line(80, 276, 432, 276, ACC["teal"])
    c.line(100, 232, 100, 320, ACC["blue"])
    c.line(276, 232, 276, 320, ACC["blue"])
    c.arrow(100, 200, 276, 200, ACC["blue"])


def leaf(c):
    c.quad((140, 386), (376, 168), (168, 196))
    c.quad((376, 168), (140, 386), (352, 372))
    c.line(140, 386, 376, 168)
    c.line(232, 320, 292, 330, ACC["teal"]); c.line(276, 262, 330, 268, ACC["teal"])
    c.line(316, 212, 356, 210, ACC["teal"]); c.line(376, 168, 402, 144, ACC["teal"])


def plant_root(c):
    c.line(256, 118, 256, 300)
    c.quad((256, 206), (140, 152), (162, 112))
    c.quad((140, 152), (256, 206), (198, 196))
    c.quad((256, 240), (372, 186), (352, 146))
    c.quad((372, 186), (256, 240), (330, 232))
    c.line(256, 300, 196, 374); c.line(256, 300, 318, 368); c.line(256, 300, 256, 392)
    c.line(80, 300, 432, 300, ACC["gold"])

def water_cycle(c):
    c.quad((142, 182), (250, 182), (196, 104))
    c.quad((250, 182), (368, 182), (312, 104))
    c.line(250, 104, 250, 66)
    c.line(196, 214, 178, 272, ACC["blue"])
    c.line(250, 214, 232, 272, ACC["blue"])
    c.line(304, 214, 286, 272, ACC["blue"])
    c.line(80, 372, 432, 372)
    c.arrow(120, 336, 120, 258, ACC["orange"])

def solar_system(c):
    c.circle(168, 256, 62, ACC["orange"])
    for i in range(8):
        a = 2 * math.pi * i / 8 + 0.2
        c.line(168 + 78 * math.cos(a), 256 + 78 * math.sin(a),
               168 + 104 * math.cos(a), 256 + 104 * math.sin(a), ACC["orange"])
    c.ellipse(276, 256, 172, 84, 0)
    c.circle(410, 200, 24, ACC["blue"])

def heart(c):
    c.quad((256, 172), (146, 244), (150, 128))
    c.quad((256, 172), (366, 244), (362, 128))
    c.quad((146, 244), (256, 396), (158, 350))
    c.quad((366, 244), (256, 396), (354, 350))
    c.line(300, 176, 336, 122, ACC["orange"])

def bacteria(c):
    c.line(178, 232, 330, 232); c.line(178, 288, 330, 288)
    c.arc(178, 260, 28, math.pi / 2, math.pi * 1.5)
    c.arc(330, 260, 28, -math.pi / 2, math.pi / 2)
    c.line(358, 246, 404, 226, ACC["teal"])
    c.line(358, 274, 404, 296, ACC["teal"])
    c.dot(228, 260, 9, ACC["teal"]); c.dot(292, 260, 7, ACC["teal"])

def thermometer(c):
    c.line(236, 120, 236, 330); c.line(276, 120, 276, 330)
    c.circle(256, 356, 42)
    c.line(236, 120, 276, 120)
    c.line(256, 330, 256, 356, ACC["orange"])
    for i in range(5):
        y = 150 + i * 40
        c.line(276, y, 302, y, ACC["blue"])


def right_triangle(c):
    c.poly([(140, 384), (368, 384), (140, 164)], closed=True)
    c.poly([(140, 384), (140, 358), (166, 358), (166, 384)])
    c.arc(368, 384, 54, math.pi, math.pi * 1.42, ACC["orange"])
    c.line(254, 274, 254, 384, ACC["blue"])


def circle_radius(c):
    c.circle(256, 256, 150)
    c.dot(256, 256, 8, ACC["orange"])
    c.line(256, 256, 406, 256, ACC["blue"])
    c.line(406, 256, 406, 240, ACC["blue"])


def axes(c):
    c.arrow(96, 400, 96, 110, ACC["blue"])
    c.arrow(96, 400, 420, 400, ACC["blue"])
    c.line(96, 200, 300, 200)
    c.line(300, 200, 300, 400)


def parabola(c):
    c.arrow(96, 380, 96, 100, ACC["blue"])
    c.arrow(96, 380, 420, 380, ACC["blue"])
    pts = [(256 + t * 150, 380 - (t * 150) ** 2 / 150.0) for t in [-1 + 2 * i / 30 for i in range(31)]]
    c.stroke(pts, ACC["orange"], amp=0.4)


def bar_chart(c):
    c.line(110, 400, 420, 400)
    c.line(110, 400, 110, 140)
    c.poly([(150, 400), (150, 320), (206, 320), (206, 400)], closed=True)
    c.poly([(232, 400), (232, 240), (288, 240), (288, 400)], closed=True)
    c.poly([(314, 400), (314, 172), (370, 172), (370, 400)], closed=True, color=ACC["orange"])


def pie_chart(c):
    c.circle(256, 256, 150)
    c.line(256, 256, 256, 106, ACC["orange"])
    c.line(256, 256, 386, 306, ACC["orange"])
    c.arc(256, 256, 150, -math.pi / 2, math.pi / 5, ACC["orange"])
    c.dot(256, 256, 7)


def number_line(c):
    c.arrow(80, 256, 432, 256)
    for i in range(5):
        x = 130 + i * 63
        c.line(x, 236, x, 276)
    c.dot(319, 256, 9, ACC["orange"])


def cube(c):
    c.poly([(150, 200), (306, 200), (306, 356), (150, 356)], closed=True)
    c.poly([(206, 144), (362, 144), (362, 300), (306, 300)], smooth=False)
    c.line(150, 200, 206, 144); c.line(306, 200, 362, 144)
    c.line(150, 356, 206, 300); c.line(306, 356, 362, 300)


def cylinder(c):
    c.ellipse(256, 150, 110, 42, 0)
    c.line(146, 150, 146, 356); c.line(366, 150, 366, 356)
    c.arc(256, 356, 110, 0, math.pi)


def sphere(c):
    c.circle(256, 256, 148)
    c.ellipse(256, 256, 148, 46, 0, ACC["blue"])
    c.arc(256, 256, 148, -math.pi / 2, math.pi / 2, ACC["teal"])


def book(c):
    c.quad((256, 200), (110, 160), (150, 130))
    c.quad((256, 200), (402, 160), (362, 130))
    c.line(256, 200, 256, 360)
    c.quad((256, 360), (110, 330), (150, 300))
    c.quad((256, 360), (402, 330), (362, 300))
    c.line(150, 130, 150, 300); c.line(362, 130, 362, 300)


def pencil(c):
    c.poly([(180, 340), (330, 130), (386, 172), (236, 382)], closed=True)
    c.poly([(236, 382), (180, 340), (206, 396)], closed=True, color=ACC["orange"])
    c.line(330, 130, 386, 172)
    c.line(300, 172, 356, 214)


def grad_cap(c):
    c.poly([(256, 140), (420, 216), (256, 292), (92, 216)], closed=True)
    c.poly([(150, 254), (150, 330), (256, 372), (362, 330), (362, 254)])
    c.line(420, 216, 420, 300, ACC["orange"])
    c.dot(420, 310, 10, ACC["orange"])


def clock(c):
    c.circle(256, 256, 150)
    c.line(256, 256, 256, 160, ACC["blue"])
    c.line(256, 256, 330, 300, ACC["orange"])
    for i in range(4):
        a = math.pi * i / 2
        c.line(256 + 128 * math.cos(a), 256 + 128 * math.sin(a),
               256 + 148 * math.cos(a), 256 + 148 * math.sin(a))


def globe(c):
    c.circle(256, 256, 150)
    c.ellipse(256, 256, 60, 150, 0, ACC["blue"])
    c.line(106, 256, 406, 256, ACC["blue"])
    c.arc(256, 256, 150, 0.6, math.pi - 0.6, ACC["teal"])


def magnifier(c):
    c.circle(226, 216, 118)
    c.line(312, 302, 412, 402)
    c.arc(226, 216, 78, 3.6, 5.2, ACC["blue"])


def target(c):
    c.circle(256, 256, 150)
    c.circle(256, 256, 96, ACC["orange"])
    c.circle(256, 256, 42, ACC["orange"])
    c.dot(256, 256, 10)


def gear(c):
    pts = []
    for i in range(8):
        a0 = 2 * math.pi * i / 8
        for r, frac in ((96, -0.30), (136, -0.16), (136, 0.16), (96, 0.30)):
            a = a0 + frac * 2 * math.pi / 8 * 1.6
            pts.append((256 + r * math.cos(a), 256 + r * math.sin(a)))
    c.poly(pts, closed=True)
    c.circle(256, 256, 40, ACC["gold"])


def lightbulb(c):
    c.circle(256, 224, 90)
    c.poly([(224, 314), (224, 352), (288, 352), (288, 314)])
    c.line(224, 370, 288, 370)
    c.poly([(236, 268), (236, 226), (246, 248), (256, 226), (266, 248), (276, 226), (276, 268)],
           ACC["gold"])
    c.line(256, 96, 256, 72); c.line(178, 128, 160, 110); c.line(334, 128, 352, 110)
    c.line(136, 224, 112, 224); c.line(376, 224, 400, 224)
