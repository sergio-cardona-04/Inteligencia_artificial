
#!/usr/bin/env python3
"""
Cascarón: esquivar con movimiento en 8 direcciones + registro de datos.


"""

from __future__ import annotations

import csv
import math
import os
import random
from dataclasses import asdict, dataclass
from typing import List, Optional, Tuple

import pygame
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

BASE_W, BASE_H = 1280, 800
WINDOW_FRACTION = 0.90
N_PELOTAS = 2
CSV_NAME = "datos_esquivar.csv"

ACCION_QUIETO = 0
ACCION_ARR = 1
ACCION_ABA = 2
ACCION_IZQ = 3
ACCION_DER = 4
ACCION_ARR_IZQ = 5
ACCION_ARR_DER = 6
ACCION_ABA_IZQ = 7
ACCION_ABA_DER = 8

ACCION_NOMBRES = {
    ACCION_QUIETO: "quieto",
    ACCION_ARR: "arriba",
    ACCION_ABA: "abajo",
    ACCION_IZQ: "izq",
    ACCION_DER: "der",
    ACCION_ARR_IZQ: "arr-izq",
    ACCION_ARR_DER: "arr-der",
    ACCION_ABA_IZQ: "aba-izq",
    ACCION_ABA_DER: "aba-der",
}


def dirs_a_accion(dx: int, dy: int) -> int:
    return {
        (0, 0): ACCION_QUIETO,
        (0, -1): ACCION_ARR,
        (0, 1): ACCION_ABA,
        (-1, 0): ACCION_IZQ,
        (1, 0): ACCION_DER,
        (-1, -1): ACCION_ARR_IZQ,
        (1, -1): ACCION_ARR_DER,
        (-1, 1): ACCION_ABA_IZQ,
        (1, 1): ACCION_ABA_DER,
    }.get((dx, dy), ACCION_QUIETO)


def accion_a_dirs(accion: int) -> Tuple[int, int]:
    return {
        ACCION_QUIETO: (0, 0),
        ACCION_ARR: (0, -1),
        ACCION_ABA: (0, 1),
        ACCION_IZQ: (-1, 0),
        ACCION_DER: (1, 0),
        ACCION_ARR_IZQ: (-1, -1),
        ACCION_ARR_DER: (1, -1),
        ACCION_ABA_IZQ: (-1, 1),
        ACCION_ABA_DER: (1, 1),
    }.get(accion, (0, 0))


def tamano_ventana() -> Tuple[int, int]:
    pygame.display.init()
    info = pygame.display.Info()
    sw = info.current_w or BASE_W
    sh = info.current_h or BASE_H
    w = min(max(BASE_W, int(sw * WINDOW_FRACTION)), max(640, sw - 40))
    h = min(max(BASE_H, int(sh * WINDOW_FRACTION)), max(480, sh - 80))
    return w, h


@dataclass
class Sample:
    ball1_dx: float
    ball1_dy: float
    ball1_vx: float
    ball1_vy: float
    ball2_dx: float
    ball2_dy: float
    ball2_vx: float
    ball2_vy: float
    chase_dx: float
    chase_dy: float
    player_x: float
    player_y: float
    move_dx: int
    move_dy: int
    accion: int


FEATURE_NAMES = [
    "ball1_dx",
    "ball1_dy",
    "ball1_vx",
    "ball1_vy",
    "ball2_dx",
    "ball2_dy",
    "ball2_vx",
    "ball2_vy",
    "chase_dx",
    "chase_dy",
    "player_x",
    "player_y",
    "move_dx",
    "move_dy",
    "accion",
]


@dataclass
class Pelota:
    rect: pygame.Rect
    vx: float
    vy: float


@dataclass
class Perseguidor:
    x: float
    y: float
    radio: float
    velocidad: float

    def hitbox(self) -> pygame.Rect:
        r = int(self.radio)
        return pygame.Rect(int(self.x) - r, int(self.y) - r, r * 2, r * 2)


