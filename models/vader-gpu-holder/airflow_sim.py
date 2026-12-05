"""
Груба 3D симулация на въздушния поток и температурата във Vader (Enthoo Pro 2 Server).
MAC мрежа ~10 мм, stable-fluids (semi-Lagrangian + проекция), порести радиатори с вентилатори.
Целта е относително сравнение и намиране на мъртви/горещи зони, не точни градуси.

Рамка (мм): X тава->стъкло, Y заден панел->предни вентилатори, Z под->таван.
"""
import json, sys, time
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla
from scipy.ndimage import map_coordinates, label

# ---------------- геометрия (мм) ----------------
W, D, H = 205.0, 458.5, 560.0          # домейн: тава->стъкло, заден панел->лице на предните вентилатори, под->таван
NX, NY, NZ = 21, 46, 56
dx, dy, dz = W/NX/1000, D/NY/1000, H/NZ/1000   # m
T_AMB = 25.0
RHO_CP = 1.2 * 1005.0
FAN_FRONT, FAN_TOP, FAN_REAR = 1.3, 1.2, 1.2   # m/s през квадрат 140x140 (~50 CFM при висока скорост)
P_GPU, P_TURBO_LEAK, P_CPU, P_BOARD = 280.0, 25.0, 105.0, 60.0   # E5-2660 v4 = 105 W TDP
argv = dict(a.split('=') for a in sys.argv[1:])
SCEN = argv.get('scen', 'main')

def slotZ(n): return 205 + 22 + (7 - n) * 20.32
CARD_X0 = 11.0
STRIX = dict(L=318.5, H=140.1, T=57.8)
TURBO = dict(L=267.0, H=111.0, T=40.0)

xc = (np.arange(NX) + .5) * W / NX
yc = (np.arange(NY) + .5) * D / NY
zc = (np.arange(NZ) + .5) * H / NZ
XC, YC, ZC = np.meshgrid(xc, yc, zc, indexing='ij')

def cellbox(x0, x1, y0, y1, z0, z1):
    return (XC >= x0) & (XC < x1) & (YC >= y0) & (YC < y1) & (ZC >= z0) & (ZC < z1)

solid = np.zeros((NX, NY, NZ), bool)
porous = np.zeros((NX, NY, NZ), bool)
heat = np.zeros((NX, NY, NZ))          # K/s
fanreg = []                            # (mask, axis, target m/s)
objects = {}                           # имена -> маски (за отчети)

def add_heat(mask, watts):
    n = mask.sum()
    if n: heat[mask] += watts / (n * dx*dy*dz * RHO_CP)

# дъно + VRM/RAM топлина в слоя пред дъното
board = cellbox(0, 8.1, 12, 317, 205, 535) | cellbox(0, 9.8, 12, 317, 205, 535)
solid |= board
add_heat(cellbox(9.8, 20, 12, 317, 205, 535) & ~solid, P_BOARD)

# PSU: Cooler Master X Mighty Platinum 2000 — 180 x 150 x 86 мм, отзад долу
solid |= cellbox(20, 170, 8, 188, 0, 86)

# CPU охладители (порести, вентилаторите духат към задния панел)
for i, (y0, y1) in enumerate([(50, 150), (175, 275)]):
    m = cellbox(9.8, 168, y0, y1, 390, 520)
    porous |= m; add_heat(m, P_CPU); fanreg.append((m, 'y', -1.2)); objects[f'CPU{i+1}'] = m

# Turbo карти: затворен кожух (твърдо тяло), всмукват от зоната на вентилатора, издухват навън отзад
def turbo(slot):
    z = slotZ(slot)
    return cellbox(CARD_X0, CARD_X0 + TURBO['H'], 0, TURBO['L'], z - (TURBO['T'] - 5), z + 5)
t1, t3 = turbo(1), turbo(3)
solid |= t1 | t3
objects['Turbo S1'] = t1; objects['Turbo S3'] = t3

# Strix хоризонтално, под дъното (корпусен слот 9, на riser от S7)
LOW_SLOT = int(argv.get('lowslot', 9))
def strix_h(slot):
    z = slotZ(slot)
    return z, (CARD_X0, CARD_X0 + STRIX['H'], 0, STRIX['L'], z - (STRIX['T'] - 5), z + 5)
