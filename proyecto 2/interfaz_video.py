"""Interfaz de escritorio para reproducir videos y consultar sus predicciones."""

import os
import time
import tkinter as tk
from tkinter import filedialog, messagebox

import cv2
import numpy as np
from PIL import Image, ImageTk


COLORES = {
    'fondo': '#101619', 'panel': '#192226', 'video': '#0b1012',
    'borde': '#2c393e', 'texto': '#f1f5f2', 'secundario': '#a0b2b8',
    'acento': '#79ddc2', 'hover': '#9cebd6', 'boton': '#26363d',
}


def tiempo_video(segundos):
    segundos = max(0, int(segundos))
    horas, resto = divmod(segundos, 3600)
    minutos, segundos = divmod(resto, 60)
    return (f'{horas}:{minutos:02d}:{segundos:02d}' if horas
            else f'{minutos:02d}:{segundos:02d}')


class VisorVideo:
    """Mantiene la presentación separada del modelo y del preprocesamiento."""

    def __init__(self, root, modelo, clases, device, clasificador):
        self.root, self.modelo, self.clases = root, modelo, clases
        self.device, self.clasificador = device, clasificador
        self.cap = None
        self.tarea = self.tarea_resize = None
        self.frame = self.foto = None
        self.pausa, self.finalizado = True, False
        self.fps, self.total, self.posicion = 30.0, 0, 0
        root.title('Visor de desastres | Análisis de video')
        root.configure(bg=COLORES['fondo'])
        ancho = min(1280, root.winfo_screenwidth() - 60)
        alto = min(800, root.winfo_screenheight() - 100)
        root.geometry(f'{ancho}x{alto}')
        root.minsize(940, 660)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)
        self._construir()
        root.protocol('WM_DELETE_WINDOW', self.cerrar)
        root.bind('<space>', self._espacio)
        root.bind('<Control-o>', lambda event: self.abrir_video())
        for tecla in ('<Escape>', 'q', 'Q'):
            root.bind(tecla, lambda event: self.cerrar())

    def _texto(self, padre, texto, tam=11, color='texto', negrita=False):
        return tk.Label(padre, text=texto, bg=padre.cget('bg'),
                        fg=COLORES[color], font=('Segoe UI', tam, 'bold' if negrita else 'normal'),
                        anchor='w')

    def _boton(self, padre, texto, comando, principal=False):
        fondo = COLORES['acento' if principal else 'boton']
        hover = COLORES['hover' if principal else 'borde']
        tinta = COLORES['fondo' if principal else 'texto']
        boton = tk.Button(padre, text=texto, command=comando, bg=fondo, fg=tinta,
                          activebackground=hover, activeforeground=tinta,
                          disabledforeground=COLORES['secundario'],
                          font=('Segoe UI', 10, 'bold'), relief='flat', bd=0,
                          padx=18, pady=10, cursor='hand2',
                          highlightthickness=1, highlightbackground=fondo,
                          highlightcolor=COLORES['acento'])
        boton.bind('<Enter>', lambda event: boton.configure(bg=hover))
        boton.bind('<Leave>', lambda event: boton.configure(bg=fondo))
        return boton

    def _construir(self):
        cabecera = tk.Frame(self.root, bg=COLORES['fondo'])
        cabecera.grid(row=0, column=0, sticky='ew', padx=24, pady=(22, 20))
        cabecera.columnconfigure(0, weight=1)
        self._texto(cabecera, 'ANÁLISIS DE VIDEO', 9, 'acento', True).grid(row=0, column=0, sticky='w')
        self._texto(cabecera, 'Visor de desastres', 23, negrita=True).grid(row=1, column=0, sticky='w', pady=(3, 0))
        self._boton(cabecera, '+  Abrir video', self.abrir_video, True).grid(row=0, column=1, rowspan=2)

        cuerpo = tk.Frame(self.root, bg=COLORES['fondo'])
        cuerpo.grid(row=1, column=0, sticky='nsew', padx=24)
        cuerpo.columnconfigure(0, weight=1)
        cuerpo.rowconfigure(0, weight=1)
        reproductor = tk.Frame(cuerpo, bg=COLORES['panel'], highlightthickness=1,
                              highlightbackground=COLORES['borde'])
        reproductor.grid(row=0, column=0, sticky='nsew', padx=(0, 18))
        reproductor.columnconfigure(0, weight=1)
        reproductor.rowconfigure(1, weight=1)
        fila_video = tk.Frame(reproductor, bg=COLORES['panel'])
        fila_video.grid(row=0, column=0, sticky='ew', padx=16, pady=12)
        self._texto(fila_video, 'VISTA DEL VIDEO', 9, 'secundario', True).pack(side='left')
        self.estado = self._texto(fila_video, '●  Sin video', 9, 'secundario')
        self.estado.pack(side='right')
        self.lienzo = tk.Canvas(reproductor, bg=COLORES['video'], bd=0,
                                highlightthickness=0, width=1, height=1)
        self.lienzo.grid(row=1, column=0, sticky='nsew')
        self.lienzo.bind('<Configure>', self._redimensionar)
        archivo = tk.Frame(reproductor, bg=COLORES['panel'])
        archivo.grid(row=2, column=0, sticky='ew', padx=16, pady=(12, 14))
        self.nombre = self._texto(archivo, 'Ningún archivo seleccionado', 10)
        self.nombre.pack(fill='x')
        self.detalles = self._texto(archivo, 'Abre un video para comenzar el análisis.', 9, 'secundario')
        self.detalles.pack(fill='x', pady=(3, 0))

        lateral = tk.Frame(cuerpo, bg=COLORES['panel'], width=278,
                           highlightthickness=1, highlightbackground=COLORES['borde'])
        lateral.grid(row=0, column=1, sticky='ns')
        lateral.grid_propagate(False)
        lateral.columnconfigure(0, weight=1)
        self._texto(lateral, 'RESULTADO DEL FOTOGRAMA', 8, 'secundario', True).grid(
            row=0, column=0, sticky='w', padx=22, pady=(16, 8))
        self.prediccion = self._texto(lateral, 'En espera', 21, negrita=True)
        self.prediccion.grid(row=1, column=0, sticky='w', padx=22)
        self.confianza = self._texto(lateral, '—', 38, 'acento', True)
        self.confianza.grid(row=2, column=0, sticky='w', padx=20, pady=(2, 0))
        self._texto(lateral, 'Probabilidad del modelo', 9, 'secundario').grid(
            row=3, column=0, sticky='w', padx=22)
        tk.Frame(lateral, bg=COLORES['borde'], height=1).grid(
            row=4, column=0, sticky='ew', padx=22, pady=12)
        self._texto(lateral, 'PROBABILIDAD POR CLASE', 8, 'secundario', True).grid(
            row=5, column=0, sticky='w', padx=22, pady=(0, 10))
        self.filas = []
        for i, clase in enumerate(self.clases):
            fila = tk.Frame(lateral, bg=COLORES['panel'])
            fila.grid(row=6 + i, column=0, sticky='ew', padx=22, pady=(0, 8))
            fila.columnconfigure(0, weight=1)
            etiqueta = self._texto(fila, clase.capitalize(), 9)
            etiqueta.grid(row=0, column=0, sticky='w')
            valor = self._texto(fila, '—', 9, 'secundario')
            valor.grid(row=0, column=1, sticky='e')
            barra = tk.Canvas(fila, bg=COLORES['borde'], height=3, width=1, highlightthickness=0)
            barra.grid(row=1, column=0, columnspan=2, sticky='ew', pady=(5, 0))
            self.filas.append((etiqueta, valor, barra))

        controles = tk.Frame(self.root, bg=COLORES['fondo'])
        controles.grid(row=2, column=0, sticky='ew', padx=24, pady=(16, 0))
        controles.columnconfigure(1, weight=1)
        self.reproducir = self._boton(controles, 'Reproducir', self.alternar_pausa, True)
        self.reproducir.configure(width=12)
        self.reproducir.grid(row=0, column=0, rowspan=2, padx=(0, 18))
        self.linea = tk.Canvas(controles, bg=COLORES['fondo'], height=26, width=1,
                               highlightthickness=1, highlightbackground=COLORES['fondo'],
                               highlightcolor=COLORES['acento'], cursor='hand2', takefocus=True)
        self.linea.grid(row=0, column=1, sticky='ew')
        self.linea.bind('<Button-1>', self._buscar_click)
        self.linea.bind('<Configure>', lambda event: self._dibujar_progreso())
        self.linea.bind('<Left>', lambda event: self.buscar(self.posicion / self.fps - 5))
        self.linea.bind('<Right>', lambda event: self.buscar(self.posicion / self.fps + 5))
        self.reloj = self._texto(controles, '00:00 / 00:00', 9, 'secundario')
        self.reloj.grid(row=1, column=1, sticky='w')
        self.reiniciar = self._boton(controles, 'Reiniciar', lambda: self.buscar(0))
        self.reiniciar.grid(row=0, column=2, rowspan=2, padx=(18, 0))
        self.reproducir.configure(state='disabled')
        self.reiniciar.configure(state='disabled')
        pie = tk.Frame(self.root, bg=COLORES['fondo'])
        pie.grid(row=3, column=0, sticky='ew', padx=24, pady=(14, 16))
        self._texto(pie, 'Espacio · Pausa     Ctrl+O · Abrir     Q / Esc · Salir', 9, 'secundario').pack(side='left')
        self._texto(pie, f'{len(self.clases)} clases  /  {str(self.device).upper()}', 9, 'secundario').pack(side='right')

    def abrir_video(self, ruta=None):
        estaba_reproduciendo = self.cap is not None and not self.pausa
        if estaba_reproduciendo:
            self.alternar_pausa()
        if ruta is None:
            ruta = filedialog.askopenfilename(parent=self.root, title='Abrir video para analizar',
                filetypes=[('Videos', '*.mp4 *.avi *.mov *.mkv *.wmv *.webm *.flv'),
                           ('Todos los archivos', '*.*')])
        if not ruta:
            if estaba_reproduciendo:
                self.alternar_pausa()
            return
        nueva = cv2.VideoCapture(os.fspath(ruta))
        ok, frame = nueva.read() if nueva.isOpened() else (False, None)
        if not ok:
            nueva.release()
            messagebox.showerror('No se pudo abrir el video',
                                 'El archivo no existe, está dañado o su formato no es compatible.', parent=self.root)
            if estaba_reproduciendo:
                self.alternar_pausa()
            return
        self._cancelar()
        if self.cap is not None:
            self.cap.release()
        self.cap = nueva
        fps = nueva.get(cv2.CAP_PROP_FPS)
        self.fps = float(fps) if np.isfinite(fps) and fps > 0 else 30.0
        total = nueva.get(cv2.CAP_PROP_FRAME_COUNT)
        self.total = int(total) if np.isfinite(total) and total > 0 else 0
        self.posicion = 1
        self.pausa, self.finalizado = False, False
        nombre = os.path.basename(ruta)
        self.nombre.configure(text=nombre if len(nombre) <= 58 else nombre[:38] + '…' + nombre[-17:])
        h, w = frame.shape[:2]
        self.detalles.configure(text=f'{w} × {h} px   ·   {self.fps:.1f} fps')
        self.reproducir.configure(state='normal')
        self.reiniciar.configure(state='normal')
        self._mostrar(frame)
        self._estado()
        self.siguiente = time.perf_counter() + 1 / self.fps
        self._programar()

    def _mostrar(self, frame):
        self.frame = frame
        probs = self.clasificador(self.modelo, frame, self.device)
        ganador = int(np.argmax(probs))
        self.prediccion.configure(text=self.clases[ganador].capitalize())
        self.confianza.configure(text=f'{probs[ganador] * 100:.1f}%')
        for i, (etiqueta, valor, barra) in enumerate(self.filas):
            color = COLORES['acento' if i == ganador else 'secundario']
            etiqueta.configure(fg=color)
            valor.configure(text=f'{probs[i] * 100:.1f}%', fg=color)
            barra.delete('all')
            barra.create_rectangle(0, 0, barra.winfo_width() * float(probs[i]), 3, fill=color, outline='')
        self._dibujar_video()
        self._dibujar_progreso()

    def _dibujar_video(self):
        self.lienzo.delete('all')
        ancho, alto = self.lienzo.winfo_width(), self.lienzo.winfo_height()
        if self.frame is None:
            self.lienzo.create_text(ancho / 2, alto / 2 - 14, text='Tu video, en detalle.',
                fill=COLORES['texto'], font=('Segoe UI', 23, 'bold'))
            self.lienzo.create_text(ancho / 2, alto / 2 + 24, text='Selecciona un archivo con «Abrir video».',
                fill=COLORES['secundario'], font=('Segoe UI', 11))
            return
        h, w = self.frame.shape[:2]
        escala = min(max(1, ancho) / w, max(1, alto) / h)
        imagen = cv2.resize(self.frame, (max(1, round(w * escala)), max(1, round(h * escala))),
                            interpolation=cv2.INTER_AREA if escala < 1 else cv2.INTER_LINEAR)
        self.foto = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(imagen, cv2.COLOR_BGR2RGB)), master=self.root)
        self.lienzo.create_image(ancho / 2, alto / 2, image=self.foto)

    def _redimensionar(self, event):
        if self.tarea_resize is not None:
            self.root.after_cancel(self.tarea_resize)
        self.tarea_resize = self.root.after(60, self._terminar_resize)

    def _terminar_resize(self):
        self.tarea_resize = None
        self._dibujar_video()

    def _dibujar_progreso(self):
        self.linea.delete('all')
        ancho = max(1, self.linea.winfo_width() - 12)
        proporcion = min(1.0, self.posicion / self.total) if self.total else 0
        fin = 6 + ancho * proporcion
        self.linea.create_line(6, 13, ancho + 6, 13, fill=COLORES['borde'], width=4)
        if proporcion:
            self.linea.create_line(6, 13, fin, 13, fill=COLORES['acento'], width=4)
        self.linea.create_oval(fin - 5, 8, fin + 5, 18, fill=COLORES['acento'], outline='')
        duracion = tiempo_video(self.total / self.fps) if self.total else '--:--'
        self.reloj.configure(text=f'{tiempo_video(self.posicion / self.fps)} / {duracion}')

    def _programar(self):
        espera = max(1, int((self.siguiente - time.perf_counter()) * 1000))
        self.tarea = self.root.after(espera, self._avanzar)

    def _avanzar(self):
        self.tarea = None
        if self.pausa or self.cap is None:
            return
        ok, frame = self.cap.read()
        if not ok:
            self.pausa, self.finalizado = True, True
            self._estado()
            return
        self.posicion += 1
        self._mostrar(frame)
        self.siguiente += 1 / self.fps
        # Omitir fotogramas atrasados conserva la velocidad de reproducción.
        atrasados = max(0, int((time.perf_counter() - self.siguiente) * self.fps))
        for _ in range(atrasados):
            if not self.cap.grab():
                break
            self.posicion += 1
            self.siguiente += 1 / self.fps
        self._programar()

    def _cancelar(self):
        if self.tarea is not None:
            self.root.after_cancel(self.tarea)
            self.tarea = None

    def _estado(self):
        texto = 'Finalizado' if self.finalizado else ('En pausa' if self.pausa else 'Reproduciendo')
        self.estado.configure(text='●  ' + texto, fg=COLORES['secundario' if self.pausa else 'acento'])
        self.reproducir.configure(text='Volver a ver' if self.finalizado else ('Reproducir' if self.pausa else 'Pausar'))

    def _espacio(self, event):
        self.alternar_pausa()
        return 'break'

    def alternar_pausa(self):
        if self.cap is None:
            return
        if self.finalizado:
            self.buscar(0)
        self.pausa = not self.pausa
        self._cancelar()
        if not self.pausa:
            self.siguiente = time.perf_counter() + 1 / self.fps
            self._programar()
        self._estado()

    def _buscar_click(self, event):
        self.linea.focus_set()
        if self.total:
            proporcion = max(0, min(1, (event.x - 6) / max(1, self.linea.winfo_width() - 12)))
            self.buscar(proporcion * (self.total - 1) / self.fps)

    def buscar(self, segundos):
        if self.cap is None or not self.total:
            return
        destino = max(0, min(self.total - 1, int(segundos * self.fps)))
        anterior = self.cap.get(cv2.CAP_PROP_POS_FRAMES)
        if not self.cap.set(cv2.CAP_PROP_POS_FRAMES, destino):
            return
        ok, frame = self.cap.read()
        if not ok:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, anterior)
            return
        self._cancelar()
        self.posicion, self.finalizado = destino + 1, False
        self._mostrar(frame)
        self._estado()
        if not self.pausa:
            self.siguiente = time.perf_counter() + 1 / self.fps
            self._programar()

    def cerrar(self):
        self._cancelar()
        if self.tarea_resize is not None:
            self.root.after_cancel(self.tarea_resize)
        if self.cap is not None:
            self.cap.release()
        self.root.destroy()
