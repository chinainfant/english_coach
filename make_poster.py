# -*- coding: utf-8 -*-
"""Language Coach · 干净风格海报（Pillow 直绘 PNG）"""
from PIL import Image, ImageDraw, ImageFont

# ---------- 画布 ----------
S = 2          # 2x 超采样，最后缩回，边缘更顺
W, H = 1240 * S, 1754 * S
img = Image.new("RGB", (W, H), "#FFFFFF")
d = ImageDraw.Draw(img)

# ---------- 颜色 ----------
INK    = "#1E2433"
TEXT   = "#2A2F3C"
MUTED  = "#8A8F9C"
INDIGO = "#4263EB"
IDEEP  = "#2C3E9E"
ISOFT  = "#EEF1FF"
AMBER  = "#F59E2B"
ASOFT  = "#FFF3DF"
TEAL   = "#12937A"
TSOFT  = "#E2F4EF"
CORAL  = "#FF6B6B"
CSOFT  = "#FFE9E9"
LINE   = "#E7EAF2"

F = "C:/Windows/Fonts/"
def font(path, size): return ImageFont.truetype(F + path, size * S)
# 字体
brand   = font("georgiab.ttf", 92)
h1      = font("msyhbd.ttc", 50)
h1b     = font("msyhbd.ttc", 50)
sub     = font("msyh.ttc", 27)
tag     = font("msyhbd.ttc", 20)
card_t  = font("msyhbd.ttc", 30)
card_d  = font("msyh.ttc", 21)
icon_f  = font("msyhbd.ttc", 34)
chip_f  = font("msyhbd.ttc", 24)
foot_f  = font("msyh.ttc", 22)
foot_b  = font("msyhbd.ttc", 24)
small   = font("msyh.ttc", 19)
bubble_f= font("msyh.ttc", 24)
av_f    = font("msyhbd.ttc", 30)

def rr(xy, r, fill=None, outline=None, width=1):
    d.rounded_rectangle([c * S for c in xy], radius=r * S, fill=fill, outline=outline,
                        width=width * S)
def circle(cx, cy, rad, fill=None, outline=None, width=1):
    d.ellipse([(cx-rad)*S, (cy-rad)*S, (cx+rad)*S, (cy+rad)*S], fill=fill,
              outline=outline, width=width*S)
def tw(t, f):  # text width in *logical* px
    return d.textlength(t, font=f) / S
def text(x, y, t, f, fill, anchor="la"):
    d.text((x * S, y * S), t, font=f, fill=fill, anchor=anchor)
def center(cx, y, t, f, fill):
    d.text((cx * S, y * S), t, font=f, fill=fill, anchor="ma")

# ---------- 背景点缀（极淡）----------
circle(1150, 150, 360, fill=ISOFT)          # 右上淡蓝
circle(120, 1640, 240, fill="#FBF4E8")       # 左下淡暖

M = 110  # 左右边距

# ---------- 顶部标签 ----------
tagtxt = "THE MAZE 赛道 · 深度个性化个人助理"
tagw = tw(tagtxt, tag) + 56
rr((M, 96, M + tagw, 96 + 50), 25, outline=INDIGO, width=2)
text(M + 28, 121, tagtxt, tag, IDEEP, anchor="lm")

# ---------- 品牌 + 标题 ----------
text(M - 2, 168, "Language Coach", brand, INK)
# 主标题（“懂你”用强调色）
y = 320
parts = [("越聊越懂你的 ", TEXT), ("AI 语言学习搭子", INDIGO)]
x = M
for t, c in parts:
    text(x, y, t, h1, c)
    x += tw(t, h1)
text(M, 398, "一个会记住你、会自己成长的语言伙伴。", sub, MUTED)

