# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "manifold3d==3.3.2"]
# ///
"""Каретка с двумя колёсами для верхней корзины посудомоечной машины Electrolux, деталь 4055512018.
Крючок со сплошным хвостовиком держит печатный поперечный штифт с защёлкой.
Каретка печатается стоя, и слои у неё идут поперёк. Литой язычок крючка так из ASA ломался по слою, поэтому
крючок отдельный: он печатается на боку, и слои у него идут вдоль язычка. В файле для печати каретка,
крючок, штифт и два ролика.
Все размеры в мм. X — вдоль детали (0 = скруглённый конец, дальше к крючку),
Y — поперёк (0 = середина), Z — по толщине (0 = задняя плоскость, плюс — к колёсам).

Как стоит в машине: вертикально, крючком вверх. Крючок надет на горизонтальную проволоку корзины,
пары стенок (усики) держат проволоку, направляющая проходит между колёсами.

uv run carrier.py                 -> для печати: electrolux-4055512018-wheel-carrier.3mf,
                                     каретка, крючок, штифт и два ролика, у каждой детали подложка,
                                     у каретки ещё распорки и опоры: слайсерная поддержка не нужна
uv run carrier.py --bed           -> сцена для картинки стола: подложки, распорки и опоры другим цветом, не для печати
uv run carrier.py --test          -> верх с замком, крючок, штифт и три посадки нижних клипс
uv run carrier.py --section       -> разрез замка через штифт и проволоку для иллюстрации
uv run carrier.py --clip          -> разрез нижней клипсы через опору проволоки
uv run carrier.py --key           -> поперечное сечение через ножки и головку штифта
uv run carrier.py --filled        -> сцена для картинки: деталь, колёса, проволока, не для печати
uv run carrier.py --pose back     -> положение: print — стоя на скруглённом торце (по умолчанию),
                                     wheels — колёсами вверх, back — спинкой вверх
Сборка проверена через uv с Python 3.13. В manifold3d 3.5 нет FillRule.EvenOdd.
"""
import sys
import zipfile
import numpy as np
from manifold3d import Manifold, Mesh64, CrossSection, FillRule, JoinType

# ---------- параметры: сняты с фото детали по рулетке, штангенциркулем не проверялись ----------
L_PLATE = 80.5                 # длина пластины без язычка и крючка
L_TOTAL = 91.0                 # длина вместе с крючком
W = 42.0                       # ширина пластины
T_RIM = 5.0                    # толщина пластины по краю
RIM = 1.4                      # толщина рёбер и бортика с обратной стороны
CORNER_R = 8.0                 # скругление углов со стороны скруглённого конца
POCKET_D = 3.2                 # глубина ячеек между рёбрами

PLATEAU_IN = 0.8               # площадка со стороны колёс: отступ от края
PLATEAU_T = 3.3                # и высота над краем
PLATEAU_END = 78.0             # где она заканчивается по длине
AXLE_CLEAR_D = 20.0            # круглый вырез в площадке вокруг оси

AXLE_X = (13.0, 60.0)          # оси колёс от скруглённого конца; между ними 47 мм
AXLE_D = 8.4                   # диаметр оси под отверстие колеса
AXLE_FLAT = 0.4                # низ оси срезан плоско на столько. Ось печатается лёжа: у круглой низ начинается двумя
                               # нитями 0.4 мм по бокам прорези, они задираются, и сопло сбивает деталь. Ролик крутится
                               # по остальной окружности и следа от опоры не касается
AXLE_TOP = 21.5                # торец оси от задней плоскости
AXLE_HOLE_D = 3.4              # сквозное отверстие в оси
SLIT_W, SLIT_L = 1.6, 9.0      # прорезь в оси: ширина и глубина от торца
BARB_D, BARB_H = 9.4, 1.5      # защёлка на конце оси: диаметр и высота
SEAT_Z = T_RIM + PLATEAU_T + 1.5   # отсюда начинается колесо
CONE_D0, CONE_D1 = 15.0, 10.0  # конус в основании оси
FIN_T, FIN_R = 1.4, 8.5        # четыре ребра вокруг конуса: толщина и вылет
DISH_D, DISH_RING_D, DISH_DEPTH = 15.6, 18.6, 6.5   # чаша за осью с обратной стороны

LIP_T = 1.4                    # толщина язычка над гнездом, как на оригинале: на неё ложится проволока
LIP_DROP = 8.4                 # конец загиба со стороны колёс, от задней плоскости
LIP_RETURN = 1.8               # носик загнут обратно к каретке (раньше 0.8)
LIP_START, LIP_TIP = 5.8, 7.6  # начало внутреннего скоса и вершина носика по Z
WIRE_CH = 1.05                 # фаска напротив носика для заведения проволоки под углом
HOOK_R = 1.6                   # внутренний радиус крючка

# Сплошной хвостовик и две стенки гнезда прошиты насквозь поперечным штифтом.
HOOK_W = 22.0                  # ширина крючка (литой язычок 27 мм): по бокам паза нужны стенки
HOOK_BACK = 3.4                # наращивание со стороны корзины. Со стороны проволоки плоскость осталась на Z = 1.4
TOP_X = 84.8                   # торец каретки: здесь кончаются стенки верхней пары, отсюда выходит крючок
SOCKET_X0 = 68.0               # гнездо в каретке: сплошной блок до торца. Скос начинается сразу за чашей верхней оси,
                               # чтобы к дну паза стенка сзади набрала полную толщину
SLOT_X0 = 73.2                 # дно паза за скосом, с запасом стенки до чаши оси
SOCKET_FRONT_Y = 15.4          # блок со стороны колёс: до наружной грани внутренней стенки верхней пары
SOCKET_BACK_Y = 12.7           # до внутренней стенки верхней клипсы оставляем 0.7 мм для изгиба
SOCKET_BACK = 5.6              # сзади за пазом остаётся 2.05 мм пластика
FIT_Z, FIT_Y = 0.15, 0.2       # зазор хвостовика на сторону
TONGUE_CH = 0.9                # заходная фаска паза
TAIL_X = SLOT_X0               # для совмещения окон вставляем крючок до дна
KEY_X = 78.4                   # середина прямоугольного канала, от скруглённого торца
KEY_T, KEY_W = 3.6, 6.6        # толщина по X, ширина по Y. Штифт идёт от спинки к колёсам
KEY_FIT = 0.2                  # на сторону между штифтом и окном
KEY_HEAD = 1.6                 # толщина головки на спинке
KEY_BEAM = 1.55                # толщина каждой упругой ножки
KEY_TOOTH = 0.95               # вылет зуба наружу
KEY_FACE = T_RIM + PLATEAU_T   # плоская площадка под защёлками
KEY_STOP = KEY_FACE + 0.3      # плечики выходят за площадку на 0.3 мм
KEY_TIP = KEY_STOP + 2.4       # конец скоса
KEY_ROOT = -SOCKET_BACK + 2.2  # середина круглого конца прорези
KEY_COLOR = "#a54432"
TEST_X = 69.5                  # пробник: верх каретки от этого места до торца, за чашей верхней оси
TEST_LOW = (13.5, 38.0)        # второй срез пробника с обеими нижними клипсами

