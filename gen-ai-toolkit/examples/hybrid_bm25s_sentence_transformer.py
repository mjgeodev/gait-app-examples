# pip install bm25s sentence-transformers faiss-cpu numpy

from bm25s import BM25
from sentence_transformers import SentenceTransformer
import numpy as np
import faiss

# ----------------------------------------------------------
# 1. Corpus
# ----------------------------------------------------------
documents = [
    "The quick brown fox jumps over the lazy dog.",
    "Deep learning models such as transformers revolutionized AI.",
    "Foxes are wild animals found in many regions.",
    "Transformers are excellent for natural language understanding.",
    "Dogs are domesticated animals and loyal companions."
]

# ----------------------------------------------------------
# 2. BM25 (bm25s)
# ----------------------------------------------------------
bm25 = BM25()

tokenized_docs = [doc.lower().split() for doc in documents]
bm25.index(tokenized_docs)   # build index

# ----------------------------------------------------------
# 3. SentenceTransformer Embeddings
# ----------------------------------------------------------
model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
embeddings = model.encode(documents, normalize_embeddings=True)

dim = embeddings.shape[1]

# ----------------------------------------------------------
# 4. FAISS Vector Index
# ----------------------------------------------------------
index = faiss.IndexFlatIP(dim)
index.add(embeddings)

# ----------------------------------------------------------
# 5. Hybrid Search Function
# ----------------------------------------------------------
def hybrid_search(query, k=5, alpha=0.5):
    """
    alpha = weight for semantic score
    """

    tokens = query.lower().split()

    # ----------------------
    # BM25 Lexical Scores
    # ----------------------
    bm25_scores = np.array(bm25.get_scores(tokens))  # CORRECT API

    # normalize 0–1
    bm25_norm = (bm25_scores - bm25_scores.min()) / (bm25_scores.max() + 1e-9)

    # ----------------------
    # Embedding Search
    # ----------------------
    q_emb = model.encode([query], normalize_embeddings=True)
    sim_scores, idxs = index.search(q_emb, k=len(documents))

    emb_norm = (sim_scores[0] - sim_scores.min()) / (sim_scores.max() + 1e-9)

    # reorder into full doc list
    emb_full = np.zeros(len(documents))
    for r, doc_idx in enumerate(idxs[0]):
        emb_full[doc_idx] = emb_norm[r]

    # ----------------------
    # Hybrid Score
    # ----------------------
    hybrid = alpha * emb_full + (1 - alpha) * bm25_norm

    topk = hybrid.argsort()[::-1][:k]
    return [(i, hybrid[i], documents[i]) for i in topk]


# ----------------------------------------------------------
# 6. Run Search
# ----------------------------------------------------------
query = "neural networks and transformers"

results = hybrid_search(query, k=3, alpha=0.6)

print("\nHYBRID SEARCH RESULTS:")
for idx, score, text in results:
    print(f"[score={score:.4f}] {text}")