zs, b = strix_h(LOW_SLOT)
sh = cellbox(*b)
k_cells = np.where(sh.any(axis=(0, 1)))[0]
sh_back = sh & (ZC >= zc[k_cells.max()] - 1) & (YC < STRIX['L'] - 80)      # backplate (без проходната зона в края)
sh_fan = sh & (ZC <= zc[k_cells.min()] + 1)
solid |= sh_back
porous |= sh & ~sh_back
add_heat(sh & ~sh_back, P_GPU)
fanreg.append((sh & ~sh_back, 'z', 1.0))
objects['Strix долу (S7→сл.9)'] = sh

# Вертикален Strix в кулата (вариант B), вентилаторите към предните вентилатори
AIR = float(argv.get('air', 31))
IOUP = argv.get('ioup') == '1'   # вертикалният Strix с I/O скобата нагоре
yv1 = D - AIR; yv0 = yv1 - STRIX['T']
xv0 = 26.0; xv1 = xv0 + STRIX['H']; zv0 = 16.0; zv1 = zv0 + STRIX['L']
sv = cellbox(xv0, xv1, yv0, yv1, zv0, zv1)
j_cells = np.where(sv.any(axis=(0, 2)))[0]
sv_back = sv & (YC <= yc[j_cells.min()] + 1) & ((ZC > zv0 + 80) if IOUP else (ZC < zv1 - 80))  # проходната зона е в края без скоба
flip = SCEN == 'flip'
if flip:  # алтернатива: вентилаторите гледат назад
    sv_back = sv & (YC >= yc[j_cells.max()] - 1) & (ZC < zv1 - 80)
solid |= sv_back
porous |= sv & ~sv_back
add_heat(sv & ~sv_back, P_GPU)
fanreg.append((sv & ~sv_back, 'y', 1.0 if flip else -1.0))
objects['Strix вертикален (S5)'] = sv
# държач: гръбнак + горно рамо към вентилаторната рамка
solid |= cellbox(0, 9.8, yv0 - 5, yv1 + 5, 0, zv1 + 6)
solid |= cellbox(20, 185, yv1, D - 5, zv1 + 6, zv1 + 12)   # мост към вентилаторните планки
# riser гнезда/мъжки краища (малки тела)
solid |= cellbox(9.8, 20, 40, 135, slotZ(LOW_SLOT) - 4, slotZ(LOW_SLOT) + 4)
porous_free = ~solid

# ---------------- граници ----------------
# лица: U (NX+1,NY,NZ) X-лица; V (NX,NY+1,NZ); Wf (NX,NY,NZ+1)
def face_ctr(axis):
    if axis == 0: return np.meshgrid(np.arange(NX+1)*W/NX, yc, zc, indexing='ij')
    if axis == 1: return np.meshgrid(xc, np.arange(NY+1)*D/NY, zc, indexing='ij')
    return np.meshgrid(xc, yc, np.arange(NZ+1)*H/NZ, indexing='ij')

shapes = [(NX+1, NY, NZ), (NX, NY+1, NZ), (NX, NY, NZ+1)]
fixed = [np.zeros(s, bool) for s in shapes]
fixval = [np.zeros(s) for s in shapes]
openb = [np.zeros(s, bool) for s in shapes]   # открити граници (p=0)

FY = face_ctr(1); FZ = face_ctr(2)
# предни вентилатори (вход) на Y=D
for z0 in (50, 190, 330):
    m = (FY[1] > D - 1) & (FY[0] >= 32) & (FY[0] < 172) & (FY[2] >= z0) & (FY[2] < z0 + 140)
    fixed[1] |= m; fixval[1][m] = -FAN_FRONT
# горни вентилатори (изход)
for y0 in (60, 200, 340):
    m = (FZ[2] > H - 1) & (FZ[0] >= 35) & (FZ[0] < 175) & (FZ[1] >= y0) & (FZ[1] < min(y0 + 140, D))
    fixed[2] |= m; fixval[2][m] = FAN_TOP