# Усики: четыре пары стенок. Зацепы стоят на обеих стенках пары и смотрят навстречу друг другу.
# Литые усики в FDM не работают: стенка 1.2 мм и зазор 1.2 мм ломаются ещё при установке.
# Здесь стенки толще, а сквозные окна и полукруглые прорези стоят как на оригинале.
# Нижняя пара выше и длиннее оригинала. На короткой паре проволока ложилась на поперечное ребро и не доходила
# до места под зацепами, стенки оставались разведёнными, и проволока выскакивала.
CLIP_X = (17.0, 35.0)          # пара стенок у скруглённого конца: от и до по длине
WINDOW_X = (17.0, 27.0)        # сквозное отверстие: как на оригинале
CLIP_H = 8.0                   # вернули высоту до удлинения. Ширина входа осталась прежней
TOOTH_GAP = 1.8                # вход между встречными зубьями
LOW_D = 3.3                    # номинал для полной каретки. По пробнику можно выбрать другой
LOW_SIZES = (3.0, 3.3, 3.6)   # снизу одна, две или три лунки на стороне осей
SEAT_W = 2.2                   # ширина опоры между стенками, без перемычки между ними
SEAT_PLAY = 0.08               # осевой запас от опоры до зубьев по толщине проволоки
RIB_Y = (14.2, 15.4)           # продольное ребро
INNER_Y = 13.4                 # внутренняя стенка пары: от INNER_Y до RIB_Y[1], 2.0 мм
OUTER_Y = 19.2                 # наружная стенка пары: от OUTER_Y до края, 1.8 мм
WIRE_NOM = 3.0                 # диаметр проволоки у пары возле крючка: оценка, штангенциркулем не мерили
FLAP_SNAP = 0.2                # насколько зазор между её зацепами меньше проволоки: она рядом с крючком и почти не гнётся
FLAP_BARBS = True              # зацепы у пары возле крючка
BARB_GAP = 4.8                 # верхний упор с запасом для проволоки, лежащей на поперечном ребре STUB_H
NOTCH_W, NOTCH_D = 2.2, 1.9    # полукруглые прорези по бокам наружной стенки: ширина и глубина
SLOPE_Z = NOTCH_D - NOTCH_W / 2   # отсюда нижний по печати угол стенки идёт под 45°, чтобы не нужна была поддержка
FLOOR_Z = POCKET_D             # дно ячеек: сюда доходит утолщение внутренней стенки
WINDOW_Y = (14.9, 19.3)        # отверстие со стороны колёс: закрытое, вокруг него площадка, как на оригинале
FLAP_X = (81.5, 84.8)          # пара у крючка: где стоят зацепы
FLAP_H = (6.9, 6.5)            # высота у основания скоса и у торца. Оставляем плавный заход за зуб
STUB_X = (69.6, 71.0)          # низкая поперечная стенка перед ячейкой у крючка
STUB_H = 1.8
TIE_X = (44.6, 45.4)           # тонкая перемычка поперёк бокового канала
RING_X = 37.0                  # кольцо посередине спинки
RING_D, RING_HOLE_D = 7.5, 4.6 # его наружный диаметр и отверстие
PIN_X = (25.7, 48.6, 71.8)     # следы от выталкивателей на центральном ребре
PIN_D = 2.2

# Буква F со стороны колёс. На оригинале две одинаковые буквы: вторая сдвинута, а не отзеркалена.
# Размеры сняты с фото оригинала рядом с пробной печатью, масштаб взят по ней.
F_X0, F_L = 33.4, 12.5         # начало от скруглённого конца и длина буквы
F_Y = (2.1, -10.1)             # край каждой буквы со стороны длинной перекладины
F_W, F_STEM = 6.5, 3.1         # ширина буквы и толщина её стойки
F_TOOTH, F_TOOTH_X = 1.4, (4.5, 6.85)   # короткая перекладина: вылет и где стоит от начала буквы
F_FOOT_L = 3.35                # длинная перекладина: ширина
F_H = 0.3                      # высота рельефа: как на пробной печати, там буквы хорошо читаются
RIB_X = (23.0, 50.0)           # продольное ребро между колёсами, от выреза до выреза

# ролик: контур снят с фото, отверстие подогнано под напечатанную ось
WHEEL_D, WHEEL_RIM_H, WHEEL_HUB_D, WHEEL_HUB_H = 25.0, 7.0, 13.7, 5.0
WHEEL_BORE_D = AXLE_D + 0.5    # отверстие: зазор, чтобы ролик свободно крутился
WHEEL_CBORE_D = BARB_D + 1.2   # выборка на торце под защёлку оси
WHEEL_CBORE_H = 2.3            # её глубина; остаётся осевой люфт около 0.5 мм
WHEEL_PRINT_X = 47.0           # где ролики лежат на столе: в стороне от каретки,
WHEEL_PRINT_Y = 40.0           # подложки соседних деталей не ближе PAD_GAP друг к другу

# Подложки: кольцо в один первый слой вокруг пятна каждой детали на столе, после печати отрывается, как кайма.
# Без них сопло цепляет деталь и срывает со стола.
PAD_W_BODY = 12.0             # у каретки: столько вокруг всего, что стоит на столе, вместе с распорками
PAD_W = 8.0                   # у крючка, штифта, роликов и пробных деталей
PAD_H = 0.25                  # толщина: только первый слой
PAD_GAP = 2.0                 # между подложками соседних деталей: не сливаются

# Распорки: каретка стоит на торце 5 × 28 мм при высоте 85 мм. Подложка в один слой гнётся как плёнка: толчок сопла
# наверху отдирает её от стола с края, какой бы широкой она ни была. Треугольные распорки стоят на той же подложке,
# держатся за каретку перемычками и передают толчок на всю её площадь. После печати выламываются.
BRACE_T = 3.0                 # толщина
BRACE_GAP = 0.5               # зазор до каретки, его перекрывают перемычки
BRACE_NECK = (1.2, 1.0)       # перемычка: ширина и высота
BRACE_FRONT = (12.5, 26.0, 50.0, (3.0, 14.0, 25.0, 36.0, 46.0))   # со стороны колёс, пара: место по Y, вынос по столу, высота, перемычки
BRACE_BACK = (0.0, 30.0, 54.0, (4.2, 25.7, 34.0, 48.6))           # со спинки, одна: перемычки на кольцах и следах выталкивателей
BRACE_SIDE = (3.9, 26.0, 56.0, (10.0, 30.0, 41.0, 52.0))          # по бокам, пара: вместо Y место по толщине каретки

