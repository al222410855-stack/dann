#!/usr/bin/env python3
"""heartinf.py: corazon e infinito en arte ASCII generativo para la terminal."""

import math
import os
import random
import sys
import time

FPS = 60
BPM = 72
DURACION_TOTAL = 20.0
MENSAJE_FINAL = "Te quiero"

MIN_COLUMNAS = 100
MIN_FILAS = 35
RAMPA = ".:-=+*#%@"

COLOR_BLANCO = (255, 255, 255)
COLOR_NARANJA = (255, 140, 40)
COLOR_CONTORNO = (255, 175, 195)
COLOR_INFINITO = (255, 236, 214)
COLOR_HALO = (170, 40, 80)
COLOR_BRASA = (200, 45, 25)
COLOR_CHISPAS = ((255, 255, 255), (255, 200, 120), (255, 140, 40), (255, 120, 150))
COLOR_TEXTO = (235, 215, 225)
COLOR_GRIS = (150, 130, 145)
COLOR_MARCO = (150, 40, 80)

GRADIENTE = (
    (0.00, (70, 0, 16)),
    (0.30, (160, 6, 36)),
    (0.55, (230, 30, 40)),
    (0.75, (255, 110, 40)),
    (0.90, (255, 190, 120)),
    (1.00, (255, 248, 240)),
)

ESCENAS = (
    ("spark", 0.0, 2.5),
    ("fill", 2.5, 9.0),
    ("pulse", 9.0, 15.0),
    ("finale", 15.0, DURACION_TOTAL),
)
DURACION_DESVANECIMIENTO = 0.8
TASA_CHISPAS = {"spark": 12.0, "fill": 28.0, "pulse": 34.0, "finale": 60.0}
MAX_CHISPAS = 180

PANEL = (
    "contorno_corazon()   x=16 sin^3(t)   y=13cos(t)-5cos(2t)-2cos(3t)-cos(4t)",
    "contorno_infinito()  x=a cos(t)/(1+sin^2(t))   y=a sin(t)cos(t)/(1+sin^2(t))",
    "dibujar_relleno()    densidad . : - = + * # % @   rojo oscuro a naranja y blanco",
    "emitir_anillo() y generar_chispas()   anillos por latido, chispas y brasas",
)


