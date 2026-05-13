#
# This script is used by docker build to make sure the container has the embedding model in the image.
#
import json

from sentence_transformers import SentenceTransformer


def load_model(
) -> None:
    with open("settings.json", mode="r", encoding="utf-8") as f:
        settings = json.load(f)
    _ = SentenceTransformer(settings["emb_model_name"])


if __name__ == "__main__":
    load_model()