# Опоры: каретка печатается стоя, и под осями, под площадкой у стола и под поперечной стенкой STUB_X нужна опора.
# Дерево слайсера не годится: ствол 60-80 мм высотой стоит на пятачке 4-12 мм, и из ASA его срывает со стола.
# Поэтому опоры часть модели. Они либо стоят на подложке каретки и невысокие, либо растут под 45° из самой каретки
# и стола не касаются. После печати выламываются. Остальные нависания - мостики до 8 мм или 45°, им опора не нужна.
SUP_GAP = 0.2                 # зазор под тем, что опора держит: один слой
SUP_SIDE = 0.4                # зазор между опорой и кареткой сбоку
SUP_W = 6.0                   # ширина опоры под осью: шире её срезанного низа и защёлки на конце
SUP_CONE_W = 10.0             # ширина опоры под конусом: его низ нависает под 65°
SUP_NECK_W = 1.1              # шейки, на которых опора верхней оси держится за площадку: ширина
SUP_NECK_L = (3.0, 2.0)       # и длина нижних и верхних
SUP_RIDGE, SUP_GROOVE, SUP_GROOVE_H = 1.2, 0.8, 0.4   # верх опоры под осью: гребни и канавки между ними, глубина канавок
SUP_HOLD = ((16.4, 0.5), (20.7, 0.8))   # где опора приварена к оси без зазора: место и длина вдоль оси. Держит её конец

# только для картинки: проволока корзины, направляющая
WIRE_D = LOW_D                 # диаметр для иллюстрации
WIRE_Y = (RIB_Y[1] + OUTER_Y) / 2   # середина канала для каждой вертикальной проволоки
RAIL_H = 20.0                  # направляющая между колёсами
BODY_COLOR, WHEEL_COLOR, WIRE_COLOR, RAIL_COLOR = None, "#5d636e", "#d9822b", "#8d99a8"
TEAR_COLOR = "#d9822b"         # то, что после печати отламывают

HOOK_X = L_TOTAL - LIP_T - HOOK_R   # центр крючка


def rrect(x0, y0, w, h, r, z0, z1):
    """Скруглённый прямоугольник, выдавленный от z0 до z1."""
    r = min(r, w / 2 - 0.01, h / 2 - 0.01)
    cs = (CrossSection.square([w - 2 * r, h - 2 * r]).translate([r, r])
          .offset(r, JoinType.Round, circular_segments=48))
    return Manifold.extrude(cs, z1 - z0).translate([x0, y0, z0])


