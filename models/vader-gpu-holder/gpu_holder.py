"""
Vader — вертикален държач за 4-та карта (ASUS ROG Strix RTX 3090) в Phanteks Enthoo Pro 2 Server.
Параметричен: смени стойностите в PARAMS и пусни отново ->  python3 gpu_holder.py

Координати (гледано отпред на кутията през стъклото):
  X = напречно на кутията. X=0 е задната страна на гръбнака (до тавата на дъното), +X към стъклото.
  Y = отпред-назад. Y=0 е лицето с вентилаторите на картата. Предните вентилатори са при Y = -AIR_FRONT.
      Другите карти са при Y = GAP_Y - AIR_FRONT.
  Z = нагоре. Z=0 е пода / мястото за HDD.
"""
import os, sys
import numpy as np
import trimesh
from manifold3d import Manifold

# ---------------- PARAMS ----------------
CARD_L = 318.5   # дължина Strix 3090 (по Z)
CARD_H = 140.1   # височина/ширина (по X: от златните пинове към 8-pin кабелите)
CARD_T = 57.8    # дебелина (по Y: вентилатори -> backplate)
CLR    = 1.0     # хлабина от всяка страна (запълва се с 1 мм гумени/EVA подложки)
GAP_Y  = 140.0   # свободно място: предни вентилатори -> краищата на другите карти
AIR_FRONT = 65.0 # въздух между предните вентилатори и вентилаторите на картата (картата е дръпната назад за по-къс riser)
IO_UP = True     # (в генератора) I/O скобата е горе; монтирано обърнато -> в кутията I/O е ДОЛУ, пиновете при процепите z 83-172
WALL   = 3.0     # стени на обувката/капака (v2: 4 -> 3, PETG)
FAN_EXTRA = 4.0  # v2: още 4 мм откъм вентилаторите на картата (един вентилатор опираше)
SPINE  = 8.0     # дебелина на гръбнака (до тавата)
RISER_ZONE = 18.0  # място между гръбнака и ръба с пиновете (riser гнездо + платка + дистанционни)
FLOOR_Z0, FLOOR_T = 11.0, 5.0   # подът на обувката е повдигнат 11 мм (място за I/O порта и езика на скобата)
GRIP   = 30.0    # колко мм от картата обхващат обувката и капака
SPLIT_Z = 175.0  # къде се разделя гръбнакът на 2 части (за принтера)
LAP    = 35.0    # дължина на полу-припокриването при разделянето (v4: 20 -> 35, 2 реда винтове M3 с гайки)
M3 = 3.4
SLOT_W = 4.5
TOP_SLACK = 3.0  # v5.5: свободно място над картата
FLANGE = 10.0    # v2: фланците на гръбнака 14 -> 10 мм
LIP_H = 10.0     # v4: ръб откъм стъклото в двата края
SHOE_FEET = True # v4: в piece_top се изключва (там крачетата са горе и не служат)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stl")
# ----------------------------------------

# производни
X_CARD0 = SPINE + RISER_ZONE
X_CARD1 = X_CARD0 + CARD_H
X_IN1   = X_CARD1 + CLR           # вътрешен край към стъклото
X_END   = X_IN1 + WALL
Y_IN0, Y_IN1 = -CLR - FAN_EXTRA, CARD_T + CLR
Y0, Y1  = Y_IN0 - WALL, Y_IN1 + WALL
Z_FLOOR = FLOOR_Z0 + FLOOR_T      # картата стъпва тук
Z_CARD_TOP = Z_FLOOR + CARD_L
Z_CAP0  = Z_CARD_TOP + CLR + TOP_SLACK   # v5.5: +3 мм над картата (подложка 1 мм, допуск на дължината)
Z_TOP   = Z_CAP0 + FLOOR_T


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl(axis, c, r, length):
    """цилиндър по ос 'x'|'y'|'z', центриран в c"""
    m = Manifold.cylinder(length, r, r, 32, True)
    if axis == 'x':
        m = m.rotate([0, 90, 0])
    elif axis == 'y':
        m = m.rotate([90, 0, 0])
    return m.translate(c)