# заден вентилатор (изход)
m = (FY[1] < 1) & (FY[0] >= 35) & (FY[0] < 175) & (FY[2] >= 400) & (FY[2] < 540)
fixed[1] |= m; fixval[1][m] = -FAN_REAR
# перфорирани капачки на слотовете + мрежа на пода (пасивни отвори)
openb[1] |= (FY[1] < 1) & (FY[0] < 32) & (FY[2] >= 100) & (FY[2] < 300)
openb[2] |= (FZ[2] < 1) & (FZ[0] >= 20) & (FZ[0] < 190) & (FZ[1] >= 210) & (FZ[1] < 450)
if argv.get('bfan') == '1':   # долен 140 мм вентилатор на вход под задната част на долния Strix
    m = (FZ[2] < 1) & (FZ[0] >= 30) & (FZ[0] < 170) & (FZ[1] >= 210) & (FZ[1] < 350)
    openb[2] &= ~m; fixed[2] |= m; fixval[2][m] = 1.2
if argv.get('psuup') == '1':  # вентилаторът на PSU гледа нагоре: смуче въздух от кутията, изхвърля отзад
    m = (FZ[0] >= 35) & (FZ[0] < 155) & (FZ[1] >= 38) & (FZ[1] < 158) & (np.abs(FZ[2] - 90) < 1)
    fixed[2] |= m; fixval[2][m] = -1.0

# Turbo всмукване: S3 - долното лице при вентилатора, S1 - горното (долното е запушено от S3)
def turbo_intake(cells, side):
    ks = np.where(cells.any(axis=(0, 1)))[0]
    k = ks.min() if side == 'bottom' else ks.max() + 1    # индекс на Z-лицето
    m = np.zeros(shapes[2], bool)
    xsel = (xc >= 20) & (xc < 100); ysel = (yc >= 170) & (yc < 250)
    m[np.ix_(xsel, ysel, [k])] = True
    v = 1.4 if side == 'bottom' else -1.4
    return m, v
for cells, side, name in ((t3, 'bottom', 'Turbo S3'), (t1, 'top', 'Turbo S1')):
    m, v = turbo_intake(cells, side)
    fixed[2] |= m; fixval[2][m] = v
    objects[name + '_intake'] = m

# фиксирани лица без съседна флуидна клетка -> отпадат
for ax in range(3):
    p = np.pad(~solid, [(1, 1) if a == ax else (0, 0) for a in range(3)])
    lo = [slice(None)] * 3; lo[ax] = slice(0, -1); hi = [slice(None)] * 3; hi[ax] = slice(1, None)
    valid = p[tuple(lo)] | p[tuple(hi)]
    fixed[ax] &= valid; openb[ax] &= valid

# лица, затворени от твърди тела
def closed_faces():
    c = [np.zeros(s, bool) for s in shapes]
    sp_ = np.pad(solid, 1, constant_values=True)  # извън домейна = затворено, освен ако е fixed/open
    a = sp_[:-1, 1:-1, 1:-1]; b = sp_[1:, 1:-1, 1:-1]; c[0] = a | b
    a = sp_[1:-1, :-1, 1:-1]; b = sp_[1:-1, 1:, 1:-1]; c[1] = a | b
    a = sp_[1:-1, 1:-1, :-1]; b = sp_[1:-1, 1:-1, 1:]; c[2] = a | b
    for i in range(3):
        c[i] &= ~fixed[i]
        c[i] &= ~openb[i]
    return c
closed = closed_faces()
free = [~closed[i] & ~fixed[i] for i in range(3)]

# ---------------- Поасон (проекция) ----------------
fluid = ~solid
idx = -np.ones((NX, NY, NZ), int); idx[fluid] = np.arange(fluid.sum())
N = fluid.sum()
rows, cols, vals = [], [], []
diag = np.zeros(N)
hs = [dx, dy, dz]
for ax in range(3):
    h2 = hs[ax] ** 2
    F = free[ax]
    sl_lo = [slice(None)] * 3; sl_hi = [slice(None)] * 3
    n = shapes[ax][ax]
    for f in range(n):
        pass