def box(x0, y0, z0, x1, y1, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl(x, y, z0, z1, d, d1=None):
    h = z1 - z0
    return Manifold.cylinder(h, d / 2, (d1 if d1 is not None else d) / 2, circular_segments=64).translate([x, y, z0])


def extrude_xz(points, y0, y1):
    """Контур в координатах (x, z), вытянутый вдоль Y от y0 до y1."""
    cs = CrossSection([points], FillRule.EvenOdd)
    return Manifold.extrude(cs, y1 - y0).rotate([90, 0, 0]).translate([0, y1, 0])


def extrude_yz(points, x0, x1):
    """Контур в координатах (y, z), вытянутый вдоль X от x0 до x1."""
    cs = CrossSection([points], FillRule.EvenOdd)
    return Manifold.extrude(cs, x1 - x0).rotate([90, 0, 90]).translate([x0, 0, 0])


def both(m):
    """Деталь симметрична поперёк: то же самое с другой стороны."""
    return m + m.mirror([0, 1, 0])


def barb(y_root, sign, x0, x1, tip_z, depth, stop=BARB_GAP, rise=0.2):
    """Зацеп на стенке: со стороны пластины упор, с другой длинный скос для заезда."""
    body = extrude_yz([(y_root, -stop), (y_root + sign * depth, -stop - rise), (y_root, tip_z)], x0, x1)
    d = 1.5 * depth    # нижний по печати торец скошен под 45°, чтобы висеть не над пустотой
    wedge = CrossSection([[(x0 - 0.05, y_root), (x0 + d, y_root + sign * d), (x0 - 0.05, y_root + sign * d)]], FillRule.EvenOdd)
    return body - Manifold.extrude(wedge, 12).translate([0, 0, -11])


def notch(x0, x1, y0, y1, d=NOTCH_D):
    """Прорезь с полукруглым дном, идущая вдоль Y."""
    r = (x1 - x0) / 2
    return (box(x0, y0, -1, x1, y1, d - r)
            + Manifold.cylinder(y1 - y0, r, circular_segments=32).rotate([-90, 0, 0])
            .translate([x0 + r, y0, d - r]))


def wall(y0, y1, x_tip0, x_tip1, tip_z0, tip_z1):
    """Стенка клипсы. Нижний по печати край идёт под 45°, поэтому поддержка не нужна."""
    apex = x_tip0 - tip_z0 - FLOOR_Z
    pts = [(apex, T_RIM), (x_tip1, T_RIM), (x_tip1, -tip_z1), (x_tip0, -tip_z0), (apex, FLOOR_Z)]
    return extrude_xz(pts, y0, y1)


def letter_f(y0):
    """Буква F, если смотреть со стороны колёс крючком вверх. y0 — край со стороны длинной перекладины."""
    y1, ys = y0 + F_W, y0 + F_W - F_STEM
    yt = ys - F_TOOTH
    x0, x1 = F_X0, F_X0 + F_L
    return [(x0, ys), (x0, y1), (x1, y1), (x1, y0), (x1 - F_FOOT_L, y0), (x1 - F_FOOT_L, ys),
            (x0 + F_TOOTH_X[1], ys), (x0 + F_TOOTH_X[1], yt), (x0 + F_TOOTH_X[0], yt), (x0 + F_TOOTH_X[0], ys)]


def back_cells():
    """Ячейки между рёбрами с обратной стороны."""
    rows = ((RIB_Y[1], W / 2 - RIM, ((1.0, 15.4), (28.6, TIE_X[0]), (TIE_X[1], STUB_X[0]), (STUB_X[1], 79.6))),
            (9.8, RIB_Y[0], ((1.0, 12.5), (14.0, 36.0), (38.0, 62.0), (63.5, 79.6))),
            (0.7, 8.9, ((1.0, 36.0), (38.0, 79.6))))
    cells = None
    for y0, y1, spans in rows:
        for x0, x1 in spans:
            c = rrect(x0, y0, x1 - x0, y1 - y0, 1.0, -1, POCKET_D)
            cells = c if cells is None else cells + c
    inner = rrect(RIM, -W / 2 + RIM, 2 * L_PLATE, W - 2 * RIM, CORNER_R - RIM, -2, POCKET_D + 1)
    cells = both(cells) ^ inner
    for x in AXLE_X:
        cells = cells - cyl(x, 0, -2, POCKET_D + 1, DISH_RING_D)
    return cells - cyl(RING_X, 0, -2, POCKET_D + 1, RING_D)


def axle_low(x):
    """Низ оси по печати: плоскость среза."""
    return x - AXLE_D / 2 + AXLE_FLAT


def axle(x):
    """Ось: круглая, снизу по печати плоский срез, с конусом и четырьмя рёбрами в основании и защёлкой на конце."""
    fin = extrude_xz([(-FIN_R, T_RIM - 0.5), (FIN_R, T_RIM - 0.5), (FIN_R, T_RIM), (CONE_D1 / 2, SEAT_Z), (-CONE_D1 / 2, SEAT_Z),
                      (-FIN_R, T_RIM)], -FIN_T / 2, FIN_T / 2)
    return (cyl(x, 0, T_RIM - 0.5, SEAT_Z, CONE_D0, CONE_D1)
            + fin.translate([x, 0, 0]) + fin.rotate([0, 0, 90]).translate([x, 0, 0])
            + (cyl(x, 0, T_RIM, AXLE_TOP, AXLE_D)
               + cyl(x, 0, AXLE_TOP - BARB_H, AXLE_TOP - 0.7, AXLE_D, BARB_D)
               + cyl(x, 0, AXLE_TOP - 0.7, AXLE_TOP, BARB_D, AXLE_D - 0.4)
               - box(x - BARB_D, -BARB_D, SEAT_Z, axle_low(x), BARB_D, AXLE_TOP + 1)))


def hook_pts():
    """Контур крючка (x, z): хвостовик и язычок одной полосой, у конца загиб к колёсам вокруг проволоки.
    Снаружи загиб обходит наращивание дугой, гнездо под проволоку как на оригинале."""
    r, c = HOOK_R, (HOOK_X, LIP_T + HOOK_R)
    r_out = r + LIP_T + HOOK_BACK
    a_end = np.arcsin((L_TOTAL - HOOK_X) / r_out)
    outer = [(c[0] + r_out * np.sin(a), c[1] - r_out * np.cos(a)) for a in np.linspace(0, a_end, 14)]
    arc_in = [(c[0] + r * np.sin(a), c[1] - r * np.cos(a)) for a in np.linspace(np.pi / 2, 0, 12)]
    nose = L_TOTAL - LIP_T - LIP_RETURN
    return ([(TAIL_X, -HOOK_BACK)] + outer + [(L_TOTAL, LIP_DROP), (nose + 0.45, LIP_DROP),
                                             (nose, LIP_TIP), (L_TOTAL - LIP_T, LIP_START)]
            + arc_in + [(TAIL_X, LIP_T)])


def key_channel():
    """Одно и то же окно вырезается в обеих стенках каретки и в сплошном хвостовике."""
    a, b = KEY_T / 2 + KEY_FIT, KEY_W / 2 + KEY_FIT
    return box(KEY_X - a, -b, -SOCKET_BACK - 1, KEY_X + a, b, KEY_FACE + 2)


def hook_part():
    """Сплошная полоса. Со стороны стола у хвостовика фаски под расплющивание первого слоя."""
    hw = HOOK_W / 2
    m = extrude_xz(hook_pts(), -hw, hw)
    for z, sg in ((LIP_T, 1), (-HOOK_BACK, -1)):
        m = m - extrude_yz([(-hw - 0.01, z + sg * 0.01), (-hw + 0.4, z + sg * 0.01),
                            (-hw - 0.01, z - sg * 0.4)], 0, TOP_X)
    return m - key_channel()


def cross_key():
    """Штифт в сборке. Ножки пружинят в плоскости печати, вырыв крючка нагружает их поперёк."""
    w, z = KEY_W / 2, -SOCKET_BACK
    r = w - KEY_BEAM
    # От широкой шляпки до концов, затем обратно вдоль скруглённой прорези.
    half = [(0, z - KEY_HEAD), (w + 1.8, z - KEY_HEAD), (w + 1.8, z), (w, z),
            (w, KEY_STOP), (w + KEY_TOOTH, KEY_STOP), (w + KEY_TOOTH, KEY_STOP + 0.55),
            (w - 0.15, KEY_TIP), (r, KEY_TIP)]
    arc = [(r*np.cos(a), KEY_ROOT + r*np.sin(a)) for a in np.linspace(0, -np.pi, 25)]
    pts = half + arc + [(-y, h) for y, h in reversed(half[1:])]
    return extrude_yz(pts, KEY_X - KEY_T / 2, KEY_X + KEY_T / 2)


def key_on_bed(dx, dy):
    """Штифт лежит плашмя, пружины вдоль оси X стола."""
    return cross_key().rotate([0, 90, 0]).translate([dx, dy, KEY_X + KEY_T / 2])


def socket():
    """Гнездо под хвостовик: сплошной блок у торца каретки, сзади выступает за заднюю плоскость. Начинается одним
    скосом 45° от дна ячеек спинки: каретка печатается стоя, и плоский низ блока висел бы над ячейками."""
    front = extrude_xz([(SOCKET_X0 - POCKET_D, POCKET_D), (SOCKET_X0 - POCKET_D, T_RIM), (TOP_X, T_RIM), (TOP_X, 0.0),
                        (SOCKET_X0, 0.0)], -SOCKET_FRONT_Y, SOCKET_FRONT_Y)
    back = extrude_xz([(SOCKET_X0 - 0.2, 0.2), (SOCKET_X0 + SOCKET_BACK, -SOCKET_BACK), (TOP_X, -SOCKET_BACK), (TOP_X, 0.2)],
                      -SOCKET_BACK_Y, SOCKET_BACK_Y)
    return front + back


def slot():
    """Паз до упора. Фаска помогает завести торец хвостовика."""
    hw = HOOK_W / 2 + FIT_Y
    z0, z1, ch = -HOOK_BACK - FIT_Z, LIP_T + FIT_Z, TONGUE_CH
    m = box(SLOT_X0, -hw, z0, TOP_X + 1, hw, z1)
    return m + extrude_xz([(TOP_X - ch, z0), (TOP_X + 0.01, z0 - ch),
                           (TOP_X + 0.01, z1 + ch), (TOP_X - ch, z1)], -hw, hw)


def axle_keepout(x):
    """Место, куда опора оси заходить не должна: ось, конус и нижнее ребро и всё, что над ними. Под ними зазор SUP_GAP
    по высоте печати, по бокам ребра SUP_SIDE. В местах SUP_HOLD зазора под осью нет."""
    g = SUP_GAP

    def down(m):
        return Manifold.batch_hull([m, m.translate([-g, 0, 0])])

    r = FIN_T / 2 + SUP_SIDE
    fin = extrude_xz([(x - FIN_R, T_RIM - 1), (x, T_RIM - 1), (x, SEAT_Z), (x - CONE_D1 / 2, SEAT_Z), (x - FIN_R, T_RIM)], -r, r)
    low = axle_low(x)
    over = box(low - g, -W, SEAT_Z, x, W, AXLE_TOP + 1)
    for z, length in SUP_HOLD:
        over = over - box(low - 2 * g, -W, z, low + 0.05, W, z + length)
    return (down(cyl(x, 0, T_RIM - 0.5, SEAT_Z, CONE_D0, CONE_D1)) + down(cyl(x, 0, SEAT_Z - 0.1, SEAT_Z + g, CONE_D1))
            + down(fin) + over + box(x, -W, T_RIM - 1, x + W, W, AXLE_TOP + 1))


def grooves(x):
    """Канавки в верху опоры под осью: контакт меньше, опора легче отходит. У мест SUP_HOLD канавок нет."""
    cut, low = None, axle_low(x) - SUP_GAP
    for z in np.arange(SEAT_Z + SUP_GAP + SUP_RIDGE, AXLE_TOP - SUP_RIDGE, SUP_RIDGE + SUP_GROOVE):
        if any(z < h + n + 0.3 and z + SUP_GROOVE > h - 0.3 for h, n in SUP_HOLD):
            continue
        c = box(low - SUP_GROOVE_H, -W, z, low + 1, W, z + SUP_GROOVE)
        cut = c if cut is None else cut + c
    return cut


def cradle(x, z_out):
    """Часть опоры внутри круглого выреза, под конусом. Лежит на краю выреза с зазором в один слой и доходит до стенки
    опоры снаружи (z_out), вынимается вместе с ней."""
    r = AXLE_CLEAR_D / 2 - SUP_GAP
    h = SUP_CONE_W / 2
    z_top = T_RIM + PLATEAU_T
    # бока кончаются раньше середины: выше они сужались бы до точек в полмиллиметра
    inner = cyl(x, 0, T_RIM + 2 * SUP_SIDE, z_top, 2 * r) ^ (box(x - r, -h, 0, x - CONE_D1 / 2 - 0.8, h, z_top)
                                                            + box(x - r, -SUP_W / 2, 0, x, SUP_W / 2, z_top))
    return inner + (cyl(x, 0, z_top - 0.1, z_out + 0.1, 2 * r) ^ box(x - r, -SUP_W / 2, 0, x - CONE_D1 / 2 + 1.0, SUP_W / 2, AXLE_TOP))


def supports():
    """Опоры для печати стоя: выламываются после печати. Координаты те же, что у каретки."""
    hw, g = SUP_W / 2, SUP_GAP
    z_top = T_RIM + PLATEAU_T
    # под площадкой у стола: низкая ступенька на подложке
    step = box(0, -14.6, T_RIM + SUP_SIDE, PLATEAU_IN - g, 14.6, z_top)
    # под нижней осью: невысокая стенка на подложке
    x = AXLE_X[0]
    zi, top = z_top + SUP_SIDE, axle_low(x)
    low = box(0, -hw, zi, top + 0.05, hw, AXLE_TOP) + cradle(x, zi)
    low = low - axle_keepout(x) - grooves(x)
    # под верхней осью: растёт из площадки наружу под 45°, за площадку держится четырьмя шейками
    x = AXLE_X[1]
    zi, zo, top = z_top + 0.6 + SUP_SIDE, AXLE_TOP, axle_low(x)     # на площадке ребро RIB_X высотой 0.6, опора проходит над ним
    x_end = top - 3.0                             # низ опоры у конца оси
    x_tip = x_end - (zo - zi)                     # откуда опора начинается
    up = extrude_xz([(x_tip, zi), (x_end, zo), (top + 0.05, zo), (top + 0.05, zi)][::-1], -hw, hw) + cradle(x, zi)
    up = up - axle_keepout(x) - grooves(x)
    edge = x - AXLE_CLEAR_D / 2
    for xn, ln in ((x_tip, SUP_NECK_L[0]), (edge - 0.6 - SUP_NECK_L[1], SUP_NECK_L[1])):
        d = zi - z_top + 0.1
        neck = extrude_xz([(xn - d, z_top - 0.1), (xn + 0.01, zi + 0.01), (xn + ln, zi + 0.01), (xn + ln - d, z_top - 0.1)], 0.9, 0.9 + SUP_NECK_W)
        up = up + both(neck)
    # под поперечной стенкой в боковом желобе: растёт из дна желоба под 45°, держится одной шейкой
    xs = STUB_X[0] - g
    zf = POCKET_D - SUP_SIDE                      # внутренняя грань не касается дна желоба
    x0 = xs - 0.4 - (zf + STUB_H)
    stub = extrude_xz([(x0, zf), (xs - 0.4, -STUB_H), (xs, -STUB_H), (xs, zf)], RIB_Y[1] + 0.6, W / 2 - RIM - 0.6)
    d = SUP_SIDE + 0.1
    stub = stub + extrude_xz([(x0 - d, zf + d), (x0, zf - 0.01), (x0 + 1.2, zf - 0.01), (x0 + 1.2 - d, zf + d)], RIB_Y[1] + 0.6, W / 2 - RIM - 0.6)
    return [("площадка", step), ("нижняя ось", low), ("верхняя ось", up), ("поперечные стенки", both(stub))]


def braces():
    """Распорки: треугольники на подложке вокруг каретки, перемычки заходят в неё на 0.1 мм."""
    t, g, (nw, nh) = BRACE_T / 2, BRACE_GAP, BRACE_NECK
    out = []
    for name, (at, foot, h, necks), face, sign in (("со стороны колёс", BRACE_FRONT, T_RIM + PLATEAU_T, 1),
                                                   ("со спинки", BRACE_BACK, 0.0, -1)):
        z0 = face + sign * g
        m = extrude_xz([(0, z0), (0, z0 + sign * foot), (1.5, z0 + sign * foot), (h, z0 + sign * 3.0), (h, z0)], at - t, at + t)
        for x in necks:
            za, zb = sorted((face - sign * 0.1, z0 + sign * 0.1))
            m = m + box(x, at - nw / 2, za, x + nh, at + nw / 2, zb)
        out.append((name, both(m) if at else m))
    at, foot, h, necks = BRACE_SIDE
    y0 = W / 2 + g
    cs = CrossSection([[(0, y0), (h, y0), (h, y0 + 3.0), (1.5, y0 + foot), (0, y0 + foot)]], FillRule.EvenOdd)
    m = Manifold.extrude(cs, BRACE_T).translate([0, 0, at - t])
    for x in necks:
        m = m + box(x, W / 2 - 0.1, at - nw / 2, x + nh, y0 + 0.1, at + nw / 2)
    out.append(("по бокам", both(m)))
    return out


def stop_depth(diameter):
    """Кромка зуба касается круглой проволоки не на макушке, а в половине зазора от оси."""
    r = diameter / 2
    return STUB_H + r + np.sqrt(r*r - (TOOTH_GAP / 2)**2) + SEAT_PLAY


def low_seat():
    """Упор за сквозным окном поднимается от дна канала под 45°. Стенки остаются раздельными."""
    x0, x1 = WINDOW_X[1] + 0.15, CLIP_X[1] - 0.15
    z = FLOOR_Z + 0.2
    return extrude_xz([(x0, z), (x0 + z + STUB_H, -STUB_H), (x1, -STUB_H), (x1, z)],
                      WIRE_Y - SEAT_W / 2, WIRE_Y + SEAT_W / 2)


def build(diameter=LOW_D):
    plate = (rrect(0, -W / 2, L_PLATE + 2 * CORNER_R, W, CORNER_R, 0, T_RIM)
             - box(L_PLATE, -W, -1, L_PLATE + 3 * CORNER_R, W, T_RIM + 1))
    z_top = T_RIM + PLATEAU_T
    plateau = (rrect(PLATEAU_IN, -W / 2 + PLATEAU_IN, PLATEAU_END, W - 2 * PLATEAU_IN, CORNER_R - PLATEAU_IN,
                     T_RIM - 0.5, z_top)
               - box(PLATEAU_END, -W, 0, PLATEAU_END + 20, W, z_top + 1))
    for x in AXLE_X:
        plateau = plateau - cyl(x, 0, T_RIM, z_top + 1, AXLE_CLEAR_D)

    model = plate + plateau - back_cells()

    # пара у скруглённого конца: паз между стенками до дна ячеек, в нём сквозное окно,
    # у наружной стенки полукруглые прорези по бокам, на обеих стенках треугольные зубья навстречу друг другу
    x0, x1 = CLIP_X
    wx0, wx1 = WINDOW_X
    outer = W / 2 - RIM
    gap = OUTER_Y - RIB_Y[1]
    tooth_y = (gap - TOOTH_GAP) / 2
    flap_y = (gap - (WIRE_NOM - FLAP_SNAP)) / 2
    x_tip = x0 + SLOPE_Z + CLIP_H
    model = model - both(box(x0, RIB_Y[1], -6, x1, OUTER_Y, FLOOR_Z) + box(wx0, RIB_Y[1], -6, wx1, OUTER_Y, z_top + 1))
    # Перекрываем кромку окна на 0.05 мм, чтобы на стыке не оставалось ребра нулевой толщины.
    model = model - both(notch(x0 - NOTCH_W, x0, OUTER_Y - 0.05, W / 2 + 1) + notch(x1, x1 + NOTCH_W, OUTER_Y, W / 2 + 1))
    outline = [(x0, T_RIM), (x1, T_RIM), (x1, -CLIP_H), (x_tip, -CLIP_H), (x0, SLOPE_Z)]
    # Прямое плечо зуба над проволокой, плавный скос со стороны входа.
    stop = stop_depth(diameter)
    barbs = (barb(RIB_Y[1], 1, x0, x1, -CLIP_H, tooth_y, stop, 0)
             + barb(OUTER_Y, -1, x0, x1, -CLIP_H, tooth_y, stop, 0)) ^ extrude_xz(outline, 0, W)
    model = model + both(extrude_xz(outline, OUTER_Y, W / 2)
                         + wall(INNER_Y, RIB_Y[1], x_tip, x1, CLIP_H, CLIP_H)
                         + extrude_yz([(INNER_Y + 0.1, FLOOR_Z + 0.1), (INNER_Y - 1.3, FLOOR_Z + 0.1),
                                       (INNER_Y + 0.1, FLOOR_Z - 1.3)], x0 - 1.2, x1)
                         + barbs + low_seat())
    model = model - both(box(wx0, WINDOW_Y[0], FLOOR_Z, wx1, WINDOW_Y[1], z_top + 1))

    # пара у крючка: стенки выросли из пластины, а не висят на тонкой полоске, между стенками сквозной просвет
    fx0, fx1 = FLAP_X
    fh0, fh1 = FLAP_H
    fy = (OUTER_Y, W / 2), (INNER_Y, RIB_Y[1])
    flaps = wall(*fy[0], fx0, fx1, fh0, fh1) + wall(*fy[1], fx0, fx1, fh0, fh1)
    if FLAP_BARBS:
        flaps = flaps + barb(RIB_Y[1], 1, fx0, fx1, -fh1, flap_y) + barb(OUTER_Y, -1, fx0, fx1, -fh1, flap_y)
    model = model + both(flaps)

    model = model + socket()

    # низкая поперечная стенка
    model = model + both(box(STUB_X[0], RIB_Y[1], -STUB_H, STUB_X[1], outer, 1.0))

    # центральное кольцо, тонкое ребро и рельефные значки со стороны колёс
    model = model + cyl(RING_X, 0, 0, POCKET_D + 0.5, RING_D) - cyl(RING_X, 0, -1, POCKET_D, RING_HOLE_D)
    for x in PIN_X:
        model = model + cyl(x, 0, 0, POCKET_D + 0.5, PIN_D)
    model = model + box(RIB_X[0], -0.5, z_top - 0.2, RIB_X[1], 0.5, z_top + 0.6) + box(72.0, -0.5, z_top - 0.2, 78.0, 0.5, z_top + 0.6)
    for y in F_Y:
        model = model + Manifold.extrude(CrossSection([letter_f(y)], FillRule.EvenOdd), F_H + 0.1).translate([0, 0, z_top - 0.1])

    for x in AXLE_X:
        model = model + axle(x)
        # чаша с обратной стороны, сквозное отверстие и прорезь
        model = model - cyl(x, 0, -0.01, DISH_DEPTH, DISH_D, AXLE_HOLE_D)
        model = model - cyl(x, 0, -1, AXLE_TOP + 1, AXLE_HOLE_D)
        model = model - box(x - BARB_D, -SLIT_W / 2, AXLE_TOP - SLIT_L, x + BARB_D, SLIT_W / 2, AXLE_TOP + 1)
    # Плоский пояс вокруг выхода штифта. Обе ножки опираются на площадку одинаковой высоты.
    model = model + box(PLATEAU_END - 0.5, -6, T_RIM - 0.2, KEY_X + KEY_T / 2 + 1.2, 6, KEY_FACE)
    # Входная фаска для горизонтальной проволоки.
    lead = extrude_xz([(TOP_X - WIRE_CH, T_RIM), (TOP_X + 0.1, T_RIM - WIRE_CH - 0.1),
                       (TOP_X + 0.1, T_RIM + 1), (TOP_X - WIRE_CH, T_RIM + 1)], -W, W)
    return model - slot() - key_channel() - lead


def wheel_body():
    """Ролик: ступица и обод, вращение контура вокруг оси. Ступица смотрит вниз, к пластине.
    На торце обода только скосы 45°, без плоских ступенек: на столе этот торец внизу, и поддержка не нужна."""
    r_hub, r_rim, c = WHEEL_HUB_D / 2, WHEEL_D / 2, 1.8
    h = WHEEL_HUB_H + WHEEL_RIM_H
    r_bore, r_cbore = WHEEL_BORE_D / 2, WHEEL_CBORE_D / 2
    cone = r_cbore - r_bore
    pts = [(r_bore, 0), (r_hub, 0), (r_hub, WHEEL_HUB_H), (r_rim - c, WHEEL_HUB_H), (r_rim, WHEEL_HUB_H + c),
           (r_rim, h - c), (r_rim - c, h), (r_hub + 1.2, h), (r_hub + 0.3, h - 0.9),
           (r_hub - 0.6, h), (r_cbore, h), (r_cbore, h - WHEEL_CBORE_H + cone), (r_bore, h - WHEEL_CBORE_H)]
    return Manifold.revolve(CrossSection([pts], FillRule.EvenOdd), 96)


def wheel(x):
    """Ролик на оси, для картинки."""
    return wheel_body().translate([x, 0, SEAT_Z])


def wheel_on_bed(y):
    """Ролик на столе: ободом вниз, ступицей вверх, так он печатается без поддержек."""
    h = WHEEL_HUB_H + WHEEL_RIM_H
    return wheel_body().rotate([180, 0, 0]).translate([WHEEL_PRINT_X, y, h])


def footprint(m):
    """Пятно детали на столе без дырок: подложка идёт только снаружи, в отверстия не заходит."""
    outer = [p for p in m.slice(0.1).to_polygons()
             if 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) > 0]
    return CrossSection(outer)


