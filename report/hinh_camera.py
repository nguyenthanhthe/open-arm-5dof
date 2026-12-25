"""Ghép hình từ các khung camera của lượt chạy thật 25/12/2026 (thư mục khung hình là tham số thứ nhất).

  python hinh_camera.py <thư_mục_khung>   → assets/photos/photo_07_nhan_dang.jpg, photo_08_luot_1.jpg, photo_09_khoi_tru.jpg
"""
import os, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

K = sys.argv[1]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "photos")
doc = lambda t: cv2.imread(os.path.join(K, t + ".jpg"))
F = lambda s: ImageFont.truetype("arialbd.ttf", s)


def luoi(ims, chu, cot, ten, w=640, cach=14, co=30):
    o = []
    for im, s in zip(ims, chu):
        p = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB)); p = p.resize((w, round(w * p.height / p.width)), Image.LANCZOS)
        d = ImageDraw.Draw(p); b = d.textbbox((0, 0), s, font=F(co)); d.rounded_rectangle((8, 8, b[2] + 32, b[3] + 24), 9, fill="#0f2a4a"); d.text((20, 13), s, font=F(co), fill="white"); o.append(p)
    h = o[0].height; hang = -(-len(o) // cot); r = Image.new("RGB", (cot * w + (cot - 1) * cach, hang * h + (hang - 1) * cach), "white")
    for i, p in enumerate(o): r.paste(p, (i % cot * (w + cach), i // cot * (h + cach)))
    r.save(os.path.join(OUT, ten), quality=90); print("saved", ten, r.size)


# 1. Ba bước nhận dạng, làm lại trên một khung hình thật
a = doc("064740"); y0 = 165
hsv = cv2.cvtColor(a, cv2.COLOR_BGR2HSV); bh = cv2.GaussianBlur(hsv[..., 1], (5, 5), 0)
giay = np.zeros(a.shape[:2], np.uint8); cv2.fillPoly(giay, [np.array([[150, 300], [640, 200], [810, 200], [905, 540], [205, 540], [150, 330]])], 255); giay[:320, :620] = 0   # bỏ vùng chân đế, như bước chụp nền của trang web
ng, _ = cv2.threshold(bh[giay > 0], 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
m = ((bh > ng) & (giay > 0) & (hsv[..., 0] > 95) & (hsv[..., 0] < 150)).astype(np.uint8) * 255
m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); print("ngưỡng", ng)
cs, hi = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); v = a.copy()
for i, c in enumerate(cs):
    if cv2.contourArea(c) < 250: continue
    trong = hi[0][i][3] >= 0; cv2.drawContours(v, [c], -1, (60, 200, 60) if trong else (0, 140, 255), 3)
    M = cv2.moments(c); p = (int(M["m10"] / M["m00"]), int(M["m01"] / M["m00"]))
    if trong or cv2.contourArea(c) < 6000: cv2.drawMarker(v, p, (0, 0, 255), cv2.MARKER_CROSS, 16, 2)
cat = lambda x: x[y0:540, 150:910]
luoi([cat(a), cat(cv2.cvtColor(m, cv2.COLOR_GRAY2BGR)), cat(v)], ["1. Ảnh camera", "2. Tách màu", "3. Đường viền, tâm"], 3, "photo_07_nhan_dang.jpg", 760, co=40)

# 2. Lượt 1 theo thời gian
T = [("064740", "0 s: tìm vật"), ("064754", "14 s: gắp trứng"), ("064821", "41 s: đưa sang ô"), ("064833", "53 s: hạ vào ô"),
     ("064913", "93 s: gắp khối trụ"), ("064934", "114 s: tới ô trụ"), ("065001", "141 s: thả"), ("065013", "153 s: kiểm tra")]
luoi([doc(t) for t, _ in T], [s for _, s in T], 4, "photo_08_luot_1.jpg", 640, co=36)

# 3. Khối trụ ở cuối hai lượt
luoi([doc("065013")[320:470, 190:625], doc("070434")[320:470, 190:625]], ["Lượt 1: tựa trên miệng ô", "Lượt 2: đổ trên khuôn"], 2, "photo_09_khoi_tru.jpg", 900, co=36)
