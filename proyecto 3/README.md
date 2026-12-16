# Generador de imágenes estilo óleo impresionista

Proyecto de IA: se toma un modelo de difusión ya entrenado (**Stable Diffusion 1.5**)
y se le hace **fine-tuning con LoRA** usando ~60 pinturas impresionistas al óleo
de dominio público del Art Institute of Chicago (Monet, Renoir, Pissarro, Caillebotte,
Van Gogh, etc.). Después del entrenamiento, el modelo pinta cualquier cosa que le pidas
"al estilo impresionista".

Todo corre **en tu computadora** (no hace falta Google Colab ni internet después de instalar).

---

## Requisitos

| | Mínimo | Recomendado |
|---|---|---|
| Sistema | Windows 10/11, macOS o Linux | — |
| Python | **3.10 o 3.11** (3.12+ puede dar problemas) | 3.11 |
| RAM | 12 GB | 16 GB o más |
| Disco libre | ~12 GB (modelo 4.3 GB + PyTorch + dependencias) | 20 GB |
| GPU | No es obligatoria | NVIDIA con 6 GB+ de VRAM |

Tiempo aproximado del entrenamiento completo (600 pasos a 512 px):

- **GPU NVIDIA (6–12 GB):** 15 a 40 minutos.
- **Mac con chip M1/M2/M3:** 1 a 3 horas.
- **Sólo CPU (laptop normal):** unas 13 horas con la configuración por defecto (medido: ~78 s por paso en un Ryzen 7 5700U), o unas 3 horas con `--acumulacion 1`. Deja la laptop conectada a la corriente.

Generar una imagen tarda unos segundos con GPU y alrededor de 4 minutos (25 pasos) con CPU.

> Python se descarga de https://www.python.org/downloads/release/python-3119/ .
> En Windows, los comandos de instalación usan el lanzador `py` de Python.

---

## Pasos

Abre PowerShell en la carpeta del proyecto. Todos los comandos de Windows de esta
guía se ejecutan desde ahí, sin entrar en `codigo` ni activar el entorno virtual.
Se usa directamente el Python de `.venv`; no hace falta cambiar `PATH`, permisos
ni la política de ejecución de PowerShell.

### 1. Instalar (sólo la primera vez, ~15–30 min según tu internet)

Si ya tienes `.venv`, las dependencias y el modelo descargado, pasa al paso 2 o 3.

En **Windows / PowerShell**, verifica Python y crea el entorno (omite la creación
si `.venv` ya existe). Si usas Python 3.10, cambia `-3.11` por `-3.10`:

```powershell
py -3.11 --version
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
```

Instala **una sola** de estas dos variantes de PyTorch, según tu equipo.
Para comprobar si el controlador de NVIDIA reconoce la GPU, ejecuta `nvidia-smi`;
es una consulta, no instala ni configura controladores.

Con **GPU NVIDIA** (los paquetes incluyen el runtime CUDA 12.8):

```powershell
.\.venv\Scripts\python.exe -m pip install torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cu128
```

Con **CPU**, sin GPU NVIDIA:

```powershell
.\.venv\Scripts\python.exe -m pip install torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cpu
```