def with_pads(parts, key_pos):
    """parts — список (имя, деталь на столе, ширина кольца). Каждой детали — подложка: одно пятно вокруг всего,
    что у неё стоит на столе, без вырезов между распорками. Если подложки соседних деталей ближе PAD_GAP,
    генератор останавливается: надо поправить раскладку."""
    fps = [footprint(m) for _, m, _ in parts]
    outs = [(fp.hull() if len(fp.decompose()) > 1 else fp).offset(w, JoinType.Round) for fp, (_, _, w) in zip(fps, parts)]
    grow = [o.offset(PAD_GAP / 2 - 0.01, JoinType.Round) for o in outs]
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            if (grow[i] ^ grow[j]).area() > 1e-6:
                raise SystemExit(f"подложки «{parts[i][0]}» и «{parts[j][0]}» ближе {PAD_GAP} мм: поправьте раскладку")
    # внутренний край кольца на 0.05 мм заходит под деталь: иначе между ними остаются щели-волоски
    result = []
    for (name, m, _), fp, outer in zip(parts, fps, outs):
        pad = outer - fp.offset(-0.05, JoinType.Round)
        if name == "штифт":
            # Оставляем прорезь между пружинами открытой уже на первом слое.
            dx, dy = key_pos
            width = KEY_W - 2 * KEY_BEAM + 0.8
            start = KEY_ROOT - width / 2
            clear = CrossSection.square([KEY_TIP + 1.5 - start, width])
            pad = pad - clear.translate([dx + start, dy - width / 2])
        result.append((name, m + Manifold.extrude(pad, PAD_H)))
    return result


