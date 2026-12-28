# Run it yourself

About 7 GB of downloads, 4 CPU cores, 15 GB of memory, no graphics card.

1. `python3 -m venv /tmp/v; /tmp/v/bin/pip install torch safetensors "tokenizers<0.23" pyarrow numpy`
2. Model, in `/tmp/m/q15`: `config.json`, `tokenizer.json` and `model.safetensors` from https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct
3. Data, in `/tmp/d` (not copied here): `ddx-validate.parquet` and `ddx-test.parquet` = the DDXPlus parts of StreamBench (arXiv:2406.08747), `bank-train.jsonl` and `bank-test.jsonl` = `train.jsonl` and `test.jsonl` of huggingface.co/datasets/mteb/banking77. Then `mkdir /tmp/dop`.
4. Read the patients once, for `validate` and `test`: `python lm.py validate 8 0 2`, `python lm.py validate 8 1 2`, then `python lm.py raise validate 8 2 0`, `python lm.py raise validate 8 2 1`.
5. Copy the last two layers: `python -c "from safetensors import safe_open; from safetensors.torch import save_file; f=safe_open('/tmp/m/q15/model.safetensors','pt'); save_file({k:f.get_tensor(k).clone() for k in f.keys() if k=='model.norm.weight' or k.startswith(('model.layers.26.','model.layers.27.'))},'/tmp/dop/top2.safetensors')"`
6. `python rivals.py validate`, `python rivals.py test`, and `python bank.py 0` to `python bank.py 3`.
7. Version B: `python score.py dopamine patients` (seconds). Version A: `python score_a.py dopamine 0` (about 20 minutes).
8. `python analyze.py` recalculates every number below from `raw/`.
