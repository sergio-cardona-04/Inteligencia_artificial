from huggingface_hub import snapshot_download
from huggingface_hub.errors import LocalEntryNotFoundError
from pathlib import Path

from config import MODELO_BASE

ARCHIVOS = [
    "model_index.json",
    "scheduler/*",
    "tokenizer/*",
    "feature_extractor/*",
    "text_encoder/config.json",
    "text_encoder/model.safetensors",
    "unet/config.json",
    "unet/diffusion_pytorch_model.safetensors",
    "vae/config.json",
    "vae/diffusion_pytorch_model.safetensors",
]


def ruta_modelo_base() -> str:
    """Devuelve la carpeta local del modelo base (lo descarga si hace falta)."""
    try:
        ruta = snapshot_download(MODELO_BASE, allow_patterns=ARCHIVOS, local_files_only=True)
        obligatorios = [patron for patron in ARCHIVOS if "*" not in patron]
        obligatorios += ["scheduler/scheduler_config.json", "tokenizer/vocab.json",
                         "tokenizer/merges.txt", "tokenizer/tokenizer_config.json",
                         "feature_extractor/preprocessor_config.json"]
        if all((Path(ruta) / archivo).is_file() for archivo in obligatorios):
            return ruta
    except LocalEntryNotFoundError:
        pass
    return snapshot_download(MODELO_BASE, allow_patterns=ARCHIVOS)


if __name__ == "__main__":
    print("Descargando / verificando el modelo base:", MODELO_BASE)
    print("Listo en:", ruta_modelo_base())