def slot(axis, p0, p1, w, length):
    """продълговат отвор между p0 и p1 (в равнина), пробит по 'axis'"""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    n = int(max(2, np.linalg.norm(p1 - p0) // 1 + 2))
    m = None
    for t in np.linspace(0, 1, n):
        c = cyl(axis, list(p0 + (p1 - p0) * t), w / 2, length)
        m = c if m is None else m + c
    return m


def teardrop_x(c, r, length, up=1):
    """Хоризонтален отвор по X с форма на капка (45 град. връх към +Z при up=1) -> печата се без надвес."""
    h = cyl('x', c, r, length)
    tip = box(c[0] - length / 2, c[0] + length / 2, c[1] - 0.01, c[1] + 0.01, c[2] + up * r * 1.414 - 0.01, c[2] + up * r * 1.414 + 0.01)
    return (h + tip).hull()


def to_trimesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(vertices=mesh.vert_properties[:, :3], faces=mesh.tri_verts, process=True)


# ---------- общи елементи ----------
def spine_segment(z0, z1, windows=True):
    s = box(0, SPINE, Y0, Y1, z0, z1)
    # фланци -> С-профил, много по-корав от плоска пластина
    s += box(SPINE, SPINE + FLANGE, Y0, Y_IN0, z0, z1)
    s += box(SPINE, SPINE + FLANGE, Y_IN1, Y1, z0, z1)
    return s


def shoe(feet=True):
    m = box(SPINE, X_END, Y0, Y1, FLOOR_Z0, Z_FLOOR)                        # под
    m -= box(SPINE + 8, X_IN1 - 8, Y_IN0 + 6, Y_IN1 - 6, 0, 99)            # отвор: I/O порт, език, въздух
    m += box(SPINE, X_END, Y0, Y_IN0, FLOOR_Z0, Z_FLOOR + GRIP)              # стена към вентилаторите
    m += box(SPINE, X_END, Y_IN1, Y1, FLOOR_Z0, Z_FLOOR + GRIP)              # стена към backplate
    if feet:
        m += box(0, X_END, Y0, Y0 + 10, 0, FLOOR_Z0)                         # релси към пода
        m += box(0, X_END, Y1 - 10, Y1, 0, FLOOR_Z0)
        m += box(X_END, X_END + 16, Y0, Y1, 0, 4)                            # фланец към стъклото
        holes = None
        for yy in (Y0 + 5, Y1 - 5):
            for xx in (30, X_END - 40):
                h = slot('z', [xx - 8, yy, 0], [xx + 8, yy, 0], SLOT_W, 60)  # продълговати за пода
                holes = h if holes is None else holes + h
        for yy in (Y0 + 12, (Y0 + Y1) / 2, Y1 - 12):
            h = slot('z', [X_END + 5, yy, 0], [X_END + 11, yy, 0], SLOT_W, 20)
            holes += h
        m -= holes
    # отвор за винта на стопера
    m -= cyl('z', [X_IN1 - 3, (Y0 + Y1) / 2, Z_FLOOR], M3 / 2 - 0.35, 40)    # 2.7 за самонарез M3
    return m


def cap():
    m = box(SPINE, X_END, Y0, Y1, Z_CAP0, Z_TOP)
    m -= box(SPINE + 12, X_IN1 - 10, Y_IN0 + 7, Y_IN1 - 7, 0, 999)           # вентилация
    m += box(SPINE, X_END, Y0, Y_IN0, Z_CAP0 - GRIP, Z_TOP)
    m += box(SPINE, X_END, Y_IN1, Y1, Z_CAP0 - GRIP, Z_TOP)
    m -= cyl('z', [X_IN1 - 3, (Y0 + Y1) / 2, Z_CAP0], M3 / 2 - 0.35, 40)
    # 2 отвора за горното рамо (вариант B)
    for xx in (40, 130):
        m -= cyl('z', [xx, Y0 + 2.5 + 0.5, Z_CAP0], M3 / 2 - 0.35, 40)
    return m


def riser_slots(z0, z1):
    """3 вертикални канала M3 за платката на riser гнездото (позиция/стъпка различни при всеки riser)"""
    h = None
    # платката на картата е откъм backplate-а (~8 мм от задната стена), там е и линията на пиновете
    for yy in (CARD_T - 8 - 25, CARD_T - 8 - 10, CARD_T - 8 + 5):
        s = slot('x', [SPINE / 2, yy, z0], [SPINE / 2, yy, z1], M3, SPINE + 2)
        h = s if h is None else h + s
    return h


# ---------- части ----------
def part_lower():
    m = shoe(SHOE_FEET) + spine_segment(0, SPLIT_Z)
    m += box(X_IN1, X_END, Y_IN0, Y_IN1, Z_FLOOR, Z_FLOOR + LIP_H)          # v4: ръб откъм стъклото
    # полу-припокриване: долната част държи външната (към картата) половина
    m -= box(0, SPINE / 2, Y0, Y1, SPLIT_Z - LAP, SPLIT_Z + 1)
    if IO_UP:
        # прозорец за кабелите 3x8-pin, v2: отворен и настрани (през фланеца откъм вентилаторите) -> кабелите излизат свободно
        # v5.3: таванът на прозореца е скосен на 45 град. (расте от задната стена към отворената страна) -> печата се без мост/поддръжка
        from manifold3d import CrossSection
        za, zb = Z_FLOOR + GRIP + 15, SPLIT_Z - LAP - 10
        ya, yb = Y0 - 1, Y_IN1 - 6
        zback = max(za + 6, zb - (yb - ya))
        prof = CrossSection([[(ya, za), (yb, za), (yb, zback), (ya, zb)]])
        m -= Manifold.extrude(prof, SPINE + FLANGE + 2).transform([[0, 0, 1, -1], [1, 0, 0, 0], [0, 1, 0, 0]])
    else:
        m -= riser_slots(Z_FLOOR + 25, Z_FLOOR + 135)
        m -= box(SPINE - 0.01, SPINE + FLANGE + 0.5, Y_IN1 - 0.5, Y1 + 1, 136, 172)
    for yy in (Y0 + 8, (Y0 + Y1) / 2, Y1 - 8):
        for zz in (SPLIT_Z - LAP * 0.25, SPLIT_Z - LAP * 0.75):
            m -= (teardrop_x([SPINE / 2, yy, zz - 3], M3 / 2, 30, +1) + teardrop_x([SPINE / 2, yy, zz + 3], M3 / 2, 30, +1)).hull()   # v5.5: продълговат +-3 мм, капка
    return m


def part_upper():
    m = spine_segment(SPLIT_Z, Z_TOP) + cap()
    m += box(X_IN1, X_END, Y_IN0, Y_IN1, Z_CAP0 - LIP_H, Z_CAP0)            # v4: ръб откъм стъклото
    m += box(0, SPINE / 2, Y0, Y1, SPLIT_Z - LAP, SPLIT_Z)
    if IO_UP:
        m -= riser_slots(Z_CARD_TOP - 135, Z_CARD_TOP - 25)             # гнездото на riser-а е горе
        # прорез в задния фланец за кабела от S5; v5.3: краят при z=210 е скосен 45 град. (в кутията това е таванът му)
        from manifold3d import CrossSection
        x0n, x1n = SPINE - 0.01, SPINE + FLANGE + 0.5
        prof = CrossSection([[(x0n, 210), (x1n, 210 - (x1n - x0n)), (x1n, 290), (x0n, 290)]])
        m -= Manifold.extrude(prof, (Y1 + 1) - (Y_IN1 - 0.5)).transform([[1, 0, 0, 0], [0, 0, 1, Y_IN1 - 0.5], [0, 1, 0, 0]])
    else:
        m -= box(-1, SPINE + 1, Y_IN0 + 6, Y_IN1 - 6, SPLIT_Z + 20, Z_CAP0 - GRIP - 15)
    for yy in (Y0 + 8, (Y0 + Y1) / 2, Y1 - 8):
        for zz in (SPLIT_Z - LAP * 0.25, SPLIT_Z - LAP * 0.75):
            m -= teardrop_x([SPINE / 2, yy, zz], M3 / 2, 30, -1)    # тази част се обръща -> върхът е надолу тук
    return m


def part_stopper():
    """С-клипс в края към стъклото. Същата част отдолу и (обърната) отгоре."""
    zf0, zf1 = FLOOR_Z0, Z_FLOOR
    m = box(X_IN1, X_IN1 + 4 + WALL, Y0, Y1, zf0 - 4, zf1 + GRIP)           # челна стена
    m -= box(X_IN1, X_END, Y0 - 1, Y1 + 1, zf0, zf1 + GRIP + 1)              # място за пода/стените
    m += box(X_IN1 - 11, X_END + 4, Y_IN0 + 7, Y_IN1 - 7, zf0 - 4, zf0)      # долна челюст
    m -= cyl('z', [X_IN1 - 3, (Y0 + Y1) / 2, zf0], M3 / 2, 20)
    return m


# ---- Вариант B: стабилизатор към рамките на предните вентилатори ----
# Мост върху капака + 2 вертикални планки, които легнат върху ръба на рамката на вентилатора,
# точно на колоната с ъгловите отвори (на 7.75 мм от ръба). Дълъг прорез -> винаги хваща поне един ъглов
# отвор, независимо къде точно са вентилаторите по височина (стъпка 140 мм, прорезът е 133 мм).
STRIP_W, STRIP_T, STRIP_L = 12.0, 5.0, 150.0
FAN_SLOT = 5.2          # минава самонарезен винт за вентилатор (~5 мм) или M4
FAN_COL_L = (25, 55)    # обхват за центъра на лявата планка (X, мм)  — ъгловата колона по модела е ~40
FAN_COL_R = (150, 180)  # обхват за центъра на дясната планка (X, мм) — по модела е ~164
TAB_HOLES_Y = (-AIR_FRONT + 8.0, -AIR_FRONT + 15.0)


def part_bridge():
    y_front = -AIR_FRONT + STRIP_T                      # -26: тук опира планката
    m = box(20, 185, y_front, 4, Z_TOP, Z_TOP + 6)
    m += box(20, 185, y_front, y_front + 4, Z_TOP - 8, Z_TOP)        # преден ръб за коравина
    for xx in (40, 130):                                             # към капака, регулиране по Y ±5 мм
        m -= slot('z', [xx, -7, Z_TOP], [xx, 3, Z_TOP], M3, 40)
    for (a, b) in (FAN_COL_L, FAN_COL_R):                            # за планките, регулиране по X
        for yy in TAB_HOLES_Y:
            m -= slot('z', [a, yy, Z_TOP], [b, yy, Z_TOP], M3, 40)
    return m


def part_fan_strip():
    y0 = -AIR_FRONT
    zt = Z_TOP + 6                                                   # горе на моста
    m = box(-STRIP_W / 2, STRIP_W / 2, y0, y0 + STRIP_T, Z_TOP - STRIP_L, zt + 5)      # вертикална планка
    m += box(-STRIP_W / 2, STRIP_W / 2, y0, y0 + 20, zt, zt + 5)                       # ухо върху моста
    for yy in TAB_HOLES_Y:
        m -= cyl('z', [0, yy, zt], M3 / 2, 30)
    m -= slot('y', [0, 0, Z_TOP - STRIP_L + 5], [0, 0, Z_TOP - 12], FAN_SLOT, 40)   # прорез към ъгловия отвор
    return m


def part_hang_bottom():
    """Вариант C: долна скоба без опора на пода, окачена на предния вентилатор + къс гръбнак за riser-а."""
    m = shoe(False) + spine_segment(FLOOR_Z0, Z_FLOOR + 150)
    m -= riser_slots(Z_FLOOR + 25, Z_FLOOR + 135)
    py = -AIR_FRONT
    m += box(SPINE, X_END, py, Y0, FLOOR_Z0, FLOOR_Z0 + 5)                   # рамо под обувката
    m += box(SPINE, X_END, py, py + 5, FLOOR_Z0, FLOOR_Z0 + 60)               # пластина към вентилатора
    for xx in (SPINE + 20, X_END - 20):
        m += box(xx - 2.5, xx + 2.5, py + 5, Y0, FLOOR_Z0 + 5, FLOOR_Z0 + 40) # ребра
    return m


def part_hang_top():
    m = cap()
    py = -AIR_FRONT
    m += box(SPINE, X_END, py, Y0, Z_TOP - 5, Z_TOP)
    m += box(SPINE, X_END, py, py + 5, Z_TOP - 60, Z_TOP)
    for xx in (SPINE + 20, X_END - 20):
        m += box(xx - 2.5, xx + 2.5, py + 5, Y0, Z_TOP - 40, Z_TOP - 5)
    return m


BASE_H, BASE_D = 30.0, 80.0
BASE_D_FLOOR = 110.0   # v5: дълбочина на основата на пода (горе е BASE_D)


def part_base():
    """Основа под долната част на вариант A: вдига стойката с BASE_H, лепи се за двете релси.
    Рамка: две греди под релсите + напречни ребра, отворена в средата (въздух към отвора в обувката)."""
    yc = (Y0 + Y1) / 2
    b0, b1 = yc - BASE_D / 2, yc + BASE_D / 2
    z0, z1 = -BASE_H, 0.0
    m = box(0, X_END, b0, Y0 + 14, z0, z1) + box(0, X_END, Y1 - 14, b1, z0, z1)      # греди под релсите
    for x0 in (0, X_END / 2 - 3, X_END - 6):                                          # напречни ребра
        m += box(x0, x0 + 6, b0, b1, z0, z1)
    m += box(0, X_END, b0, b1, z0, z0 + 3)                                            # дъно: стъпва на пода
    m -= box(12, X_END / 2 - 9, Y0 + 20, Y1 - 20, z0 - 1, z1 + 1)                     # отвори в дъното
    m -= box(X_END / 2 + 9, X_END - 12, Y0 + 20, Y1 - 20, z0 - 1, z1 + 1)
    # плитко легло 0.8 мм с точната форма на дъното на долната част -> подравнява я при лепене
    from manifold3d import CrossSection, JoinType
    foot = part_lower().slice(0.2).offset(0.3, JoinType.Miter)
    m -= Manifold.extrude(foot, 2.0).translate([0, 0, z1 - 0.8])
    # същите продълговати отвори като в релсите -> пак може да се завие към пода с по-дълъг винт
    for yy in (Y0 + 5, Y1 - 5):
        for xx in (30, X_END - 40):
            m -= slot('z', [xx - 8, yy, z0], [xx + 8, yy, z0], SLOT_W, 80)
    return m


# ---- Вариант A, монтиран ОБЪРНАТ: долу е частта с 3-те процепа (A_upper), горе е частта с прозореца (A_lower) ----
def flip(m):
    """Обръща стойката с главата надолу около оста X (гръбнакът остава към тавата) и я вдига върху основата."""
    # v4: огледално по Z, НЕ завъртане -> отпред/отзад (вентилатори/backplate) остават на мястото си
    return m.mirror([0, 0, 1]).translate([0, 0, Z_TOP + BASE_H])


def part_base_flipped():
    """Основа под обърнатата стойка: 171 x 80 x 30, легло с формата на капака, 2 винта M3 отдолу към капака."""
    yc = (Y0 + Y1) / 2
    b0, b1 = yc - BASE_D / 2, yc + BASE_D / 2
    z0, z1 = 0.0, BASE_H
    m = box(0, X_END, b0, Y0 + 11, z0, z1) + box(0, X_END, Y1 - 11, b1, z0, z1)
    for x0 in (0, X_END / 2 - 2.5, X_END - 5):
        m += box(x0, x0 + 5, b0, b1, z0, z1)
    from manifold3d import JoinType
    foot = flip(part_upper()).slice(BASE_H + 0.2).offset(0.3, JoinType.Miter)
    m -= Manifold.extrude(foot, 2.0).translate([0, 0, z1 - 0.8])
    # отворите на капака за винтове M3 (за моста на вариант B) -> завиваш основата към капака отдолу
    for xx in (40, 130):
        yy = (Y0 + Y1) - (Y0 + 3.0)
        m -= cyl('z', [xx, yy, z1 / 2], M3 / 2, z1 + 2)
        m -= cyl('z', [xx, yy, 0], 3.3, 2 * (z1 - 6))            # гнездо за главата отдолу, 6 мм резба остава
    return m


STRAP_PITCH = 80.0      # v5: 80 мм между центровете на двата отвора
STRAP_ADJ = 10.0        # всеки отвор е продълговат, +-5 мм -> разстояние 70..90 мм
STRAP_W, STRAP_T = 12.0, 2.0   # v5.2: 4 -> 2 мм
STRAP_L = STRAP_PITCH + STRAP_ADJ + 12.0   # 102 мм


def part_strap():
    """v5: планка 102 x 12 x 4, два продълговати отвора с 80 мм между центровете (регулиране 70..90 мм).
    Единият към първия вертикален процеп на гръбнака (M3), другият към отвор в кутията."""
    m = box(0, STRAP_L, -STRAP_W / 2, STRAP_W / 2, 0, STRAP_T)
    c0, c1 = 6 + STRAP_ADJ / 2, 6 + STRAP_ADJ / 2 + STRAP_PITCH
    for c in (c0, c1):
        m -= slot('z', [c - STRAP_ADJ / 2, 0, STRAP_T / 2], [c + STRAP_ADJ / 2, 0, STRAP_T / 2], 4.2, 10)
    return m


def card():
    return box(X_CARD0, X_CARD1, 0, CARD_T, Z_FLOOR, Z_CARD_TOP)


def assembly_flipped():
    """Всичко на място, обърнато, върху основата. Планката е на първия процеп, откъм тавата, сочи напред."""
    slot_y = CARD_T - 8 - 25
    y_f = (Y0 + Y1) - slot_y                                      # процепът след обръщането
    z_mid = BASE_H + 60.0
    strap = part_strap().translate([-6, 0, 0])                    # отворът в началото
    strap = strap.transform([[0, 0, -1, 0], [-1, 0, 0, 0], [0, 1, 0, 0]])   # X->-Y (сочи напред), Z->-X (откъм тавата)
    strap = strap.translate([0, y_f, z_mid])
    return {
        "base": part_base_flipped(),
        "lower_with_slots": flip(part_upper()),
        "upper_with_window": flip(part_lower()),
        "strap": strap,
    }


# ---- v3: 2 части на една плоча, задна подпора ----
BACK_W = 16.0    # ширина на задната подпора (откъм backplate-а, при ръба към стъклото)


def back_rail(z0, z1):
    """v4: две L-планки при ръба към стъклото, по една от всяка страна на картата (отпред при вентилаторите и отзад при backplate-а).
    Заедно с гръбнака хващат картата от 3 ъгъла. L-профилът е ~20 пъти по-корав от плоска лента."""
    front = box(X_END - BACK_W, X_END, Y0, Y_IN0, z0, z1) + box(X_END - 3, X_END, Y0 - RET, Y0, z0, z1)
    back = box(X_END - BACK_W, X_END, Y_IN1, Y1, z0, z1) + box(X_END - 3, X_END, Y1, Y1 + 5, z0, z1)
    return front + back


RET = 5.0          # v5.3: L-реброто навън 5 мм (стои върху основата)
RAIL_JOIN = 25.0   # v4: шип от долната планка влиза в гнездо в горната -> двете планки работят като една


def rail_joint():
    """В координатите на сглобката: шипове (долна част), гнезда + втулки (горна част)."""
    zs = Z_TOP + BASE_H - SPLIT_Z           # тук свършва долната планка
    # v5.5: 0.3 мм хлабина към вътрешната стена на гнездото и скосен връх (влиза сам)
    def tongue(x0, x1, y0, y1):
        body = box(x0, x1, y0, y1, zs - 1, zs + RAIL_JOIN - 3)
        tip = box(x0 + 0.8, x1 - 0.8, y0 + 0.8, y1 - 0.8, zs + RAIL_JOIN - 0.01, zs + RAIL_JOIN)
        return body + (box(x0, x1, y0, y1, zs + RAIL_JOIN - 3.01, zs + RAIL_JOIN - 3) + tip).hull()
    tongues = tongue(X_END - 3, X_END, Y0 - RET, Y0 - 0.3) + tongue(X_END - 3, X_END, Y1 + 0.3, Y1 + 5)
    # v5.3: втулките завършват с 45 град. скос към реброто (иначе в печата започват във въздуха)
    def sleeve(ya, yb, ra, rb):
        top = zs + RAIL_JOIN + 3
        body = box(X_END - 5.4, X_END + 2.4, ya, yb, zs + 0.3, top)
        neck = box(X_END - 3, X_END, ra, rb, top, top + 6)
        return (body + neck).hull() if False else body + (box(X_END - 5.4, X_END + 2.4, ya, yb, top - 0.01, top) + neck).hull()
    sleeves = sleeve(Y0 - RET - 1.4, Y0, Y0 - RET, Y0) + sleeve(Y1, Y1 + 6.4, Y1, Y1 + 5)
    pockets = (box(X_END - 3.3, X_END + 0.3, Y0 - RET - 0.3, Y0 + 0.01, zs - 1, zs + RAIL_JOIN + 0.4) +
               box(X_END - 3.3, X_END + 0.3, Y1 - 0.01, Y1 + 5.3, zs - 1, zs + RAIL_JOIN + 0.4))
    return tongues, sleeves, pockets


def piece_bottom():
    """Основа + долната част (с 3-те процепа) в едно, както стои в кутията. Печата се така, без поддръжки."""
    yc = (Y0 + Y1) / 2
    b0, b1 = yc - BASE_D / 2, yc + BASE_D / 2
    # v5: основата се разширява надолу като стойка за лаптоп: BASE_D_FLOOR на пода -> BASE_D горе (стени под ~27 град., без поддръжки)
    from manifold3d import CrossSection, OpType
    f0, f1 = yc - BASE_D_FLOOR / 2, yc + BASE_D_FLOOR / 2

    def trap(inset):
        prof = CrossSection([[(f0 + inset, 0), (f1 - inset, 0), (b1 - inset, BASE_H), (b0 + inset, BASE_H)]])
        return Manifold.extrude(prof, X_END - 2 * inset).transform([[0, 0, 1, inset], [1, 0, 0, 0], [0, 1, 0, 0]])
    base = trap(0.0)
    # пчелна пита вътре (вертикални стени 1.2 мм, клетки ~19 мм), отворена отдолу, 2 мм плоча горе
    cells = []
    r, pitch_x = 11.0, 11.0 * 1.5 + 1.2 * 0.87
    pitch_y = 11.0 * 3 ** 0.5 + 1.2
    i, x = 0, 2.4 + r
    while x < X_END - 2.4 - r * 0.5:
        y = f0 + 2.4 + pitch_y / 2 + (pitch_y / 2 if i % 2 else 0)
        while y < f1 - 2.4 - pitch_y * 0.3:
            cells.append(CrossSection.circle(r, 6).translate([x, y]))
            y += pitch_y
        x += pitch_x; i += 1
    honey = Manifold.extrude(CrossSection.batch_boolean(cells, OpType.Add), BASE_H - 1.0).translate([0, 0, -1])
    # v5.3: основата е плътна (принтерът я пълни с пълнеж), пълно дъно на плочата -> добро захващане, без мостове
    base -= box(SPINE + 12, X_IN1 - 10, Y0 + 14, Y1 - 14, -1, BASE_H + 1)
    # v4: продълговати отвори за винт към пода (гнездо за главата отгоре, 8 мм материал под главата)
    # v5.4: в разширената (скосена) част на основата, извън стойката отгоре -> винтът се слага отгоре
    for yy in (f0 + 7, f1 - 7):
        for xx in (25, X_END - 25):
            base -= slot('z', [xx - 8, yy, 0], [xx + 8, yy, 0], SLOT_W, 30)          # за винта
            base -= slot('z', [xx - 8, yy, 6 + 40], [xx + 8, yy, 6 + 40], 9.0, 80)    # за главата, 6 мм материал под нея
    upper = part_upper() + back_rail(SPLIT_Z, Z_TOP)
    t, _, _ = rail_joint()
    return base + flip(upper) + t


def piece_top():
    """Горната част (с прозореца за кабелите) + задна подпора. Печата се с обувката надолу (както е в STL)."""
    global SHOE_FEET
    SHOE_FEET = False
    try:
        _, sl, pk = rail_joint()
        m = part_lower() + back_rail(Z_FLOOR, SPLIT_Z - 0.3) + flip(sl) - flip(pk)
        # v5.1: без крачетата подът висеше 11 мм във въздуха при печат (-> спагети). Пълен цокъл до плочата:
        ped = box(SPINE, X_END, Y0, Y1, 0, FLOOR_Z0 + 0.5) - box(SPINE + 8, X_IN1 - 8, Y_IN0 + 6, Y_IN1 - 6, -1, 99)
        ped += box(X_END - 3, X_END, Y0 - RET, Y0, 0, Z_FLOOR + 1) + box(X_END - 3, X_END, Y1, Y1 + 5, 0, Z_FLOOR + 1)   # L-ребрата до плочата
        ped += box(X_END - BACK_W, X_END, Y0 - RET, Y1 + 5, 0, FLOOR_Z0 + 0.5)
        return m + ped
    finally:
        SHOE_FEET = True


def assembly_v3():
    strap = part_strap().translate([-(6 + STRAP_ADJ / 2), 0, 0]).transform([[0, 0, -1, 0], [-1, 0, 0, 0], [0, 1, 0, 0]])
    strap = strap.translate([0, CARD_T - 8 - 25, BASE_H + 60.0])
    return {"bottom_with_base": piece_bottom(), "top_with_window": flip(piece_top()), "strap": strap}


PARTS = {
    "A_base": part_base,
    "A_lower_shoe_spine": part_lower,
    "A_upper_spine_cap": part_upper,
    "A_stopper_x2": part_stopper,
    "B_bridge": part_bridge,
    "B_fan_strip_x2": part_fan_strip,
    "C_hang_bottom": part_hang_bottom,
    "C_hang_top": part_hang_top,
}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, fn in PARTS.items():
        tm = to_trimesh(fn())
        tm.export(os.path.join(OUT, name + ".stl"))
        e = tm.extents
        print(f"{name:24s} {e[0]:6.1f} x {e[1]:6.1f} x {e[2]:6.1f} mm  vol {tm.volume/1000:6.1f} cm3  watertight={tm.is_watertight}")
    print(f"\nОбщо: X {X_END:.1f} (+16 фланец) | Y {Y1-Y0:.1f} | Z {Z_TOP:.1f} mm")
    print(f"Въздух към предни вент.: {AIR_FRONT:.0f} | зад картата до другите карти: {GAP_Y-AIR_FRONT-CARD_T:.1f}")