Después instala las demás dependencias y descarga el modelo:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe .\codigo\descargar_modelo.py
```

Ejecuta los comandos uno por uno y, si alguno falla, resuelve el error antes de
continuar. Los paquetes quedan en `.venv` y el modelo base Stable Diffusion 1.5
(~4.3 GB) en la caché de Hugging Face de tu usuario.

En **Mac / Linux**, desde la carpeta del proyecto:

```bash
python3.11 -m venv .venv
./.venv/bin/python -m pip install --upgrade pip
```

En Mac, instala PyTorch con:

```bash
./.venv/bin/python -m pip install torch==2.7.1 torchvision==0.22.1
```

En Linux, usa la variante CUDA si tienes GPU NVIDIA, o la de CPU:

```bash
# GPU NVIDIA (elige sólo una variante)
./.venv/bin/python -m pip install torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cu128
# CPU
./.venv/bin/python -m pip install torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cpu
```

Después, en Mac / Linux:

```bash
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python codigo/descargar_modelo.py
```

Para los siguientes pasos en Mac / Linux, sustituye `.\.venv\Scripts\python.exe`
por `./.venv/bin/python` y usa rutas como `codigo/entrenar.py`.

### 2. Entrenar el LoRA

```powershell
.\.venv\Scripts\python.exe .\codigo\entrenar.py
```

El dataset ya viene preparado en `dataset/preparado` (imágenes 512×512 + descripciones),
así que no necesitas descargar nada más. El LoRA queda en `modelos/lora_oleo/`.
Un nuevo entrenamiento guarda sus pesos en esa misma carpeta. Conserva una copia
si quieres mantener el LoRA actual. Se conservan como máximo tres checkpoints;
el entrenamiento elimina los más antiguos cuando supera ese límite.

Opciones (agrégalas después del comando en una terminal):

```powershell
.\.venv\Scripts\python.exe .\codigo\entrenar.py --pasos 300       # menos pasos = más rápido, estilo más débil
.\.venv\Scripts\python.exe .\codigo\entrenar.py --resolucion 384  # menos memoria y más rápido
.\.venv\Scripts\python.exe .\codigo\entrenar.py --reanudar        # continúa si se interrumpió
.\.venv\Scripts\python.exe .\codigo\entrenar.py --acumulacion 1   # 4 veces más rápido (recomendado si sólo tienes CPU)
```

Se guarda un checkpoint cada 100 pasos, así que si se apaga la computadora puedes
continuar con `--reanudar`.

### 3. Generar imágenes

Para la **comparación antes/después**:

```powershell
.\.venv\Scripts\python.exe .\codigo\generar.py
```

Guarda en `salidas/` una cuadrícula con el modelo base arriba y con tu LoRA abajo,
misma semilla. Para usar un prompt propio:

```powershell
.\.venv\Scripts\python.exe .\codigo\generar.py --prompt "a lighthouse at sunset" --semilla 7
```

Para abrir la **interfaz web**:

```powershell
.\.venv\Scripts\python.exe .\codigo\app.py
```

Se abre en el navegador en http://127.0.0.1:7860. La imagen aparece arriba y el
cuadro del prompt y el botón Generar, debajo. Mantén la terminal abierta mientras
la usas; para cerrarla, pulsa `Ctrl+C` en esa terminal.

Los parámetros de la interfaz se editan en `codigo/config.py` y se aplican al
reiniciar la app:

```python
APP_FUERZA_LORA = 1.0
APP_SEMILLA = 42
APP_PASOS = 20
APP_GUIA_PROMPT = 7.5
```

Estos valores se usan en el servidor; el navegador sólo envía el prompt. La
interfaz no muestra controles de parámetros, el prompt usado ni el tiempo.
Las opciones de línea de comandos de `generar.py` siguen siendo independientes.

Escribe los prompts en inglés y sin describir el estilo (por ejemplo `a lighthouse at sunset`).
El programa no agrega ninguna palabra: el estilo óleo impresionista lo pone el LoRA.

---

## Cómo funciona (para la exposición)

1. **Dataset** (`codigo/descargar_dataset.py`): baja pinturas CC0 del Art Institute of Chicago
   (estilo *Impressionism*, técnica *oil on canvas*, máximo 6 por artista). Los créditos
   están en `dataset/creditos.csv`.
2. **Preparación** (`codigo/preparar_dataset.py`): recorta al centro a 512×512 y genera una
   descripción automática de cada imagen con el modelo **BLIP**. La descripción sólo
   habla del contenido (se quitan frases como "a painting of"): no lleva palabra clave ni la
   descripción del estilo. Así el LoRA aprende el estilo por sí mismo y no depende de ninguna
   palabra para activarse.
3. **Fine-tuning LoRA** (`codigo/entrenar.py`): usa el script oficial de Hugging Face
   `diffusers` (`train_text_to_image_lora.py`). En lugar de reentrenar los ~860 millones de
   parámetros de la U-Net, LoRA agrega matrices pequeñas de rango 4 a las capas de atención
   (unos 0.8 millones de parámetros, un archivo de ~3 MB). Por eso se puede entrenar en una laptop.
4. **Generación** (`codigo/generar.py`, `codigo/app.py`): carga SD 1.5 + el LoRA.

El dispositivo se detecta solo: GPU NVIDIA (fp16), Mac (MPS) o CPU (fp32).

Stable Diffusion 1.5 es un modelo de difusión latente: su U-Net combina capas
convolucionales (CNN) con atención, CLIP codifica el texto con un Transformer y
un autoencoder variacional (VAE) convierte entre la imagen y el espacio latente.
No es una RNN. LoRA es la técnica de ajuste del modelo, no otra arquitectura de red.
Referencia: [ficha del modelo](https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-v1-5).

---

## Solución de problemas

| Problema | Solución |
|---|---|
| `py` no se reconoce / no se encuentra Python 3.11 | Revisa que esté instalado Python 3.11 con su lanzador para Windows. También puedes usar la ruta completa a `python.exe` para crear `.venv`. |
| Error al instalar torch con Python 3.12/3.13 | Recrea `.venv` con Python 3.11 y repite el paso 1. |
| `CUDA out of memory` | Usa `--resolucion 384` o cierra otros programas que usen la GPU. |
| La computadora se queda sin RAM / se congela | Cierra el navegador y otros programas; usa `--resolucion 384`. |
| Se cortó el entrenamiento | Ejecuta `.\.venv\Scripts\python.exe .\codigo\entrenar.py --reanudar` desde la carpeta del proyecto. |
| La descarga del modelo falla o es muy lenta | Repite `.\.venv\Scripts\python.exe .\codigo\descargar_modelo.py`: aprovecha los archivos ya descargados. |
| Las imágenes salen negras en Mac | Actualiza macOS y PyTorch; si sigue, borra `.venv` y reinstala. |
| `generar` dice que no hay LoRA | Primero termina el paso 2 (entrenar). |

---

## Estructura

```
generador_oleo_companero/
├── README.md                        instalación y comandos manuales
├── requirements.txt
├── codigo/                          scripts de Python (comentados)
├── dataset/
│   ├── creditos.csv                 títulos, artistas y licencia de cada obra
│   └── preparado/                   imágenes 512×512 + metadata.jsonl
├── modelos/lora_oleo/               aquí queda el LoRA entrenado
└── salidas/                         imágenes generadas
```

Licencias: las pinturas son de dominio público (CC0, Art Institute of Chicago).
Stable Diffusion 1.5 usa la licencia CreativeML OpenRAIL-M.
