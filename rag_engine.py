
import pickle
import json
import warnings
from functools import lru_cache
from pathlib import Path
import logging

import faiss
import numpy as np
from huggingface_hub import try_to_load_from_cache
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.exceptions import InconsistentVersionWarning
from sklearn.feature_extraction.text import TfidfVectorizer


PROJECT_DIR = Path(__file__).resolve().parent
BACKUP_DIR = PROJECT_DIR / "backups"
EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
logger = logging.getLogger(__name__)
_MODEL_LOAD_ERROR = None


@lru_cache(maxsize=1)
def load_rag():
    """Charge les ressources RAG et tolère l'absence du modèle sémantique."""
    global _MODEL_LOAD_ERROR

    with open(BACKUP_DIR / "legal_corpus.pkl", "rb") as f:
        corpus = pickle.load(f)

    with warnings.catch_warnings(record=True) as load_warnings:
        warnings.simplefilter("always", InconsistentVersionWarning)
        with open(BACKUP_DIR / "tfidf.pkl", "rb") as f:
            tfidf = pickle.load(f)

    if any(issubclass(item.category, InconsistentVersionWarning) for item in load_warnings):
        vectorizer = TfidfVectorizer(**tfidf["vectorizer"].get_params())
        texts = [str(chunk.get("text", "")) for chunk in corpus["all_chunks"]]
        tfidf = {
            "vectorizer": vectorizer,
            "matrix": vectorizer.fit_transform(texts),
        }
        logger.warning(
            "L'index TF-IDF est reconstruit en mémoire pour correspondre à scikit-learn installé."
        )

    embeddings = np.load(BACKUP_DIR / "embeddings.npy")
    index = faiss.read_index(str(BACKUP_DIR / "faiss_index.bin"))

    model = None
    try:
        cached_modules = try_to_load_from_cache(EMBEDDING_MODEL, "modules.json")
        if not cached_modules:
            raise FileNotFoundError(
                "Le modèle sémantique n'est pas encore téléchargé. "
                "Lancez `python scripts/prepare_models.py` avec une connexion."
            )
        model_path = Path(cached_modules).parent
        modules = json.loads((model_path / "modules.json").read_text(encoding="utf-8"))
        missing_modules = [
            module.get("path")
            for module in modules
            if module.get("path")
            and not (model_path / module["path"] / "config.json").is_file()
        ]
        if missing_modules:
            raise FileNotFoundError(
                "Cache du modèle incomplet (modules manquants : "
                + ", ".join(missing_modules)
                + "). Lancez `python scripts/prepare_models.py` avec une connexion."
            )
        model = SentenceTransformer(
            str(model_path),
            local_files_only=True,
            model_kwargs={"use_kernels": False, "local_files_only": True},
            processor_kwargs={"local_files_only": True},
        )
        _MODEL_LOAD_ERROR = None
    except Exception as exc:
        _MODEL_LOAD_ERROR = str(exc)
        logger.warning(
            "Modèle sémantique indisponible; recherche TF-IDF activée: %s",
            exc,
        )

    chunks = corpus["all_chunks"]

    assert (
        len(chunks)
        == index.ntotal
        == embeddings.shape[0]
        == tfidf["matrix"].shape[0]
    ), "Incohérence entre les ressources RAG."

    return corpus, tfidf, embeddings, index, model


def get_embedding_status():
    """Indique si la recherche sémantique est disponible."""
    *_, model = load_rag()
    return model is not None, _MODEL_LOAD_ERROR


@lru_cache(maxsize=1)
def load_article_map():
    """Charge la correspondance entre catégories et articles RGPD."""

    config_path = BACKUP_DIR / "audit_config.json"

    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    return config["AUDIT_ARTICLE_MAP"]


def hybrid_search(query, top_k=10, alpha=0.5):
    """Recherche hybride combinant FAISS et TF-IDF."""

    corpus, tfidf, embeddings, index, model = load_rag()
    chunks = corpus["all_chunks"]

    query_vector = tfidf["vectorizer"].transform([query])

    lexical_scores = cosine_similarity(
        query_vector,
        tfidf["matrix"]
    )[0]

    semantic_scores = np.zeros(len(chunks), dtype=float)

    if model is not None:
        query_embedding = model.encode(
            [query],
            normalize_embeddings=True
        ).astype("float32")

        faiss_scores, faiss_ids = index.search(
            query_embedding,
            len(chunks)
        )

        for score, idx in zip(faiss_scores[0], faiss_ids[0]):
            if idx >= 0:
                semantic_scores[idx] = score

    def normalize(scores):
        minimum = scores.min()
        maximum = scores.max()

        if maximum == minimum:
            return np.zeros_like(scores)

        return (scores - minimum) / (maximum - minimum)

    if model is None:
        final_scores = normalize(lexical_scores)
    else:
        final_scores = (
            alpha * normalize(semantic_scores)
            + (1 - alpha) * normalize(lexical_scores)
        )

    best_ids = np.argsort(final_scores)[::-1][:top_k]

    return [
        {
            "score": float(final_scores[i]),
            "chunk": chunks[i]
        }
        for i in best_ids
    ]




def search_category(query, category, top_k=7):
    """Recherche limitée aux articles de la catégorie et aux passages CNIL pertinents."""

    if top_k < 1:
        return []

    article_map = load_article_map()

    if category not in article_map:
        raise ValueError(f"Catégorie inconnue : {category}")

    all_results = hybrid_search(
        query,
        top_k=len(load_rag()[0]["all_chunks"])
    )

    relevant_articles = set(article_map[category])

    article_results = [
        item for item in all_results
        if item["chunk"].get("article_number") in relevant_articles
    ]

    cnil_results = [
        item for item in all_results
        if item["chunk"].get("source") == "CNIL"
        or item["chunk"].get("source_url")
    ]

    selected = []
    seen_ids = set()

    def add_results(results, limit):
        for item in results:
            chunk = item["chunk"]
            chunk_id = chunk.get("chunk_id", id(chunk))

            if chunk_id in seen_ids:
                continue

            selected.append(item)
            seen_ids.add(chunk_id)

            if len(selected) >= limit:
                break

    # Réserver une place majoritaire aux articles RGPD associés.
    article_limit = min(top_k - 1, max(1, top_k - 2))
    add_results(article_results, article_limit)

    # Compléter avec les passages CNIL les mieux classés.
    add_results(cnil_results, top_k)

    return sorted(
        selected,
        key=lambda item: item["score"],
        reverse=True
    )[:top_k]