def limitar(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


def suavizar(v):
    v = limitar(v)
    return v * v * (3.0 - 2.0 * v)


def mezclar(a, b, k):
    return a + (b - a) * k


def atenuar(color, f):
    f = limitar(f, 0.0, 1.0)
    return (int(color[0] * f), int(color[1] * f), int(color[2] * f))


def gradiente(b):
    b = limitar(b)
    for (p0, c0), (p1, c1) in zip(GRADIENTE, GRADIENTE[1:]):
        if b <= p1:
            k = (b - p0) / (p1 - p0)
            return tuple(int(mezclar(c0[i], c1[i], k)) for i in range(3))
    return GRADIENTE[-1][1]


def ruido(c, f):
    v = math.sin(c * 12.9898 + f * 78.233) * 43758.5453
    return v - math.floor(v)


def latido(t):
    periodo = 60.0 / BPM
    fase = (t % periodo) / periodo
    return min(1.0, math.exp(-((fase / 0.07) ** 2)) + 0.6 * math.exp(-(((fase - 0.18) / 0.09) ** 2)))


def escena_de(t):
    for nombre, inicio, fin in ESCENAS:
        if inicio <= t < fin:
            return nombre
    return ESCENAS[-1][0]


def desvanecer(t):
    return 1.0 - suavizar((t - (DURACION_TOTAL - DURACION_DESVANECIMIENTO)) / DURACION_DESVANECIMIENTO)


def brillo_final(t):
    return suavizar((t - 15.0) / 1.5)


def contorno_corazon(n=240):
    puntos = []
    for i in range(n):
        t = 2.0 * math.pi * i / n
        x = 16.0 * math.sin(t) ** 3
        y = 13.0 * math.cos(t) - 5.0 * math.cos(2 * t) - 2.0 * math.cos(3 * t) - math.cos(4 * t)
        puntos.append((x / 16.0, y / 16.0))
    return puntos


def contorno_infinito(n=300, a=0.4, cy=-0.12):
    puntos = []
    for i in range(n):
        t = 2.0 * math.pi * i / n
        d = 1.0 + math.sin(t) ** 2
        puntos.append((a * math.cos(t) / d, cy + a * math.sin(t) * math.cos(t) / d))
    return puntos


class Geometria:
    def __init__(self, columnas, filas):
        self.columnas = columnas
        self.filas = filas
        self.arriba = 2
        self.abajo = filas - 9
        self.contorno = contorno_corazon()
        self.infinito = contorno_infinito()
        ys = [p[1] for p in self.contorno]
        self.ymin = min(ys)
        self.ymax = max(ys)
        self.ycentro = (self.ymax + self.ymin) / 2.0
        self.ancho_unidades = max(abs(p[0]) for p in self.contorno)
        alto_filas = (self.abajo - self.arriba + 1) * 0.9
        self.k = min(2.0 * alto_filas / (self.ymax - self.ymin), 0.8 * columnas / (2.0 * self.ancho_unidades))
        self.cx = (columnas - 1) / 2.0
        self.cy = (self.arriba + self.abajo) / 2.0 + self.ycentro * self.k / 2.0
        self.dentro = [[False] * columnas for _ in range(filas)]
        self.base = [[0.0] * columnas for _ in range(filas)]
        self.rango = [[0.0] * columnas for _ in range(filas)]
        self.radio = [[0.0] * columnas for _ in range(filas)]
        self._calcular_interior()

    def _calcular_interior(self):
        n = len(self.contorno)
        altura = self.ymax - self.ymin
        for fila in range(self.arriba, self.abajo + 1):
            yv = (self.cy - fila) * 2.0 / self.k
            cortes = []
            for i in range(n):
                x1, y1 = self.contorno[i]
                x2, y2 = self.contorno[(i + 1) % n]
                if (y1 <= yv < y2) or (y2 <= yv < y1):
                    cortes.append(x1 + (yv - y1) * (x2 - x1) / (y2 - y1))
            cortes.sort()
            for a, b in zip(cortes[0::2], cortes[1::2]):
                izq = max(0, math.ceil(self.cx + a * self.k))
                der = min(self.columnas - 1, math.floor(self.cx + b * self.k))
                for col in range(izq, der + 1):
                    x = (col - self.cx) / self.k
                    alt = (yv - self.ymin) / altura
                    self.dentro[fila][col] = True
                    self.radio[fila][col] = min(1.0, math.hypot(x, yv - self.ycentro) / 1.05)
                    self.rango[fila][col] = limitar(0.85 * alt + 0.15 * ruido(col, fila))
                    self.base[fila][col] = (
                        0.16
                        + 0.5 * (1.0 - self.radio[fila][col]) ** 1.2
                        + 0.22 * ruido(col, fila + 0.5)
                        + 0.14 * alt
                    )

    def celda(self, x, y, escala=1.0):
        return self.cx + x * self.k * escala, self.cy - y * self.k * escala / 2.0


class Lienzo:
    def __init__(self, columnas, filas, arriba, abajo):
        self.columnas = columnas
        self.filas = filas
        self.arriba = arriba
        self.abajo = abajo
        self.caracteres = []
        self.colores = []
        self.limpiar()

    def limpiar(self):
        self.caracteres = [[" "] * self.columnas for _ in range(self.filas)]
        self.colores = [[None] * self.columnas for _ in range(self.filas)]

    def poner(self, fila, columna, car, color):
        if 0 <= fila < self.filas and 0 <= columna < self.columnas:
            self.caracteres[fila][columna] = car
            self.colores[fila][columna] = color

    def poner_zona(self, fila, columna, car, color):
        if self.arriba <= fila <= self.abajo:
            self.poner(fila, columna, car, color)

    def texto(self, fila, columna, cadena, color):
        for i, car in enumerate(cadena):
            self.poner(fila, columna + i, car, color)

    def contar_zona(self):
        return sum(
            1
            for fila in range(self.arriba, self.abajo + 1)
            for car in self.caracteres[fila]
            if car != " "
        )

    def emitir(self):
        filas = []
        for f in range(self.filas):
            partes = []
            actual = None
            fila_car = self.caracteres[f]
            fila_col = self.colores[f]
            for c in range(self.columnas):
                car = fila_car[c]
                if car == " ":
                    partes.append(" ")
                    continue
                color = fila_col[c] or COLOR_BLANCO
                if color != actual:
                    partes.append(f"\x1b[38;2;{color[0]};{color[1]};{color[2]}m")
                    actual = color
                partes.append(car)
            filas.append("".join(partes))
        return "\x1b[H" + "\r\n".join(filas)


class Animacion:
    def __init__(self, geo):
        self.geo = geo
        self.chispas = []
        self.anillos = []
        self.estelas = {}
        self.ultimo_latido = -1
        self.ciclo = -1
        self.escena = ESCENAS[0][0]
        self.pct_corazon = 0
        self.pct_infinito = 0

    def reiniciar(self):
        self.estelas = {}
        self.anillos = []
        self.ultimo_latido = -1

    def cuadro(self, lz, t, dt, ciclo):
        if ciclo != self.ciclo:
            self.ciclo = ciclo
            self.reiniciar()
        geo = self.geo
        escena = escena_de(t)
        self.escena = escena
        pulso = latido(t)
        escala = 1.0
        if escena in ("pulse", "finale"):
            latido_n = int(t // (60.0 / BPM))
            if latido_n != self.ultimo_latido:
                self.ultimo_latido = latido_n
                self.anillos.append(0.0)
            escala += (0.035 if escena == "pulse" else 0.025) * pulso
        fund = desvanecer(t)
        brillo = brillo_final(t)
        p_contorno = suavizar((t - 2.5) / 1.8)
        p_infinito = suavizar((t - 4.0) / 1.6)
        p_relleno = suavizar((t - 5.0) / 3.9)

        if brillo > 0:
            for factor in (1.07, 1.14):
                self.dibujar_puntos(lz, geo.contorno[::2], 1.0, escala * factor, ".", COLOR_HALO, fund * brillo)
        revelados, total = self.dibujar_relleno(lz, escala, p_relleno, brillo, pulso, fund)
        self.pct_corazon = round(100.0 * revelados / total) if total else 0
        self.dibujar_puntos(lz, geo.contorno, p_contorno, escala, "*", COLOR_CONTORNO, fund)
        dibujados = self.dibujar_puntos(lz, geo.infinito, p_infinito, escala, "@", COLOR_INFINITO, fund)
        self.pct_infinito = round(100.0 * dibujados / len(geo.infinito))

        self.decaer(dt)
        cabezas = self.cabezas(t, p_contorno, p_infinito)
        for col, fila, color in cabezas:
            self.depositar(col, fila, color)
        self.dibujar_estelas(lz, fund)
        for col, fila, color in cabezas:
            lz.poner_zona(round(fila), round(col), "@", atenuar(color, fund))
        self.emitir_anillo(lz, dt, fund)
        self.generar_chispas(lz, dt, fund, escena, escala)

    def dibujar_relleno(self, lz, escala, progreso, brillo, pulso, fund):
        geo = self.geo
        extra = 0.12 * brillo + 0.08 * pulso
        revelados = 0
        total = 0
        for fila in range(geo.arriba, geo.abajo + 1):
            fb = int(round(geo.cy + (fila - geo.cy) / escala))
            if fb < geo.arriba or fb > geo.abajo:
                continue
            dentro_fila = geo.dentro[fb]
            for col in range(geo.columnas):
                cb = int(round(geo.cx + (col - geo.cx) / escala))
                if cb < 0 or cb >= geo.columnas or not dentro_fila[cb]:
                    continue
                total += 1
                if geo.rango[fb][cb] > progreso:
                    continue
                revelados += 1
                b = min(1.0, geo.base[fb][cb] + extra)
                car = RAMPA[min(len(RAMPA) - 1, int(b * len(RAMPA)))]
                lz.poner_zona(fila, col, car, atenuar(gradiente(b), fund))
        return revelados, total

    def dibujar_puntos(self, lz, puntos, progreso, escala, car, color, fund):
        if progreso <= 0.0:
            return 0
        n = min(len(puntos), int(round(progreso * (len(puntos) - 1))) + 1)
        for x, y in puntos[:n]:
            col, fila = self.geo.celda(x, y, escala)
            lz.poner_zona(round(fila), round(col), car, atenuar(color, fund))
        return n

    def posiciones_chispa(self, t):
        geo = self.geo
        p = min(1.0, t / 2.5)
        fila_media = (geo.arriba + geo.abajo) / 2.0
        ancho = geo.columnas * 0.42
        alto = (geo.abajo - geo.arriba) * 0.4
        blanco = (geo.cx + ancho * math.cos(2 * math.pi * p), fila_media + alto * math.sin(4 * math.pi * p))
        naranja = (
            geo.cx + ancho * 0.9 * math.sin(3 * math.pi * p + 1.0),
            fila_media + alto * math.cos(2 * math.pi * p),
        )
        return blanco, naranja

    def cabezas(self, t, p_contorno, p_infinito):
        geo = self.geo
        lista = []
        if t < 2.5:
            blanco, naranja = self.posiciones_chispa(t)
            lista.append((blanco[0], blanco[1], COLOR_BLANCO))
            lista.append((naranja[0], naranja[1], COLOR_NARANJA))
        elif t < 4.3:
            idx = int(round(p_contorno * (len(geo.contorno) - 1)))
            objetivo = geo.celda(*geo.contorno[idx])
            inicio = self.posiciones_chispa(2.5)[0]
            k = suavizar((t - 2.5) / 0.5)
            lista.append((mezclar(inicio[0], objetivo[0], k), mezclar(inicio[1], objetivo[1], k), COLOR_BLANCO))
        if 4.0 <= t < 5.6:
            idx = int(round(p_infinito * (len(geo.infinito) - 1)))
            col, fila = geo.celda(*geo.infinito[idx])
            lista.append((col, fila, COLOR_NARANJA))
        return lista

    def depositar(self, col, fila, color):
        geo = self.geo
        clave = (round(fila), round(col))
        if not (geo.arriba <= clave[0] <= geo.abajo and 0 <= clave[1] < geo.columnas):
            return
        intensidad = self.estelas.get(clave, (0.0, color))[0]
        self.estelas[clave] = (min(1.0, intensidad + 0.9), color)

    def decaer(self, dt):
        factor = math.exp(-3.2 * dt)
        nuevas = {}
        for clave, (intensidad, color) in self.estelas.items():
            intensidad *= factor
            if intensidad > 0.03:
                nuevas[clave] = (intensidad, color)
        self.estelas = nuevas

    def dibujar_estelas(self, lz, fund):
        for (fila, col), (intensidad, color) in self.estelas.items():
            car = RAMPA[min(len(RAMPA) - 1, int(intensidad * len(RAMPA)))]
            lz.poner_zona(fila, col, car, atenuar(color, intensidad * fund))

    def emitir_anillo(self, lz, dt, fund):
        vivos = []
        for edad in self.anillos:
            edad += dt
            if edad >= 1.6:
                continue
            vivos.append(edad)
            radio = 0.15 + 0.9 * edad
            intensidad = (1.0 - edad / 1.6) * fund
            for i in range(96):
                ang = 2.0 * math.pi * i / 96
                col, fila = self.geo.celda(radio * math.cos(ang), radio * math.sin(ang))
                car = "-" if i % 2 else "."
                lz.poner_zona(round(fila), round(col), car, atenuar(COLOR_NARANJA, intensidad))
        self.anillos = vivos

    def generar_chispas(self, lz, dt, fund, escena, escala):
        geo = self.geo
        tasa = TASA_CHISPAS[escena] * dt
        cantidad = int(tasa) + (1 if random.random() < tasa - int(tasa) else 0)
        for _ in range(cantidad):
            if len(self.chispas) >= MAX_CHISPAS:
                break
            x, y = random.choice(geo.contorno)
            if random.random() < 0.35:
                f = random.uniform(0.45, 0.9)
                x, y = x * f, y * f
            col, fila = geo.celda(x, y, escala)
            brasa = random.random() < 0.4
            vida = random.uniform(1.4, 3.2)
            self.chispas.append(
                {
                    "col": col,
                    "fila": fila,
                    "vx": random.uniform(-1.5, 1.5),
                    "vy": random.uniform(-4.0, -2.0) if brasa else random.uniform(-9.0, -4.0),
                    "vida": vida,
                    "max": vida,
                    "brasa": brasa,
                    "color": random.choice(COLOR_CHISPAS),
                }
            )
        vivas = []
        for p in self.chispas:
            p["vida"] -= dt
            if p["vida"] <= 0.0 or p["fila"] < geo.arriba:
                continue
            p["col"] += p["vx"] * dt
            p["fila"] += p["vy"] * dt
            a = p["vida"] / p["max"]
            if p["brasa"]:
                car = "." if a < 0.5 else ":"
                color = atenuar(COLOR_BRASA, a)
            else:
                car = "*" if a > 0.6 else "+" if a > 0.3 else "."
                color = atenuar(p["color"], a ** 0.6)
            lz.poner_zona(round(p["fila"]), round(p["col"]), car, atenuar(color, fund))
            vivas.append(p)
        self.chispas = vivas


def dibujar_interfaz(lz, geo, transcurrido, fps, anim, t, glifos):
    columnas = lz.columnas
    filas = lz.filas
    lz.texto(0, 2, "python heartinf.py", COLOR_TEXTO)
    lz.texto(1, 2, f"running - {fps} fps", COLOR_GRIS)
    minutos, segundos = divmod(int(transcurrido), 60)
    reloj = f"{minutos:02d}:{segundos:02d}"
    lz.texto(0, columnas - len(reloj) - 2, reloj, COLOR_NARANJA)

    izq = 2
    der = columnas - 3
    arriba = filas - 8
    abajo = filas - 3
    marco = "+" + "-" * (der - izq - 1) + "+"
    lz.texto(arriba, izq, marco, COLOR_MARCO)
    lz.texto(abajo, izq, marco, COLOR_MARCO)
    for fila in range(arriba + 1, abajo):
        lz.poner(fila, izq, "|", COLOR_MARCO)
        lz.poner(fila, der, "|", COLOR_MARCO)
    for i, linea in enumerate(PANEL):
        lz.texto(arriba + 1 + i, izq + 2, linea[: der - izq - 4], COLOR_CONTORNO)

    metricas = (
        f"heart {anim.pct_corazon}%  infinity {anim.pct_infinito}%  sparks {len(anim.chispas)}  "
        f"glyphs {glifos:,}  bpm {BPM}  scene {anim.escena}"
    )
    lz.texto(filas - 1, izq, metricas[: columnas - izq - 1], COLOR_TEXTO)

    if MENSAJE_FINAL and t >= 15.5:
        alfa = suavizar((t - 15.5) / 1.0) * desvanecer(t)
        fila = min(geo.abajo, int(round(geo.cy - geo.ymin * geo.k / 2.0)) + 1)
        col = max(0, (columnas - len(MENSAJE_FINAL)) // 2)
        lz.texto(fila, col, MENSAJE_FINAL, atenuar(COLOR_TEXTO, alfa))


def aviso(columnas, filas):
    lineas = [
        "Terminal demasiado pequeña para heartinf.py",
        f"Tamaño actual: {columnas}x{filas}. Se necesitan al menos {MIN_COLUMNAS}x{MIN_FILAS}.",
        "Agranda la ventana o pulsa Ctrl+C para salir.",
    ]
    return "\r\n".join(linea.ljust(90) for linea in lineas)


def tamano_terminal():
    try:
        tam = os.get_terminal_size()
        return tam.columns, tam.lines
    except OSError:
        return MIN_COLUMNAS, MIN_FILAS


def preparar_terminal():
    if os.name != "nt":
        return lambda: None
    import ctypes

    kernel32 = ctypes.windll.kernel32
    winmm = ctypes.windll.winmm
    handle = kernel32.GetStdHandle(-11)
    modo = ctypes.c_uint32()
    if kernel32.GetConsoleMode(handle, ctypes.byref(modo)):
        kernel32.SetConsoleMode(handle, modo.value | 0x0004)
    winmm.timeBeginPeriod(1)
    return lambda: winmm.timeEndPeriod(1)


def bucle(salida):
    inicio = time.perf_counter()
    anterior = inicio
    siguiente = inicio
    ventana = inicio
    cuadros = 0
    fps_medido = FPS
    geo = None
    lz = None
    anim = None
    while True:
        columnas_t, filas_t = tamano_terminal()
        if columnas_t < MIN_COLUMNAS or filas_t < MIN_FILAS:
            salida.write("\x1b[H" + aviso(columnas_t, filas_t) + "\x1b[J")
            salida.flush()
            geo = None
            time.sleep(0.25)
            anterior = siguiente = time.perf_counter()
            continue
        columnas, filas = columnas_t - 1, filas_t - 1
        if geo is None or geo.columnas != columnas or geo.filas != filas:
            geo = Geometria(columnas, filas)
            lz = Lienzo(columnas, filas, geo.arriba, geo.abajo)
            anim = Animacion(geo)
        ahora = time.perf_counter()
        transcurrido = ahora - inicio
        t = transcurrido % DURACION_TOTAL
        ciclo = int(transcurrido // DURACION_TOTAL)
        dt = min(0.1, ahora - anterior)
        anterior = ahora
        lz.limpiar()
        anim.cuadro(lz, t, dt, ciclo)
        glifos = lz.contar_zona()
        dibujar_interfaz(lz, geo, transcurrido, fps_medido, anim, t, glifos)
        salida.write(lz.emitir())
        salida.flush()
        cuadros += 1
        if ahora - ventana >= 1.0:
            fps_medido = cuadros
            cuadros = 0
            ventana = ahora
        siguiente += 1.0 / FPS
        espera = siguiente - time.perf_counter()
        if espera > 0:
            time.sleep(espera)
        else:
            siguiente = time.perf_counter()


def main():
    salida = sys.stdout
    if hasattr(salida, "reconfigure"):
        salida.reconfigure(encoding="utf-8", errors="replace")
    restaurar = preparar_terminal()
    salida.write("\x1b[?1049h\x1b[?25l\x1b[48;2;0;0;0m\x1b[2J")
    salida.flush()
    try:
        bucle(salida)
    except KeyboardInterrupt:
        pass
    finally:
        restaurar()
        salida.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        salida.flush()


if __name__ == "__main__":
    main()