# векторизирано: за всяко свободно лице между клетки a (долна) и b (горна)
for ax in range(3):
    h2 = hs[ax] ** 2
    F = free[ax]
    n = shapes[ax][ax]
    inner = [slice(None)] * 3; inner[ax] = slice(1, n - 1)
    Fi = F[tuple(inner)]
    lo = [slice(None)] * 3; lo[ax] = slice(0, n - 2)
    hi = [slice(None)] * 3; hi[ax] = slice(1, n - 1)
    ia = idx[tuple(lo)][Fi]; ib = idx[tuple(hi)][Fi]
    ok = (ia >= 0) & (ib >= 0)
    ia, ib = ia[ok], ib[ok]
    rows += [ia, ib]; cols += [ib, ia]; vals += [np.full(len(ia), 1 / h2)] * 2
    np.add.at(diag, ia, -1 / h2); np.add.at(diag, ib, -1 / h2)
    # гранични отворени лица (Дирихле p=0)
    for f, cidx in ((0, 0), (n - 1, n - 2)):
        s = [slice(None)] * 3; s[ax] = f
        cs = [slice(None)] * 3; cs[ax] = cidx
        Ob = openb[ax][tuple(s)]
        ic = idx[tuple(cs)][Ob]
        ic = ic[ic >= 0]
        np.add.at(diag, ic, -1 / h2)
diag -= 1e-6
A = sp.csc_matrix((np.concatenate(vals + [diag]), (np.concatenate(rows + [np.arange(N)]), np.concatenate(cols + [np.arange(N)]))), shape=(N, N))
t0 = time.time()
LU = spla.splu(A)
print(f'cells {N}, LU {time.time()-t0:.1f}s', flush=True)

def divergence(U, V, Wf):
    return (np.diff(U, axis=0) / dx + np.diff(V, axis=1) / dy + np.diff(Wf, axis=2) / dz)

def project(U, V, Wf):
    for ax, Fa in enumerate((U, V, Wf)):
        Fa[closed[ax]] = 0; Fa[fixed[ax]] = fixval[ax][fixed[ax]]
    d = divergence(U, V, Wf)[fluid]
    phi = np.zeros((NX, NY, NZ)); phi[fluid] = LU.solve(d)
    pp = [np.pad(phi, [(1, 1) if a == ax else (0, 0) for a in range(3)]) for ax in range(3)]
    for ax, Fa in enumerate((U, V, Wf)):
        g = np.diff(pp[ax], axis=ax) / hs[ax]
        Fa[free[ax]] -= g[free[ax]]
    return U, V, Wf

# ---------------- адвекция ----------------
def sample(Fa, ax, P):
    off = [-.5, -.5, -.5]; off[ax] = 0.0
    c = [P[i] / (hs[i] * 1000) * 1 + off[i] for i in range(3)]    # P в мм
    return map_coordinates(Fa, c, order=1, mode='nearest')

def vel_at(U, V, Wf, P):
    return [sample(U, 0, P), sample(V, 1, P), sample(Wf, 2, P)]

face_pos = []
for ax in range(3):
    g = face_ctr(ax); face_pos.append(np.array([g[0].ravel(), g[1].ravel(), g[2].ravel()]))
cell_pos = np.array([XC.ravel(), YC.ravel(), ZC.ravel()])

def backtrace(U, V, Wf, P, dt):
    v1 = vel_at(U, V, Wf, P)
    Pm = P - 0.5 * dt * 1000 * np.array(v1)
    v2 = vel_at(U, V, Wf, Pm)
    P0 = P - dt * 1000 * np.array(v2)
    P0[0] = np.clip(P0[0], 0, W); P0[1] = np.clip(P0[1], 0, D); P0[2] = np.clip(P0[2], 0, H)
    return P0

def advect_vel(U, V, Wf, dt):
    out = []
    for ax, Fa in enumerate((U, V, Wf)):
        P0 = backtrace(U, V, Wf, face_pos[ax], dt)
        out.append(sample(Fa, ax, P0).reshape(shapes[ax]))
    return out

# топлинни гранични условия: призрачен слой с 25 °C на входовете
ghost_in = np.zeros((NX + 2, NY + 2, NZ + 2), bool)
gi = ghost_in
gi[1:-1, -1, 1:-1] |= fixed[1][:, -1, :] & (fixval[1][:, -1, :] < 0)
gi[1:-1, 0, 1:-1] |= openb[1][:, 0, :]
gi[1:-1, 1:-1, 0] |= openb[2][:, :, 0]