def basket():
    """Как деталь стоит в машине, только для картинки: проволока корзины и направляющая между колёсами."""
    z_h = LIP_T + WIRE_D / 2
    wires = (Manifold.cylinder(120, WIRE_D / 2, circular_segments=64).rotate([-90, 0, 0])
             .translate([HOOK_X - 0.5, -60, z_h]))
    length = HOOK_X - 6.0
    # Показываем отдельные участки проволоки в посадочных местах. Изгибы у сварного стыка не измерены.
    for side in (1, -1):
        wires = wires + (Manifold.cylinder(length, WIRE_D / 2, circular_segments=32).rotate([0, 90, 0])
                         .translate([6.0, side * WIRE_Y, -STUB_H - WIRE_D / 2]))
    rail_x = sum(AXLE_X) / 2
    rail = box(rail_x - RAIL_H / 2, -60, SEAT_Z + WHEEL_HUB_H, rail_x + RAIL_H / 2, 60, SEAT_Z + WHEEL_HUB_H + WHEEL_RIM_H)
    return [("basket-wires", wires, WIRE_COLOR), ("rail", rail, RAIL_COLOR)]


def test_pieces(model, hook):
    """Один верх с замком и три низа. Лунки на плоскости со стороны осей показывают номер."""
    top = model ^ box(TEST_X, -W, -20, L_TOTAL + 5, W, 40)
    parts = [("верх каретки", pose(top.translate([-TEST_X, 0, 0]), "print").translate([0, 31, 0]), PAD_W),
             ("крючок", hook_on_bed(hook, *TEST_HOOK), PAD_W),
             ("штифт", key_on_bed(*TEST_KEY), PAD_W)]
    x0, x1 = TEST_LOW
    z = T_RIM + PLATEAU_T
    locations = [(-38, 31), (-38, -31), (0, -31)]
    for k, (d, (dx, dy)) in enumerate(zip(LOW_SIZES, locations, strict=True), 1):
        low = build(d) ^ box(x0, -W, -20, x1, W, z)
        for i in range(k):
            low = low - cyl(30.5, (i - (k-1)/2)*3.8, z - 0.7, z + 1, 2.0)
        m = pose(low.translate([-x0, 0, 0]), "print").translate([dx, dy, 0])
        parts.append((f"низ {k} ({d:.1f} мм)", m, PAD_W))
    return parts


