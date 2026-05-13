"""Migrate a GAIT knowledge base from the old flat-file format to the new folder-based format.

Old format (given NorthSea.json):
    NorthSea.json, NorthSea0.json, NorthSea1.json, NorthSea2.json, NorthSeaRoutes.json, NorthSeaChat.json, NorthSeaSkills/

New format:
    Layers.json, FEL0/{data.json,data.npz}, FEL1/..., FEL2/..., Routes.json, flows/, skills/
"""

import os
from concurrent.futures import ThreadPoolExecutor
from queue import SimpleQueue

import typer

app = typer.Typer(help="Migrate a GAIT knowledge base to the new folder-based format.")


def _copy_file(src_fs, src_path, dst_fs, dst_path):
    """Copy a file between potentially different filesystems."""
    with src_fs.open(src_path, "rb") as f_in:
        content = f_in.read()
    with dst_fs.open(dst_path, "wb") as f_out:
        f_out.write(content)


@app.command()
def migrate(
    old_kb: str = typer.Argument(
        ...,
        help="Path to the old KB .json file (e.g., /path/to/NorthSea.json or s3://bucket/NorthSea.json).",
    ),
    output: str = typer.Option(
        None,
        "--output",
        "-o",
        help="Output directory for the new KB. Defaults to the parent directory of the old KB.",
    ),
) -> None:
    """Migrate an old GAIT knowledge base to the new folder-based format."""
    model_name = os.getenv("EMB_MODEL_NAME")
    if not model_name:
        typer.echo("Error: EMB_MODEL_NAME environment variable is not set.", err=True)
        raise typer.Exit(code=1)

    from gait.utils import get_filesystem

    src_fs = get_filesystem(old_kb)

    if not src_fs.exists(old_kb):
        typer.echo(f"Error: File not found: {old_kb}", err=True)
        raise typer.Exit(code=1)

    base, _ = os.path.splitext(old_kb)
    old_kb_name = os.path.basename(old_kb)

    required = {
        "Layers": old_kb,
        "FEL0": f"{base}0.json",
        "FEL1": f"{base}1.json",
        "FEL2": f"{base}2.json",
    }
    for label, path in required.items():
        if not src_fs.exists(path):
            typer.echo(f"Error: Required file not found: {path} ({label})", err=True)
            raise typer.Exit(code=1)

    out_dir = output or os.path.dirname(old_kb)
    dst_fs = get_filesystem(out_dir)
    sep = dst_fs.sep

    dst_fs.mkdirs(out_dir, exist_ok=True)

    typer.echo(f"Migrating {old_kb_name} -> {out_dir}")

    # Create directory structure
    for folder in ("FEL0", "FEL1", "FEL2", "flows", "skills"):
        dst_fs.mkdirs(f"{out_dir}{sep}{folder}", exist_ok=True)

    # Copy Layers
    _copy_file(src_fs, old_kb, dst_fs, f"{out_dir}{sep}Layers.json")
    typer.echo(f"  {old_kb_name} -> Layers.json")

    # Copy FEL data files
    for level in (0, 1, 2):
        src = f"{base}{level}.json"
        dst = f"{out_dir}{sep}FEL{level}{sep}data.json"
        _copy_file(src_fs, src, dst_fs, dst)
        typer.echo(f"  {os.path.basename(src)} -> FEL{level}/data.json")

    # Copy Routes (optional)
    routes_src = f"{base}Routes.json"
    if src_fs.exists(routes_src):
        _copy_file(src_fs, routes_src, dst_fs, f"{out_dir}{sep}Routes.json")
        typer.echo(f"  {os.path.basename(routes_src)} -> Routes.json")

    # Copy Chat flow (optional)
    chat_src = f"{base}Chat.json"
    if src_fs.exists(chat_src):
        _copy_file(src_fs, chat_src, dst_fs, f"{out_dir}{sep}flows{sep}chat.json")
        typer.echo(f"  {os.path.basename(chat_src)} -> flows/chat.json")

    # Copy Skills folder (optional)
    skills_src = f"{base}Skills"
    if src_fs.isdir(skills_src):
        skills_dst = f"{out_dir}{sep}skills"
        for src_path in src_fs.find(skills_src):
            rel = src_path[len(skills_src) :].lstrip("/").lstrip("\\")
            dst_path = f"{skills_dst}{sep}{rel}"
            parent = dst_path.rsplit(sep, 1)[0]
            dst_fs.mkdirs(parent, exist_ok=True)
            _copy_file(src_fs, src_path, dst_fs, dst_path)
        typer.echo(f"  {os.path.basename(skills_src)}/ -> skills/")

    # Generate embeddings for each FEL level
    from gait import Encoder, FELTextMeta, KBManager, VSSNumpy

    typer.echo("Generating embeddings...")
    encoder = Encoder.from_name(model_name)
    messages = SimpleQueue()
    _DONE = object()
    fel_dirs = ("FEL0", "FEL1", "FEL2")

    def _process(fel_dir: str) -> None:
        try:
            fel_text_meta = FELTextMeta.load(out_dir, fel_dir)
            texts = [tm.text for tm in fel_text_meta.examples]
            if not texts:
                messages.put(
                    f"  Warning: {fel_dir} has no documents, skipping embeddings."
                )
                return
            messages.put(
                f"  {fel_dir}: Encoding {len(texts)} texts with {model_name}..."
            )
            embeddings = encoder.encode_document(texts)
            vss = VSSNumpy(corpus_embeddings=embeddings)
            vss.dump(out_dir, fel_dir)
            messages.put(f"  {fel_dir}: Saved data.npz ({embeddings.shape})")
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
                typer.echo(msg)

    # Register the migrated KB in KBManager
    kb_name = os.path.basename(out_dir.rstrip("/").rstrip("\\"))
    manager = KBManager.load()
    manager.add_entry(kb_name, out_dir)
    typer.echo(f"Registered KB '{kb_name}' -> {out_dir}")

    typer.echo("Migration complete.")


def main():
    app()


if __name__ == "__main__":
    main()