def advect_T(T, U, V, Wf, dt):
    Tp = np.pad(T, 1, mode='edge'); Tp[ghost_in] = T_AMB
    P0 = backtrace(U, V, Wf, cell_pos, dt)
    c = [P0[i] / (hs[i] * 1000) - .5 + 1 for i in range(3)]
    return map_coordinates(Tp, c, order=1, mode='nearest').reshape(T.shape)

def fill_solid(T):
    # твърдите клетки = средното на флуидните съседи (адиабатна стена)
    Tp = np.pad(np.where(fluid, T, 0), 1); Fp = np.pad(fluid.astype(float), 1)
    s = sum(np.roll(Tp, sh, ax) for ax in range(3) for sh in (1, -1))[1:-1, 1:-1, 1:-1]
    c = sum(np.roll(Fp, sh, ax) for ax in range(3) for sh in (1, -1))[1:-1, 1:-1, 1:-1]
    T = T.copy(); m = solid & (c > 0); T[m] = s[m] / c[m]; T[solid & (c == 0)] = T_AMB
    return T

def face_mask_from_cells(cm, ax):
    p = np.pad(cm, [(1, 1) if a == ax else (0, 0) for a in range(3)])
    lo = [slice(None)] * 3; lo[ax] = slice(0, -1)
    hi = [slice(None)] * 3; hi[ax] = slice(1, None)
    return p[tuple(lo)] | p[tuple(hi)]

por_faces = [face_mask_from_cells(porous, ax) for ax in range(3)]
fan_faces = []
for m, axn, tgt in fanreg:
    ax = 'xyz'.index(axn)
    fm = np.zeros(shapes[ax], bool)
    inner = face_mask_from_cells(m, ax)
    p = np.pad(m, [(1, 1) if a == ax else (0, 0) for a in range(3)])
    lo = [slice(None)] * 3; lo[ax] = slice(0, -1); hi = [slice(None)] * 3; hi[ax] = slice(1, None)
    fm = p[tuple(lo)] & p[tuple(hi)]
    fan_faces.append((ax, fm & free[ax], tgt))

# ---------------- цикъл ----------------
U = np.zeros(shapes[0]); V = np.zeros(shapes[1]); Wf = np.zeros(shapes[2])
T = np.full((NX, NY, NZ), T_AMB)
dt = 0.01; STEPS = int(argv.get('steps', 900)); AVG_FROM = STEPS - 250
K_DRAG = 25.0; ALPHA = 1e-3
acc_T = np.zeros_like(T); acc_U = [np.zeros(s) for s in shapes]; nacc = 0
t0 = time.time()
for step in range(STEPS):
    U, V, Wf = advect_vel(U, V, Wf, dt)
    F = [U, V, Wf]
    for ax in range(3):
        F[ax][por_faces[ax]] /= (1 + K_DRAG * dt)
    for ax, fm, tgt in fan_faces:
        F[ax][fm] += (tgt - F[ax][fm]) * 0.5
    U, V, Wf = project(*F)
    T = advect_T(T, U, V, Wf, dt)
    Tp = np.pad(T, 1, mode='edge')
    lap = sum((np.roll(Tp, 1, a) - 2 * Tp + np.roll(Tp, -1, a)) / hs[a] ** 2 for a in range(3))[1:-1, 1:-1, 1:-1]
    T = T + dt * (ALPHA * lap * fluid + heat)
    T = fill_solid(T)
    if step >= AVG_FROM:
        acc_T += T; nacc += 1
        for a in range(3): acc_U[a] += F[a] if False else (U, V, Wf)[a]
    if step % 100 == 0:
        print(f'step {step}  Tmax {T[fluid].max():.1f}  mean {T[fluid].mean():.1f}  {time.time()-t0:.0f}s', flush=True)

T = acc_T / nacc; U, V, Wf = [a / nacc for a in acc_U]
np.savez_compressed(f'sim_{SCEN}.npz', T=T, U=U, V=V, W=Wf, solid=solid, porous=porous,
                    dims=np.array([W, D, H]), n=np.array([NX, NY, NZ]))