def lock_section(model, hook):
    """Сечение через одну ножку штифта, обе стенки гнезда и горизонтальную проволоку."""
    y = KEY_W / 2 - KEY_BEAM * 0.75
    slab = box(TEST_X, y, -10, L_TOTAL + 1, y + 0.6, 12)
    return [("гнездо", model ^ slab, None), ("крючок", hook ^ slab, "#247480"),
            ("штифт", cross_key() ^ slab, KEY_COLOR), ("проволока", basket()[0][1] ^ slab, WIRE_COLOR)]


def key_section(model, hook):
    """Разрез поперёк хвостовика с обеими защёлками штифта."""
    slab = box(KEY_X, -9, -10, KEY_X + 0.5, 9, KEY_TIP + 1)
    return [(n, (m ^ slab).rotate([0, 0, 90]), c) for n, m, c in
            [("гнездо", model, None), ("крючок", hook, "#247480"), ("штифт", cross_key(), KEY_COLOR)]]


def clip_section(model):
    """Сечение сквозь нижние зубья и площадку под проволокой."""
    x = CLIP_X[1] - 1.5
    slab = box(x, 12, -11, x + 0.5, 22, 4)
    return [("клипса", (model ^ slab).rotate([0, 0, 90]), None),
            ("проволока", (basket()[0][1] ^ slab).rotate([0, 0, 90]), WIRE_COLOR)]


