# -*- coding: utf-8 -*-

import arcpy
from concurrent.futures import ThreadPoolExecutor
from queue import SimpleQueue
from gait import Encoder, FELTextMeta, VSS


def generate_embeddings(
    kb_path: str,
    fel_dirs: tuple[str, ...] = ("FEL0", "FEL1", "FEL2"),
) -> None:
    """Generate and save embeddings for each FEL level.

    Loads FELTextMeta from disk, encodes the texts, and saves
    the embeddings as VSS data.

    :param kb_path: Knowledge base root path.
    :param fel_dirs: FEL directory names to process.
    """
    encoder = Encoder.instance()
    arcpy.AddMessage(f"Generating embeddings for {kb_path}...")
    messages = SimpleQueue()
    _DONE = object()

    def _process(fel_dir: str) -> None:
        try:
            try:
                fel_text_meta = FELTextMeta.load(kb_path, fel_dir)
            except Exception:
                messages.put(f"No {fel_dir} data found, skipping.")
                return
            if not fel_text_meta.examples:
                messages.put(f"{fel_dir} has no examples, skipping.")
                return
            texts = [item.text for item in fel_text_meta.examples]
            embeddings = encoder.encode_document(texts)
            vss = VSS.instance()
            vss.corpus_embeddings = embeddings
            vss.dump(kb_path, fel_dir)
            messages.put(f"Generated {fel_dir} embeddings: {embeddings.shape}")
        finally:
            messages.put(_DONE)

    with ThreadPoolExecutor(max_workers=len(fel_dirs)) as executor:
        for fd in fel_dirs:
            executor.submit(_process, fd)
        remaining = len(fel_dirs)
        while remaining:
            msg = messages.get()
            if msg is _DONE:
                remaining -= 1
            else:
                arcpy.AddMessage(msg)