# ---------------- отчет ----------------
def ring(m):
    """флуидни клетки около маска (за входна температура)"""
    r = np.zeros_like(m)
    for ax in range(3):
        for s in (1, -1): r |= np.roll(m, s, ax)
    return r & ~m & ~solid & ~porous

rep = {}
# входна температура на всеки компонент
def mean_T(m): return float(T[m].mean()) if m.any() else float('nan')
for name in ('Turbo S1', 'Turbo S3'):
    fm = objects[name + '_intake']
    ks = np.where(fm.any(axis=(0, 1)))[0][0]
    cells = np.zeros_like(solid)
    xs, ys = np.where(fm[:, :, ks])
    for k in (ks - 1, ks):
        if 0 <= k < NZ:
            c = np.zeros_like(solid); c[xs, ys, k] = True; cells |= c & ~solid
    rep[name] = dict(intake=mean_T(cells))
sm = objects['Strix долу (S7→сл.9)']
ks = np.where(sm.any(axis=(0, 1)))[0].min()
below = np.zeros_like(solid); below[:, :, ks - 1] = sm[:, :, ks]
rep['Strix долу (S7→сл.9)'] = dict(intake=mean_T(below & ~solid), core=mean_T(sm & porous))
svm = objects['Strix вертикален (S5)']
js = np.where(svm.any(axis=(0, 2)))[0]
jf = js.min() - 1 if flip else js.max() + 1
front = np.zeros_like(solid); front[:, jf, :] = svm[:, js.max() if not flip else js.min(), :]
rep['Strix вертикален (S5)'] = dict(intake=mean_T(front & ~solid), core=mean_T(svm & porous))
for n in ('CPU1', 'CPU2'):
    m = objects[n]; js = np.where(m.any(axis=(0, 2)))[0]
    f = np.zeros_like(solid); f[:, js.max() + 1, :] = m[:, js.max(), :]
    rep[n] = dict(intake=mean_T(f & ~solid), core=mean_T(m))
# потоци
inflow = -(fixval[1][fixed[1] & (fixval[1] < 0) & (np.arange(NY + 1)[None, :, None] == NY)]).sum() * dx * dz
fl_open_rear = (V[:, 0, :][openb[1][:, 0, :]]).sum() * dx * dz
fl_open_bottom = (Wf[:, :, 0][openb[2][:, :, 0]]).sum() * dx * dy
rep['_flows_m3s'] = dict(front_in=float(inflow), open_bottom_in=float(fl_open_bottom), open_rear_slots_in=float(fl_open_rear))
# горещи зони: свободен въздух (не в радиатор) над прага
air = fluid & ~porous
thr = float(np.percentile(T[air], 95))
lab, nl = label(air & (T > max(thr, T_AMB + 8)))
spots = []
for i in range(1, nl + 1):
    m = lab == i
    if m.sum() < 4: continue
    kmax = np.unravel_index(np.argmax(np.where(m, T, -1)), T.shape)
    spots.append(dict(cells=int(m.sum()), Tmax=float(T[kmax]), Tmean=float(T[m].mean()),
                      at_mm=[float(xc[kmax[0]]), float(yc[kmax[1]]), float(zc[kmax[2]])],
                      bbox_mm=[float(XC[m].min()), float(XC[m].max()), float(YC[m].min()), float(YC[m].max()), float(ZC[m].min()), float(ZC[m].max())]))
spots.sort(key=lambda s: -s['Tmax'])
rep['_hotspots'] = spots[:8]
rep['_air'] = dict(mean=float(T[air].mean()), p95=thr, max=float(T[air].max()))
# мъртви зони: бавен въздух
uc = np.sqrt(((U[1:] + U[:-1]) / 2) ** 2 + ((V[:, 1:] + V[:, :-1]) / 2) ** 2 + ((Wf[:, :, 1:] + Wf[:, :, :-1]) / 2) ** 2)
rep['_slow_air_fraction'] = float((uc[air] < 0.1).mean())
json.dump(rep, open(f'report_{SCEN}.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(rep, ensure_ascii=False, indent=1))
