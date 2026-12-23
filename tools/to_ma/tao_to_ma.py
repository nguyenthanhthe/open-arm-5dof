"""Tờ A4 ngang có mã ArUco (DICT_4X4_50): dải KHUÔN (mã 20-25) và dải VẬT (mã 30-35). In đúng 100 %.
Hệ toạ độ mỗi dải: gốc = tâm khuôn, x dọc hàng lỗ (cầu +82 ... trụ -82), y ra xa cánh tay, mm.
Chạy: python tao_to_ma.py  ->  to_ma_a4.pdf, to_ma.json   (cần pymupdf, opencv-python)"""
import json, math, os
import cv2, pymupdf
D = os.path.dirname(os.path.abspath(__file__)); K = 72 / 25.4
CO = 22                                              # cạnh ô đen của mã (6 module)
# lùi xa khuôn 10 mm hai đầu, 14 mm phía ngoài: khuôn cao 22, vật cao 50 nhìn xiên không che mã
VI_TRI = [(131, 0), (-131, 0), (90, 51), (30, 51), (-30, 51), (-90, 51)]
DAI = {'khuon': dict(ma=list(range(20, 26)), goc=(148.5, 69)), 'vat': dict(ma=list(range(30, 36)), goc=(148.5, 174))}
VAT = [('Cầu', 82), ('Tam giác', 41), ('Lục giác', 0), ('Vuông', -41), ('Trụ', -82)]
# viền ô = lỗ khuon_1_dau.stl (vừa khít vật); quả cầu vẽ theo đường kính vật
def hinh(ten, x):
    if ten == 'Tam giác': return [(29.0, -6.9), (53.0, -6.9), (41.0, 13.8)]
    if ten == 'Lục giác': return [(x + 12.3 * math.cos(math.radians(60 * k)), 12.3 * math.sin(math.radians(60 * k))) for k in range(6)]
    if ten == 'Vuông': return [(x + a * 11.3, b * 11.3) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return None
doc = pymupdf.open(); pg = doc.new_page(width=297 * K, height=210 * K)
pg.insert_font(fontname='ar', fontfile='C:/Windows/Fonts/arial.ttf'); pg.insert_font(fontname='ab', fontfile='C:/Windows/Fonts/arialbd.ttf')
F = {'ar': pymupdf.Font(fontfile='C:/Windows/Fonts/arial.ttf'), 'ab': pymupdf.Font(fontfile='C:/Windows/Fonts/arialbd.ttf')}
P = lambda x, y: pymupdf.Point(x * K, y * K)
def chu(x, y, s, co=9, f='ar', mau=(0.35,) * 3):     # căn giữa tại x
    pg.insert_text(P(x - F[f].text_length(s, co) / K / 2, y), s, fontsize=co, fontname=f, color=mau)
def duong(ds, dut=None, day=0.6, mau=(0.45,) * 3, kin=True):
    sh = pg.new_shape(); sh.draw_polyline([P(*d) for d in ds + ([ds[0]] if kin else [])]); sh.finish(width=day, color=mau, dashes=dut); sh.commit()
tu = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50); ra = {'tu_dien': 'DICT_4X4_50', 'co_mm': CO, 'dai': {}}
for ten, d in DAI.items():
    cx, cy = d['goc']; T = lambda x, y: (cx + x, cy - y)
    duong([T(-110, -26), T(110, -26), T(110, 26), T(-110, 26)], None if ten == 'khuon' else '[3 3]', 0.9)
    for v, x in VAT:
        h = hinh(v, x)
        if h: duong([T(*p) for p in h])
        else: pg.draw_circle(P(*T(x, 0)), (16 if v == 'Cầu' else 11.3) * K, color=(0.45,) * 3, width=0.6)
        chu(*T(x, -21.5), v, 9, 'ab')
    ra['dai'][ten] = {}
    for ma, (x, y) in zip(d['ma'], VI_TRI):
        o = cv2.aruco.generateImageMarker(tu, ma, 6); u = CO / 6; x0, y0 = T(x - CO / 2, y + CO / 2); sh = pg.new_shape()
        pg.draw_rect(pymupdf.Rect(P(x0, y0), P(x0 + CO, y0 + CO)), color=None, fill=(0, 0, 0))
        for r in range(6):
            for c in range(6):
                if o[r, c]: pg.draw_rect(pymupdf.Rect(P(x0 + c * u, y0 + r * u), P(x0 + c * u + u, y0 + r * u + u)), color=None, fill=(1, 1, 1))
        ra['dai'][ten][ma] = [[x - CO / 2, y + CO / 2], [x + CO / 2, y + CO / 2], [x + CO / 2, y - CO / 2], [x - CO / 2, y - CO / 2]]
    chu(*T(0, 31), 'KHUÔN: đặt khuôn trùng khung này' if ten == 'khuon' else 'VẬT: đứng đúng ô, mặt phẳng áp theo viền', 8, 'ab')
    chu(*T(0, -30.5), '▼  CẠNH NÀY QUAY VỀ PHÍA CÁNH TAY  ▼', 9, 'ab')
duong([(5, 104), (292, 104)], '[6 4]', 0.5, kin=False); chu(24, 103, 'cắt theo đường này', 7)
y = 107                                              # thước kiểm tra
duong([(182, y), (282, y)], None, 0.8, (0, 0, 0), False)
for k in range(11): duong([(182 + 10 * k, y - (2 if k % 5 == 0 else 1.2)), (182 + 10 * k, y)], None, 0.6, (0, 0, 0), False)
chu(232, y + 3, 'Đo đoạn này phải đúng 100 mm. Sai thì in lại ở tỉ lệ 100 %.   (Tờ mã bản 2)', 6.5)
doc.set_metadata({}); doc.save(os.path.join(D, 'to_ma_a4.pdf'), garbage=4, deflate=True)
json.dump(ra, open(os.path.join(D, 'to_ma.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
