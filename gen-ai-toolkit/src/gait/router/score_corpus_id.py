from pydantic import BaseModel


class ScoreCorpusId(BaseModel):
    """Result of a semantic search.

    :param score: The score.
    :param corpus_id: The index of the sentence/document in the corpus.
    """
    score: float
    corpus_id: int

    class Config:
        slots = True
        frozen = True
