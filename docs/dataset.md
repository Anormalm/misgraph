# Build the MisGraph dataset

The [dataset card](../huggingface/README.md) describes the eight configurations. The builder creates a standalone directory containing the card, ten JSONL files, the data license and a checksum manifest. The viewer opens on one row per graph, with all six recorded counts alongside the exact answer.

## Rebuild from source

Run from the repository root with Python 3.9+ and NetworkX 3.2.1. The two downloads are the [Hard v1 release](https://github.com/Anormalm/misgraph-site/tree/75868075fb119b58be59de3bd0a98a717e0c9b69/site/downloads/hard-v1) and the [pinned GraphQA test file](https://huggingface.co/datasets/baharef/GraphQA/blob/ca8b67f4961e4110c949e81d20b829b6af59cad1/triangle_counting/triangle_counting_zero_shot_test.json).

```sh
python3 -m pip install networkx==3.2.1
mkdir -p runs
curl -fL https://misgraph.anormalm.com/downloads/hard-v1/groundlm_hard_v1.zip -o runs/hard.zip
curl -fL https://huggingface.co/datasets/baharef/GraphQA/resolve/ca8b67f4961e4110c949e81d20b829b6af59cad1/triangle_counting/triangle_counting_zero_shot_test.json -o runs/graphqa.json
python3 huggingface/build_dataset.py runs/hard.zip runs/graphqa.json runs/dataset
```

Use a fresh or empty destination. With both inputs on disk, the build runs offline. It verifies the input hashes, recounts GraphQA triangles, deduplicates isomorphic examples, checks the frozen Triangle Updates files and compares every output with the [manifest](../huggingface/manifest.json).

## Check the local viewer data

The optional loader check was tested with Python 3.12 and Hugging Face Datasets 5.2.0.

```sh
python3 -m pip install datasets==5.2.0
HF_HUB_OFFLINE=1 python3 huggingface/check_dataset.py runs/dataset
```

The check loads every named configuration and split, verifies row counts and hashes, and confirms that the paired answers, prompts and labels agree across tables. To run the dataset card examples against this build, set `source = "./runs/dataset"`.

## What the files contain

- **Renaming** uses the [published edge lists and numeric answers](../studies/renaming/). The wide view pivots the original six rows per graph. It introduces no new model calls.
- **Hard v1** contains model-facing prompts with integer targets and a separate table of parsed model results. It excludes raw provider responses.
- **GraphQA** includes each distinct graph once per condition. The first representative retains its source numbering under fixed-width identifiers. `source_rows` links every representative to the original input. The full adaptation credit is in the dataset card.
- **Triangle Updates** copies the [frozen prompt and key files](../misgraph/data/) byte for byte. The model pilots remain separate from these tables.

Code is [MIT licensed](../LICENSE). Dataset files are [CC BY 4.0](../LICENSE-DATA). Retain the GraphQA attribution when redistributing adapted examples.
