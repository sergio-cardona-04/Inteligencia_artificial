import os
import sys
import json

import cv2
import numpy as np
import torch
import torch.nn as nn
import tkinter as tk
from tkinter import messagebox

from interfaz_video import VisorVideo

# ----------------------------------------------------------------------------
# Configuración
# ----------------------------------------------------------------------------
AQUI = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(AQUI, 'desastres.pth')
CLASES_PATH = os.path.join(AQUI, 'desastres_clases.json')

# Tamaño fijo que espera el modelo (alto, ancho, canales RGB): igual que el notebook
IMG_H, IMG_W, IMG_C = 21, 28, 3


# ----------------------------------------------------------------------------
# Modelo (debe ser IDÉNTICO al del notebook, sección 11)
# ----------------------------------------------------------------------------
def crear_modelo(n_clases):
    return nn.Sequential(
        nn.Conv2d(IMG_C, 32, kernel_size=3, padding=1),
        nn.LeakyReLU(0.1),
        nn.MaxPool2d(2, ceil_mode=True),
        nn.Dropout(0.5),
        nn.Flatten(),
        nn.Linear(32 * 11 * 14, 32),
        nn.LeakyReLU(0.1),
        nn.Dropout(0.5),
        nn.Linear(32, n_clases),
    )


def cargar_modelo(device):
    """Carga los nombres de clase y los pesos entrenados."""
    with open(CLASES_PATH, encoding='utf-8') as f:
        clases = json.load(f)['clases']
    modelo = crear_modelo(len(clases)).to(device)
    modelo.load_state_dict(torch.load(MODEL_PATH, map_location=device, weights_only=True))
    modelo.eval()   # desactiva el Dropout
    return modelo, clases


# ----------------------------------------------------------------------------
# Clasificación del fotograma
# ----------------------------------------------------------------------------

@torch.no_grad()
def clasificar(modelo, frame_bgr, device):
    # OpenCV entrega BGR; la red se entrenó con RGB
    rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    # Reducir a 28x21 (INTER_AREA es el mejor método para reducir mucho una imagen)
    chico = cv2.resize(rgb, (IMG_W, IMG_H), interpolation=cv2.INTER_AREA)
    # (alto, ancho, 3) -> (1, 3, alto, ancho), normalizado a [0, 1]
    x = torch.from_numpy(chico).float().div(255.0).permute(2, 0, 1).unsqueeze(0).to(device)
    return torch.softmax(modelo(x), dim=1)[0].cpu().numpy()

def main():
    root = tk.Tk()
    root.withdraw()
    try:
        for archivo in (MODEL_PATH, CLASES_PATH):
            if not os.path.isfile(archivo):
                raise FileNotFoundError(
                    f'Falta {os.path.basename(archivo)}. Ejecuta CNNdesastres.ipynb '
                    '(secciones 1 a 14) y guarda los archivos junto a este script.')
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        modelo, clases = cargar_modelo(device)
    except Exception as error:
        messagebox.showerror('No se pudo cargar el modelo', str(error), parent=root)
        root.destroy()
        return
    visor = VisorVideo(root, modelo, clases, device, clasificar)
    root.deiconify()
    if len(sys.argv) > 1:
        root.after(100, lambda: visor.abrir_video(sys.argv[1]))
    root.mainloop()


if __name__ == '__main__':
    main()