def hook_on_bed(hook, dx, dy):
    """Крючок на столе: на боку, слои идут вдоль язычка и хвостовика. Загиб крючка лежит в плоскости стола,
    поэтому поддержка не нужна."""
    return hook.rotate([90, 0, 0]).translate([dx, dy, HOOK_W / 2])


HOOK_PRINT = (-19.5, 0.0)          # крючок на столе между роликами
TEST_HOOK = (-48.0, 0.0)          # крючок рядом с верхом каретки
KEY_PRINT = (-37.0, 65.0)         # штифт в углу стола отдельно от подложки каретки
TEST_KEY = (33.0, 30.0)


def pose(model, name):
    """Положение детали в файле."""
    if name == "back":        # спинкой вверх
        return model.rotate([180, 0, 0]).translate([0, 0, 40])
    if name == "wheels":      # колёсами вверх
        return model.translate([0, 0, 10])
    return model.rotate([0, -90, 0])   # стоя на скруглённом торце


def write_3mf(path, parts, title):
    """parts — список (имя, Manifold, цвет '#RRGGBB' или None). Цвета нужны только картинкам."""
    colored = [(name, color) for name, _, color in parts if color]
    resources, items = [], []
    if colored:
        resources.append('<basematerials id="1">\n' + "\n".join(
            f'<base name="{name}" displaycolor="{color}"/>' for name, color in colored) + "\n</basematerials>")
    pindex = 0
    for i, (name, model, color) in enumerate(parts):
        oid = i + 2 if colored else i + 1
        # Сводим совпадающие вершины с точностью самого файла до записи треугольников.
        raw = model.to_mesh64()
        coords = np.ascontiguousarray(np.round(raw.vert_properties[:, :3], 4))
        clean = Manifold(Mesh64(coords, raw.tri_verts.copy(), tolerance=0.0001))
        if clean.is_empty() or abs(clean.volume() - model.volume()) > 0.1:
            raise ValueError(f"Ошибка округления сетки: {name}")
        mesh = clean.to_mesh64()
        verts = np.asarray(mesh.vert_properties)[:, :3]
        tris = np.asarray(mesh.tri_verts)
        v = "\n".join(f'<vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a, b, c in verts)
        t = "\n".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in tris)
        mat = ""
        if color:
            mat = f' pid="1" pindex="{pindex}"'
            pindex += 1
        resources.append(f'''<object id="{oid}" type="model" name="{name}"{mat}>
<mesh><vertices>
{v}
</vertices><triangles>
{t}
</triangles></mesh>
</object>''')
        items.append(f'<item objectid="{oid}"/>')
    resources_xml = "\n".join(resources)
    model_xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">
<metadata name="Title">{title}</metadata>
<resources>
{resources_xml}
</resources>
<build>{"".join(items)}</build>
</model>'''
    ct = '''<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
</Types>'''
    rels = '''<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>'''
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model_xml)


if __name__ == "__main__":
    args = sys.argv[1:]
    filled = "--filled" in args
    test = "--test" in args
    bed = "--bed" in args
    section = "--section" in args
    clip = "--clip" in args
    key = "--key" in args
    args = [a for a in args if a not in ("--filled", "--test", "--bed", "--section", "--clip", "--key")]
    pose_name = "print"
    if "--pose" in args:
        i = args.index("--pose")
        pose_name = args[i + 1]
        del args[i:i + 2]
    name = "electrolux-4055512018-wheel-carrier"
    if filled or bed or section or clip or key:
        name += "-filled"
    if test:
        name += "-test"
    fname = args[0] if args else f"{name}.3mf"
    model = build()
    # Вычисляем тело до объединения с опорами. Иначе отложенные операции manifold3d
    # могут оставить в сцене --bed пустое тело вместо каретки.
    if model.is_empty() or len(model.decompose()) != 1:
        raise ValueError("Каретка должна быть единым телом")
    hook = hook_part()
    if key:
        parts = key_section(model, hook)
    elif clip:
        parts = clip_section(model)
    elif section:
        parts = lock_section(model, hook)
    elif test:
        parts = [(n, m, None) for n, m in with_pads(test_pieces(model, hook), TEST_KEY)]
    elif pose_name == "print" and not filled:
        if bed:
            bare = pose(model, "print")
        for _, m in supports() + braces():
            model = model + m
        on_bed = [("каретка", pose(model, "print"), PAD_W_BODY), ("крючок", hook_on_bed(hook, *HOOK_PRINT), PAD_W),
                  ("штифт", key_on_bed(*KEY_PRINT), PAD_W)]
        on_bed += [(f"ролик {i + 1}", wheel_on_bed(y), PAD_W) for i, y in enumerate((WHEEL_PRINT_Y, -WHEEL_PRINT_Y))]
        parts = [(n, m, None) for n, m in with_pads(on_bed, KEY_PRINT)]
        if bed:    # деталь своим цветом, подложка, распорки и опоры отдельным
            bodies = [bare] + [m for _, m, _ in on_bed[1:]]
            parts = [p for (n, m, _), b in zip(parts, bodies) for p in ((n, b, None), (n + ": отломать", m - b, TEAR_COLOR))]
    else:
        parts = [("каретка", pose(model, pose_name), BODY_COLOR), ("крючок", pose(hook, pose_name), BODY_COLOR),
                 ("штифт", pose(cross_key(), pose_name), KEY_COLOR)]
        if filled:
            parts += [(f"wheel-{i + 1}", pose(wheel(x), pose_name), WHEEL_COLOR) for i, x in enumerate(AXLE_X)]
            parts += [(n, pose(m, pose_name), c) for n, m, c in basket()]
    write_3mf(fname, parts, name)
    print(fname)
    for n, m, _ in parts:
        line = f"  {n}: объём {m.volume() / 1000:.1f} см³, кусков {len(m.decompose())}, статус {m.status()}"
        if (pose_name == "print" or test) and not (filled or bed or section or clip or key):
            # подложка видна как лишняя площадь в первом слое по сравнению со вторым
            extra = m.slice(0.1).area() - m.slice(PAD_H + 0.1).area()
            if extra <= 1 or len(m.decompose()) != 1:
                raise ValueError(f"Проверьте связность и подложку детали «{n}»")
            line += f", подложка есть ({extra / 100:.1f} см²)"
        print(line)
