
import numpy as np
import pytest

from src.embeddings import EmbeddingModel


@pytest.fixture(scope="module")
def embedding_model():
    return EmbeddingModel()


def test_embedding_dimension(embedding_model):
    assert embedding_model.embedding_dimension == 384


def test_embedding_shape(embedding_model):
    texts = [
        "How does authentication work?",
        "Where are HTTP redirects handled?",
    ]

    embeddings = embedding_model.encode(texts)

    assert embeddings.shape == (2, 384)


def test_embeddings_are_normalized(embedding_model):
    embeddings = embedding_model.encode(
        ["Testing normalized embeddings"]
    )

    norms = np.linalg.norm(embeddings, axis=1)

    assert np.allclose(norms, 1.0, atol=1e-5)


def test_empty_input_raises_error(embedding_model):
    with pytest.raises(ValueError):
        embedding_model.encode([])