class Juego:
    def __init__(self) -> None:
        pygame.init()
        self.w, self.h = tamano_ventana()
        self._ventana = (self.w, self.h)
        self.pantalla = pygame.display.set_mode(self._ventana)
        pygame.display.set_caption("Esquivar pelotas")
        self._fullscreen = False

        self.BLANCO = (255, 255, 255)
        self.NEGRO = (0, 0, 0)
        self.GRIS = (200, 200, 200)
        self.AMARILLO = (255, 220, 120)

        self.scale = max(1.0, min(self.w / BASE_W, self.h / BASE_H) * 1.15)
        self.speed = max(3, int(6 * self.scale))
        self.player_size = (int(36 * self.scale), int(52 * self.scale))
        self.ball_size = (int(22 * self.scale), int(22 * self.scale))

        self.fuente = pygame.font.SysFont("Arial", int(24 * self.scale))
        self.fuente_chica = pygame.font.SysFont("Arial", int(18 * self.scale))
        self._cargar_assets()

        self.corriendo = True
        self.modo_auto = False
        self.datos: List[Sample] = []
        self.colisiones = 0
        self.frames_vivos = 0
        self.frame_i = 0
        self.frame_tick = 0

        # Modelos de IA: Árbol de Decisión y Perceptrón Multicapa (MLP)
        self.modelo_arbol = None
        self.modelo_mlp = None
        self.scaler_mlp = None
        self.tipo_modelo = "arbol"  # "arbol" o "mlp"
        self.modelo_entrenado = False
        self.btn_arbol = pygame.Rect(0, 0, 1, 1)
        self.btn_mlp = pygame.Rect(0, 0, 1, 1)

        self.jugador = pygame.Rect(0, 0, *self.player_size)
        self.pelotas: List[Pelota] = []
        self.perseguidor: Optional[Perseguidor] = None
        self._reset()

    def _cargar_assets(self) -> None:
        def load(path: str, size: Tuple[int, int], color=(180, 180, 180)) -> pygame.Surface:
            try:
                img = pygame.image.load(path).convert_alpha()
                return pygame.transform.smoothscale(img, size)
            except Exception:
                s = pygame.Surface(size, pygame.SRCALPHA)
                s.fill((*color, 255))
                return s

        base = os.path.dirname(os.path.abspath(__file__))
        sp = os.path.join(base, "assets", "sprites")
        gm = os.path.join(base, "assets", "game")
        self.frames = [
            load(os.path.join(sp, f"mono_frame_{i}.png"), self.player_size) for i in (1, 2, 3, 4)
        ]
        self.ball_img = load(os.path.join(sp, "purple_ball.png"), self.ball_size, (160, 100, 255))
        self.ball_img2 = self.ball_img.copy()
        self.ball_img2.fill((255, 120, 40, 80), special_flags=pygame.BLEND_RGBA_ADD)
        self.fondo = load(os.path.join(gm, "fondo2.png"), (self.w, self.h), (30, 35, 50))

    def _reset(self) -> None:
        self.jugador.center = (self.w // 2, self.h // 2)
        self.frames_vivos = 0
        self.pelotas.clear()
        for i in range(N_PELOTAS):
            side = -1 if i % 2 == 0 else 1
            x = int(self.w * 0.1) if side < 0 else int(self.w * 0.9)
            y = random.randint(40, self.h - 40)
            vx = random.uniform(3.5, 7.5) * self.scale * side
            vy = random.uniform(-5.0, 5.0) * self.scale
            if abs(vy) < 1.5 * self.scale:
                vy = 2.5 * self.scale * (1 if i % 2 == 0 else -1)
            self.pelotas.append(Pelota(pygame.Rect(x, y, *self.ball_size), vx, vy))

        ang = random.uniform(0, math.tau)
        dist = min(self.w, self.h) * 0.35
        self.perseguidor = Perseguidor(
            x=self.w / 2 + math.cos(ang) * dist,
            y=self.h / 2 + math.sin(ang) * dist,
            radio=28 * self.scale,
            velocidad=2.8 * self.scale,
        )

    # ---- movimiento ----
    def _dir_teclado(self, keys) -> Tuple[int, int]:
        dx = dy = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx += 1
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            dy -= 1
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            dy += 1
        return max(-1, min(1, dx)), max(-1, min(1, dy))

    def _mover_jugador(self, dx: int, dy: int) -> None:
        self.jugador.x += dx * self.speed
        self.jugador.y += dy * self.speed
        self.jugador.clamp_ip(self.pantalla.get_rect())

    def _mover_pelotas(self) -> None:
        for p in self.pelotas:
            p.rect.x += int(p.vx)
            p.rect.y += int(p.vy)
            if p.rect.left <= 0 or p.rect.right >= self.w:
                p.vx *= -1
                p.rect.x = max(0, min(p.rect.x, self.w - p.rect.w))
            if p.rect.top <= 0 or p.rect.bottom >= self.h:
                p.vy *= -1
                p.rect.y = max(0, min(p.rect.y, self.h - p.rect.h))

    def _mover_perseguidor(self) -> None:
        assert self.perseguidor is not None
        dx = self.jugador.centerx - self.perseguidor.x
        dy = self.jugador.centery - self.perseguidor.y
        dist = math.hypot(dx, dy) or 1.0
        self.perseguidor.x += self.perseguidor.velocidad * dx / dist
        self.perseguidor.y += self.perseguidor.velocidad * dy / dist
        r = self.perseguidor.radio
        self.perseguidor.x = max(r, min(self.w - r, self.perseguidor.x))
        self.perseguidor.y = max(r, min(self.h - r, self.perseguidor.y))

    def _colision(self) -> bool:
        assert self.perseguidor is not None
        if self.jugador.colliderect(self.perseguidor.hitbox()):
            return True
        return any(self.jugador.colliderect(p.rect) for p in self.pelotas)

    # ---- datos ----
    def _feat_pelota(self, p: Pelota) -> Tuple[float, float, float, float]:
        return (
            float(p.rect.centerx - self.jugador.centerx),
            float(p.rect.centery - self.jugador.centery),
            float(p.vx),
            float(p.vy),
        )

    def construir_sample(self, move_dx: int, move_dy: int) -> Sample:
        assert self.perseguidor is not None
        f: List[float] = []
        for i in range(2):
            if i < len(self.pelotas):
                f.extend(self._feat_pelota(self.pelotas[i]))
            else:
                f.extend([0.0, 0.0, 0.0, 0.0])
        return Sample(
            ball1_dx=f[0],
            ball1_dy=f[1],
            ball1_vx=f[2],
            ball1_vy=f[3],
            ball2_dx=f[4],
            ball2_dy=f[5],
            ball2_vx=f[6],
            ball2_vy=f[7],
            chase_dx=float(self.perseguidor.x - self.jugador.centerx),
            chase_dy=float(self.perseguidor.y - self.jugador.centery),
            player_x=float(self.jugador.centerx),
            player_y=float(self.jugador.centery),
            move_dx=int(move_dx),
            move_dy=int(move_dy),
            accion=dirs_a_accion(move_dx, move_dy),
        )

    def registrar(self, move_dx: int, move_dy: int) -> None:
        self.datos.append(self.construir_sample(move_dx, move_dy))

    def _sample_a_x(self, s: Sample) -> List[float]:
        return [
            s.ball1_dx, s.ball1_dy, s.ball1_vx, s.ball1_vy,
            s.ball2_dx, s.ball2_dy, s.ball2_vx, s.ball2_vy,
            s.chase_dx, s.chase_dy, s.player_x, s.player_y,
        ]

    def exportar_csv(self) -> str:
        if not self.datos:
            return "No hay datos."
        base = os.path.dirname(os.path.abspath(__file__))
        ruta = os.path.join(base, CSV_NAME)
        with open(ruta, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FEATURE_NAMES)
            w.writeheader()
            for s in self.datos:
                w.writerow(asdict(s))

        # Versión escalada para el Perceptrón Multicapa (MLP)
        X = [self._sample_a_x(s) for s in self.datos]
        X_scaled = StandardScaler().fit_transform(X)
        ruta_mlp = os.path.join(base, "datos_esquivar_mlp.csv")
        cols_mlp = FEATURE_NAMES[:12] + ["accion"]
        with open(ruta_mlp, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(cols_mlp)
            for fila, s in zip(X_scaled, self.datos):
                w.writerow([round(float(v), 4) for v in fila] + [s.accion])

        return f"Guardados {CSV_NAME} y datos_esquivar_mlp.csv ({len(self.datos)} filas)."

    # ---- entrenamiento y decisión con Árbol de Decisión y MLP ----
    def entrenar_modelo(self) -> str:
        if len(self.datos) < 10:
            return "Juega en Manual primero (mínimo 10 datos)."
        X = [self._sample_a_x(s) for s in self.datos]
        y = [s.accion for s in self.datos]

        self.modelo_arbol = DecisionTreeClassifier(max_depth=8, random_state=42)
        self.modelo_arbol.fit(X, y)

        self.scaler_mlp = StandardScaler()
        X_scaled = self.scaler_mlp.fit_transform(X)
        self.modelo_mlp = MLPClassifier(hidden_layer_sizes=(32, 16), max_iter=500, random_state=42)
        self.modelo_mlp.fit(X_scaled, y)

        self.modelo_entrenado = True
        return f"Entrenados Árbol y MLP con {len(self.datos)} datos."

    def decision_auto(self) -> Tuple[int, int]:
        if not self.modelo_entrenado:
            return 0, 0
        x = [self._sample_a_x(self.construir_sample(0, 0))]
        if self.tipo_modelo == "mlp" and self.modelo_mlp and self.scaler_mlp:
            accion = int(self.modelo_mlp.predict(self.scaler_mlp.transform(x))[0])
        elif self.modelo_arbol:
            accion = int(self.modelo_arbol.predict(x)[0])
        else:
            return 0, 0
        return accion_a_dirs(accion)

    # ---- menú ----
    def _dibujar_menu(self, msg: str = "") -> None:
        self.pantalla.fill(self.NEGRO)
        titulo = self.fuente.render("MENÚ — Esquivar", True, self.BLANCO)
        self.pantalla.blit(titulo, (self.w // 2 - titulo.get_width() // 2, int(50 * self.scale)))

        lineas = [
            "M — Manual (reinicia dataset)",
            "A — Auto (juega con el modelo elegido abajo)",
            "T — Entrenar (Árbol de Decisión y MLP)",
            "C — Exportar CSV (crudo y normalizado)",
            "F — Fullscreen",
            "Q — Salir",
            "",
        ]
        x0 = int(60 * self.scale)
        y = int(120 * self.scale)
        for op in lineas:
            self.pantalla.blit(self.fuente_chica.render(op, True, self.BLANCO), (x0, y))
            y += self.fuente_chica.get_linesize() + 4

        # Botones extra para elegir con cuál modelo se mueve el personaje
        bw, bh = int(260 * self.scale), int(42 * self.scale)
        self.btn_arbol = pygame.Rect(x0, y, bw, bh)
        self.btn_mlp = pygame.Rect(x0 + bw + int(20 * self.scale), y, bw, bh)
        for rect, clave, texto in (
            (self.btn_arbol, "arbol", "[1] Mover con: Árbol"),
            (self.btn_mlp, "mlp", "[2] Mover con: MLP"),
        ):
            activo = self.tipo_modelo == clave
            color_fondo = (40, 130, 70) if activo else (50, 50, 60)
            color_borde = self.AMARILLO if activo else self.GRIS
            pygame.draw.rect(self.pantalla, color_fondo, rect, border_radius=6)
            pygame.draw.rect(self.pantalla, color_borde, rect, 2, border_radius=6)
            lbl = self.fuente_chica.render(texto, True, self.BLANCO)
            self.pantalla.blit(lbl, lbl.get_rect(center=rect.center))
        y += bh + 14

        self.pantalla.blit(
            self.fuente_chica.render(f"Memoria: {len(self.datos)}", True, self.GRIS),
            (x0, y),
        )
        if msg:
            self.pantalla.blit(
                self.fuente_chica.render(msg, True, self.AMARILLO),
                (x0, y + self.fuente_chica.get_linesize() + 8),
            )
        pygame.display.flip()

    def mostrar_menu(self) -> None:
        msg = ""
        esperando = True
        while esperando and self.corriendo:
            self._dibujar_menu(msg)
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    self.corriendo = False
                    esperando = False
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    if self.btn_arbol.collidepoint(e.pos):
                        self.tipo_modelo = "arbol"
                        msg = "Modelo elegido: Árbol de Decisión"
                    elif self.btn_mlp.collidepoint(e.pos):
                        self.tipo_modelo = "mlp"
                        msg = "Modelo elegido: Perceptrón Multicapa (MLP)"
                elif e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_m:
                        self.modo_auto = False
                        self.datos.clear()
                        self.modelo_arbol = None
                        self.modelo_mlp = None
                        self.scaler_mlp = None
                        self.modelo_entrenado = False
                        self.colisiones = 0
                        self._reset()
                        esperando = False
                    elif e.key == pygame.K_1:
                        self.tipo_modelo = "arbol"
                        msg = "Modelo elegido: Árbol de Decisión"
                    elif e.key == pygame.K_2:
                        self.tipo_modelo = "mlp"
                        msg = "Modelo elegido: Perceptrón Multicapa (MLP)"
                    elif e.key == pygame.K_a:
                        # Entra a auto aunque esté vacío: verán que no se mueve hasta implementarlo
                        self.modo_auto = True
                        self._reset()
                        esperando = False
                    elif e.key == pygame.K_t:
                        msg = self.entrenar_modelo()
                    elif e.key == pygame.K_c:
                        msg = self.exportar_csv()
                    elif e.key == pygame.K_f:
                        self._toggle_fs()
                    elif e.key == pygame.K_q:
                        self.corriendo = False
                        esperando = False

    def _toggle_fs(self) -> None:
        self._fullscreen = not self._fullscreen
        if self._fullscreen:
            info = pygame.display.Info()
            self.pantalla = pygame.display.set_mode(
                (info.current_w, info.current_h), pygame.FULLSCREEN
            )
        else:
            self.pantalla = pygame.display.set_mode(self._ventana)
        self.w, self.h = self.pantalla.get_size()
        self.fondo = pygame.transform.smoothscale(self.fondo, (self.w, self.h))
        self._reset()

    def _dibujar(self) -> None:
        self.pantalla.blit(self.fondo, (0, 0))
        pygame.draw.line(
            self.pantalla, (255, 255, 255), (self.w // 2, self.h // 2 - 10), (self.w // 2, self.h // 2 + 10), 1
        )
        pygame.draw.line(
            self.pantalla, (255, 255, 255), (self.w // 2 - 10, self.h // 2), (self.w // 2 + 10, self.h // 2), 1
        )

        self.frame_tick += 1
        if self.frame_tick >= 8:
            self.frame_i = (self.frame_i + 1) % len(self.frames)
            self.frame_tick = 0
        self.pantalla.blit(self.frames[self.frame_i], self.jugador.topleft)

        for i, p in enumerate(self.pelotas):
            self.pantalla.blit(self.ball_img if i % 2 == 0 else self.ball_img2, p.rect.topleft)

        assert self.perseguidor is not None
        pygame.draw.circle(
            self.pantalla,
            (220, 60, 60),
            (int(self.perseguidor.x), int(self.perseguidor.y)),
            int(self.perseguidor.radio),
        )
        pygame.draw.circle(
            self.pantalla,
            (255, 200, 200),
            (int(self.perseguidor.x), int(self.perseguidor.y)),
            int(self.perseguidor.radio),
            3,
        )

        modelo_txt = "MLP" if self.tipo_modelo == "mlp" else "ARBOL"
        modo = f"AUTO-{modelo_txt}" if self.modo_auto else "MANUAL"
        hud = f"[{modo}] {len(self.datos)}  golpes={self.colisiones}"
        self.pantalla.blit(self.fuente_chica.render(hud, True, self.AMARILLO), (10, 8))

    def jugar(self) -> None:
        reloj = pygame.time.Clock()
        while self.corriendo:
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    self.corriendo = False
                    return
                if e.type == pygame.KEYDOWN:
                    if e.key in (pygame.K_ESCAPE, pygame.K_p):
                        return
                    if e.key == pygame.K_q:
                        self.corriendo = False
                        return
                    if e.key == pygame.K_f:
                        self._toggle_fs()

            keys = pygame.key.get_pressed()
            if self.modo_auto:
                dx, dy = self.decision_auto()
            else:
                dx, dy = self._dir_teclado(keys)
                self.registrar(dx, dy)

            self._mover_jugador(dx, dy)
            self._mover_pelotas()
            self._mover_perseguidor()
            self.frames_vivos += 1

            if self._colision():
                self.colisiones += 1
                self._reset()

            self._dibujar()
            pygame.display.flip()
            reloj.tick(45)

    def loop(self) -> None:
        while self.corriendo:
            self.mostrar_menu()
            if self.corriendo:
                self.jugar()
        pygame.quit()


if __name__ == "__main__":
    Juego().loop()
