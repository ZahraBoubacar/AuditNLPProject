"""Télécharge une fois le modèle d'embeddings utilisé par l'assistant RAG."""

import json
from pathlib import Path

from huggingface_hub import snapshot_download
from sentence_transformers import SentenceTransformer


MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


if __name__ == "__main__":
    print(f"Préparation du modèle {MODEL_NAME}…")
    model_path = Path(
        snapshot_download(
            MODEL_NAME,
            allow_patterns=[
                "config.json",
                "config_sentence_transformers.json",
                "modules.json",
                "sentence_bert_config.json",
                "model.safetensors",
                "tokenizer.json",
                "tokenizer_config.json",
                "special_tokens_map.json",
                "sentencepiece.bpe.model",
                "1_Pooling/config.json",
            ],
        )
    )
    modules = json.loads((model_path / "modules.json").read_text(encoding="utf-8"))
    missing_modules = [
        module.get("path")
        for module in modules
        if module.get("path")
        and not (model_path / module["path"] / "config.json").is_file()
    ]
    if missing_modules:
        raise FileNotFoundError(
            "Le dépôt du modèle est incomplet. Modules manquants : "
            + ", ".join(missing_modules)
        )
    SentenceTransformer(
        str(model_path),
        local_files_only=True,
        model_kwargs={"use_kernels": False},
        processor_kwargs={"local_files_only": True},
    )
    print("Modèle prêt. L'application peut désormais fonctionner hors ligne pour la recherche.")