# ---------- Hero：对话证明卡 ----------
hx, hy, hw, hh = M, 470, W/S - 2*M, 280
rr((hx, hy, hx+hw, hy+hh), 24, fill="#FFFFFF", outline=LINE, width=2)
rr((hx, hy, hx+14, hy+hh), 24, fill=INDIGO)   # 左侧色条（用圆角块盖住）
d.rectangle([(hx+8)*S, hy*S, (hx+14)*S, (hy+hh)*S], fill=INDIGO)
text(hx+44, hy+30, "它记得你 ——", card_t, INK)
# 两条气泡
bub = [
    ("智", INDIGO, "上次你说最喜欢小猫，今天用英语聊聊你的猫好吗？"),
    ("智", TEAL,   "记得你常把「我十岁」说错，跟我念：I am ten years old."),
]
by = hy + 92
for av, ac, msg in bub:
    circle(hx+44+22, by+24, 22, fill=ac)
    text(hx+44+22, by+24, av, av_f, "#FFFFFF", anchor="mm")
    rr((hx+92, by, hx+hw-44, by+58), 16, fill="#F6F8FD")
    text(hx+114, by+29, msg, bubble_f, TEXT, anchor="lm")
    by += 78

# ---------- 四大特点（2x2）----------
feats = [
    ("记", INDIGO, ISOFT, "记得住你", "专属学习档案：水平、爱好、常错点都记得"),
    ("进", TEAL,   TSOFT, "越聊越懂", "每次聊完自我复盘，悄悄变得更懂你"),
    ("改", AMBER,  ASOFT, "边聊边改", "说错了当场轻轻纠正，不打断聊天"),
    ("伴", CORAL,  CSOFT, "会找同伴", "自动匹配相似学伴，一键互借经验"),
]
gx, gy = M, 800
gw = (W/S - 2*M - 30) / 2
gh = 210
for i, (ic, c, soft, t, ds) in enumerate(feats):
    cx = gx + (i % 2) * (gw + 30)
    cy = gy + (i // 2) * (gh + 30)
    rr((cx, cy, cx+gw, cy+gh), 20, fill="#FFFFFF", outline=LINE, width=2)
    circle(cx+44+34, cy+44+34, 34, fill=soft)
    text(cx+44+34, cy+44+34, ic, icon_f, c, anchor="mm")
    text(cx+44, cy+128, t, card_t, INK)
    # 描述（可能换行，简单按宽度截断成两行）
    text(cx+44, cy+170, ds, card_d, MUTED)

# ---------- 语种 chips ----------
cy = gy + 2 * gh + 30 + 44
langs = ["英语", "日语", "韩语", "西班牙语"]
# 居中排布
total = 0
chipws = []
for l in langs:
    cw = tw(l, chip_f) + 52
    chipws.append(cw); total += cw
total += 22 * (len(langs) - 1)
cx = (W/S - total) / 2
for l, cw in zip(langs, chipws):
    rr((cx, cy, cx+cw, cy+52), 26, fill=ISOFT)
    center(cx + cw/2, cy + 12, l, chip_f, IDEEP)
    cx += cw + 22

# ---------- 标语带 ----------
sy = 1438
seg = [("从背台词的机器，到", TEXT), ("「懂你」", INDIGO), ("的学习伙伴", TEXT)]
total = sum(tw(t, h1) for t, _ in seg)
x = (W/S - total) / 2
for t, c in seg:
    text(x, sy, t, h1, c)
    x += tw(t, h1)

# ---------- 底部 ----------
fy = 1600
d.line([(M*S, fy*S), ((W/S - M)*S, fy*S)], fill=LINE, width=2*S)
text(M, fy+26, "Powered by", foot_f, MUTED)
text(M + tw("Powered by ", foot_f), fy+24, "EvoMap", foot_b, INDIGO)
text(M + tw("Powered by ", foot_f) + tw("EvoMap", foot_b) + 14, fy+26,
     "· 让每一次对话都被记住", foot_f, MUTED)
# 右侧 slogan
slg = "越聊越懂你"
text(W/S - M - tw(slg, foot_b), fy+24, slg, foot_b, INK)

# ---------- 输出 ----------
out = img.resize((W // S, H // S), Image.LANCZOS)
out.save("Language_Coach_海报.png", "PNG")
print("OK -> Language_Coach_海报.png", out.size)
