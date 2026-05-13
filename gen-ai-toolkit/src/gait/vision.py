#
# https://huggingface.co/docs/transformers/en/model_doc/siglip2
#
from typing import Any, Dict, List

import torch
from transformers import pipeline


class ImageDescriptionPipeline(object):
    def __init__(
            self,
            task="zero-shot-image-classification",
            model="google/siglip-base-patch16-224",
            device: str = None,
    ):
        self.task = task
        self.model = model
        if device is None:
            if torch.backends.mps.is_available() and torch.backends.mps.is_built():
                self.device = "mps"
            elif torch.cuda.is_available():
                self.device = "cuda"
            else:
                self.device = "cpu"
        else:
            self.device = device

    def __call__(
            self,
            image_url: str,
            candidate_labels: List[str],
    ) -> List[Dict[str, Any]]:
        pl = pipeline(
            task=self.task,
            model=self.model,
            device=self.device,
            torch_dtype=torch.bfloat16,
            use_fast=True
        )
        list_score_label = pl(image_url, candidate_labels=candidate_labels)
        list_score_label.sort(key=lambda
            x: x["score"], reverse=True)
        return list_score_label


if __name__ == "__main__":
    ids = ImageDescriptionPipeline(
        model="google/siglip-so400m-patch14-384",
        device="mps"
    )
    _list_score_label = ids(
        image_url="/Users/mraad/Downloads/frames/frame_000070.jpg",
        candidate_labels=[
            # "A photo of a person walking or in a street crosswalk",
            "A photo of a person walking",
            "A picture of a street crosswalk",
        ],
    )
    print(_list_score_label)
