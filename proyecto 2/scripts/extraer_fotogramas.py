import os
import sys

import cv2
import numpy as np
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog

AQUI = os.path.dirname(os.path.abspath(__file__))
CARPETA_SALIDA = os.path.join(AQUI, 'fotogramas_extraidos')

POR_SEGUNDO = 2            
IMG_H, IMG_W = 21, 28      

def guardar_png(ruta, imagen):
    """Guarda un PNG; funciona aunque la ruta tenga acentos (cv2.imwrite falla en Windows)."""
    ok, buf = cv2.imencode('.png', imagen)
    if not ok:
        raise IOError('No se pudo codificar la imagen: ' + ruta)
    buf.tofile(ruta)

def extraer_seccion(cap, fps, inicio, fin, carpeta, prefijo, por_segundo=POR_SEGUNDO):
    os.makedirs(carpeta, exist_ok=True)

    f_ini = int(round(inicio * fps))
    f_fin = int(round(fin * fps))          
    paso = fps / por_segundo               

    objetivos = []
    k = 0
    while True:
        idx = int(round(f_ini + k * paso))
        if idx >= f_fin:
            break
        if not objetivos or idx != objetivos[-1]:
            objetivos.append(idx)
        k += 1
    if not objetivos:
        return 0

    # Ir al inicio y avanzar fotograma por fotograma: es lo más exacto con cualquier códec
    cap.set(cv2.CAP_PROP_POS_FRAMES, f_ini)
    guardadas = 0
    pos = 0
    idx = f_ini
    while pos < len(objetivos):
        if not cap.grab():                 # se acabó el video antes de lo esperado
            break
        if idx == objetivos[pos]:
            ok, frame = cap.retrieve()
            if ok:
                chico = cv2.resize(frame, (IMG_W, IMG_H), interpolation=cv2.INTER_AREA)
                nombre = '{}_f{:06d}.png'.format(prefijo, idx)
                guardar_png(os.path.join(carpeta, nombre), chico)
                guardadas += 1
            pos += 1
        idx += 1
    return guardadas

def pedir_segundos(duracion):
    """Pide inicio y fin. Devuelve (inicio, fin) o None si cancelan."""
    while True:
        inicio = simpledialog.askfloat(
            'Segundo inicial',
            'Segundo donde EMPIEZA la sección\n(el video dura {:.1f} s):'.format(duracion),
            initialvalue=0, minvalue=0, maxvalue=duracion)
        if inicio is None:
            return None
        fin = simpledialog.askfloat(
            'Segundo final',
            'Segundo donde TERMINA la sección\n(ese segundo ya no se incluye):',
            initialvalue=round(duracion, 2), minvalue=0, maxvalue=duracion)
        if fin is None:
            return None
        if fin <= inicio:
            messagebox.showwarning('Sección inválida',
                                   'El segundo final debe ser mayor que el inicial.')
            continue
        return inicio, fin

def main():
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)   # que los cuadros no queden escondidos detrás

    ruta = sys.argv[1] if len(sys.argv) > 1 else filedialog.askopenfilename(
        title='Elige el video',
        filetypes=[('Videos', '*.mp4 *.avi *.mov *.mkv *.wmv *.webm *.flv'),
                   ('Todos los archivos', '*.*')])
    if not ruta:
        print('No se eligió ningún video.')
        return

    cap = cv2.VideoCapture(ruta)
    if not cap.isOpened():
        messagebox.showerror('Error', 'No se pudo abrir el video:\n' + ruta)
        return
    fps = cap.get(cv2.CAP_PROP_FPS)
    total = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    if not fps or fps != fps or fps <= 0 or not total or total <= 0:
        messagebox.showerror('Error', 'No se pudo leer la duración o los fps del video.')
        return
    duracion = total / fps
    prefijo = os.path.splitext(os.path.basename(ruta))[0]
    print('Video: {} | {:.1f} fps | {:.1f} s'.format(os.path.basename(ruta), fps, duracion))

    while True:
        seccion = pedir_segundos(duracion)
        if seccion is None:
            break
        inicio, fin = seccion

        clase = simpledialog.askstring(
            'Clase (opcional)',
            'Nombre de la clase (ej. tornado).\nDéjalo vacío para guardar sin subcarpeta:')
        clase = (clase or '').strip()
        carpeta = os.path.join(CARPETA_SALIDA, clase) if clase else CARPETA_SALIDA

        n = extraer_seccion(cap, fps, inicio, fin, carpeta, prefijo)
        resumen = '{} imágenes ({}x{} px) del segundo {:g} al {:g}\nGuardadas en:\n{}'.format(
            n, IMG_W, IMG_H, inicio, fin, carpeta)
        print(resumen.replace('\n', ' '))
        messagebox.showinfo('Listo', resumen)

        if not messagebox.askyesno('Otra sección',
                                   '¿Quieres extraer otra sección de este mismo video?'):
            break

    cap.release()
    root.destroy()

if __name__ == '__main__':
    main()