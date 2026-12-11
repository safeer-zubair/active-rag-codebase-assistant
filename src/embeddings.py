"""
Takes our chunks and creates embeddings with 384 dimensions.
"""

from sentence_transformers import SentenceTransformer


DEFAULT_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


class EmbeddingModel:

    def __init__(self, model_name: str = DEFAULT_MODEL_NAME):
        self.model_name = model_name
        self.model = SentenceTransformer(model_name)

    def encode(
        self,
        texts: list[str],
        batch_size: int = 32,
    ):
        if not texts:
            raise ValueError("Cannot generate embeddings for empty input.")

        embeddings = self.model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=True,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        return embeddings

    @property
    def embedding_dimension(self) -> int:
        return self.model.get_embedding_dimension()
