from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

DIR_DATASET = RAIZ / "dataset"
DIR_CRUDO = DIR_DATASET / "crudo"            
DIR_PREPARADO = DIR_DATASET / "preparado"    
ARCHIVO_CREDITOS = DIR_DATASET / "creditos.csv"
DIR_MODELOS = RAIZ / "modelos"
DIR_LORA = DIR_MODELOS / "lora_oleo"         
DIR_SALIDAS = RAIZ / "salidas"

MODELO_BASE = "stable-diffusion-v1-5/stable-diffusion-v1-5"

APP_FUERZA_LORA = 1.0
APP_SEMILLA = 42
APP_PASOS = 20
APP_GUIA_PROMPT = 7.5

CONSULTA_AIC = {
    "bool": {
        "must": [
            {"term": {"is_public_domain": True}},
            {"match": {"style_title": "Impressionism"}},
            {"match_phrase": {"medium_display": "oil on canvas"}},
            {"exists": {"field": "image_id"}},
        ]
    }
}
NUM_IMAGENES = 60          
MAX_POR_ARTISTA = 6        

PROMPTS_EJEMPLO = [
    "a small house by a lake with mountains",
    "a portrait of a young woman with a hat",
    "a bouquet of flowers in a vase",
    "a city street on a rainy day",
]


def caption_contenido(descripcion: str) -> str:
    """Quita de un caption de BLIP palabras de estilo como "a painting of" (sólo queda el contenido)."""
    import re
    patron = r"^(an? )?((impressionist |oil |impressionistic )*(painting|drawing|picture|image|sketch)s? of )(an? |the )?"
    return re.sub(patron, lambda m: m.group(5) or "", descripcion).strip() or "a scene"


def optimizar_pipeline(pipe):
    """DPM++ 2M Karras: buena calidad con 20 pasos (el planificador original necesita más)."""
    from diffusers import DPMSolverMultistepScheduler
    pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True)
    return pipe


def fundir_lora(pipe, fuerza, actual):
    """Funde el LoRA en la U-Net con la fuerza pedida (sin costo extra por paso). Devuelve la nueva fuerza."""
    if actual == fuerza:
        return actual
    if actual:
        pipe.unfuse_lora()
    if fuerza > 0:
        pipe.enable_lora()
        pipe.set_adapters(["estilo"], adapter_weights=[1.0])
        pipe.fuse_lora(adapter_names=["estilo"], lora_scale=fuerza)
    else:
        pipe.disable_lora()
    return fuerza


def detectar_dispositivo():
    """Devuelve (dispositivo, tipo_de_dato): CUDA en fp16, Mac (MPS) o CPU en fp32."""
    import torch
    if torch.cuda.is_available():
        return "cuda", torch.float16
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return "mps", torch.float32
    return "cpu", torch.float32
