# Migrate Knowledge Base

Migrate a GAIT knowledge base from the old flat-file format to the new folder-based format.

## Old Format

Given a base name (e.g., `NorthSea`):

```
NorthSea.json          # Layers
NorthSea0.json         # FEL0 data
NorthSea1.json         # FEL1 data
NorthSea2.json         # FEL2 data
NorthSeaRoutes.json    # Routes (optional)
NorthSeaChat.json      # Chat flow (optional)
NorthSeaSkills/        # Skills folder (optional)
```

## New Format

```
Layers.json
FEL0/
  data.json
  data.npz
FEL1/
  data.json
  data.npz
FEL2/
  data.json
  data.npz
Routes.json
flows/
  chat.json
skills/
```

## Prerequisites

Set the `EMB_MODEL_NAME` environment variable to the embedding model used for generating vector embeddings:

```bash
export EMB_MODEL_NAME="your-embedding-model-name"
```

## Usage

```bash
gait-migrate /path/to/NorthSea.json
```

By default, the migrated KB is written to the same directory as the source file. Use `--output` to specify a different destination:

```bash
gait-migrate /path/to/NorthSea.json --output /path/to/new-kb
```

## What It Does

1. Copies `NorthSea.json` to `Layers.json`
2. Copies `NorthSea0.json`, `NorthSea1.json`, `NorthSea2.json` to `FEL0/data.json`, `FEL1/data.json`, `FEL2/data.json`
3. Copies `NorthSeaRoutes.json` to `Routes.json` (if present)
4. Copies `NorthSeaChat.json` to `flows/chat.json` (if present)
5. Copies `NorthSeaSkills/` to `skills/` (if present)
6. Generates vector embeddings (`data.npz`) for each FEL level using the configured encoder
