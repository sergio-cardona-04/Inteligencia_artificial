"""
mover_fotogramas.py
-------------------
Mueve las imágenes de  fotogramas_extraidos/  a una de las carpetas de clase
que están dentro de  dataset/  (incendio, inundacion, terremoto, tornado, tsunami).

Uso:
    python mover_fotogramas.py

El script te muestra las carpetas del dataset, tú eliges a cuál mover y te pide
confirmación antes de mover nada. Puedes repetirlo varias veces seguidas
(por ejemplo, primero los de tornado y luego los de tsunami).

Notas:
    - Las imágenes se MUEVEN (ya no quedan en fotogramas_extraidos).
    - Si fotogramas_extraidos tiene subcarpetas (porque escribiste una clase en
      extraer_fotogramas.py), también se mueven las imágenes de dentro y las
      subcarpetas que queden vacías se borran.
    - Si en la carpeta destino ya existe un archivo con el mismo nombre, NO se
      sobreescribe: el nuevo se guarda con un número al final.

Los dos scripts y las carpetas deben estar juntos:
    mi_proyecto/
    ├── mover_fotogramas.py
    ├── fotogramas_extraidos/
    └── dataset/
"""

import os
import shutil

AQUI = os.path.dirname(os.path.abspath(__file__))
CARPETA_ORIGEN = os.path.join(AQUI, 'fotogramas_extraidos')
CARPETA_DATASET = os.path.join(AQUI, 'dataset')
EXTENSIONES = ('.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.webp')


def listar_imagenes(carpeta):
    """Rutas de todas las imágenes dentro de la carpeta (incluye subcarpetas)."""
    rutas = []
    for raiz, _, archivos in os.walk(carpeta):
        for nombre in sorted(archivos):
            if nombre.lower().endswith(EXTENSIONES):
                rutas.append(os.path.join(raiz, nombre))
    return rutas


def listar_clases(dataset):
    """Nombres de las subcarpetas del dataset (una por clase), en orden alfabético."""
    return sorted(d for d in os.listdir(dataset) if os.path.isdir(os.path.join(dataset, d)))


def ruta_libre(carpeta, nombre):
    """Devuelve una ruta que no exista en `carpeta` (agrega _1, _2... si hace falta)."""
    base, ext = os.path.splitext(nombre)
    destino = os.path.join(carpeta, nombre)
    n = 1
    while os.path.exists(destino):
        destino = os.path.join(carpeta, '{}_{}{}'.format(base, n, ext))
        n += 1
    return destino


def borrar_subcarpetas_vacias(carpeta):
    """Borra las subcarpetas vacías de `carpeta` (la carpeta raíz se queda)."""
    for raiz, dirs, _ in os.walk(carpeta, topdown=False):
        if raiz == carpeta:
            continue
        if not os.listdir(raiz):
            os.rmdir(raiz)


def main():
    if not os.path.isdir(CARPETA_ORIGEN):
        print('No existe la carpeta:', CARPETA_ORIGEN)
        print('Primero extrae fotogramas con extraer_fotogramas.py.')
        return
    if not os.path.isdir(CARPETA_DATASET):
        print('No existe la carpeta:', CARPETA_DATASET)
        print('Deja este script junto a la carpeta "dataset".')
        return

    clases = listar_clases(CARPETA_DATASET)
    if not clases:
        print('La carpeta dataset no tiene subcarpetas de clases.')
        return

    while True:
        imagenes = listar_imagenes(CARPETA_ORIGEN)
        if not imagenes:
            print('\nNo quedan imágenes en fotogramas_extraidos. ¡Listo!')
            break

        print('\nImágenes en fotogramas_extraidos: {}'.format(len(imagenes)))
        print('¿A qué carpeta del dataset las quieres mover?')
        for i, clase in enumerate(clases, start=1):
            print('  {}) {}'.format(i, clase))
        print('  0) Salir')

        eleccion = input('Elige un número: ').strip()
        if eleccion == '0':
            break
        if not eleccion.isdigit() or not (1 <= int(eleccion) <= len(clases)):
            print('Opción no válida. Escribe un número de la lista.')
            continue

        clase = clases[int(eleccion) - 1]
        destino = os.path.join(CARPETA_DATASET, clase)

        confirma = input('Se moverán {} imágenes a dataset/{}. ¿Continuar? (s/n): '
                         .format(len(imagenes), clase)).strip().lower()
        if confirma not in ('s', 'si', 'sí', 'y'):
            print('Cancelado. No se movió nada.')
            continue

        movidas = 0
        for ruta in imagenes:
            shutil.move(ruta, ruta_libre(destino, os.path.basename(ruta)))
            movidas += 1
        borrar_subcarpetas_vacias(CARPETA_ORIGEN)
        print('Listo: {} imágenes movidas a dataset/{}.'.format(movidas, clase))

    print('Fin.')


if __name__ == '__main__':
    main()
