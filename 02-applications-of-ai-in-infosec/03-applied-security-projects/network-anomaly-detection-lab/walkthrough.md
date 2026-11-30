# Walkthrough: Network Anomaly Detection lab

Everything I did, in order. Replace the IP with your own spawn's IP.

## 0. Read the lesson sections (3302 to 3305)
They give the dataset, the preprocessing and the training code. Section 3305 is the lab: train a model, upload it, get the flag.

## 1. Environment
- **Pwnbox** (browser Linux): has internet but no scikit-learn.
- **Target VM** `10.129.205.188` (ACADEMY-AISEC-INTROLAB): no internet, has the `ai` conda env with scikit-learn, Jupyter on 8888 and the evaluation portal on 8001.
- The VM from the spam lab was still running, so no new spawn was needed.

## 2. Check the target
Run from the Pwnbox through the helper, which runs the command inside the VM's Jupyter terminal:

```bash
~/v/bin/python ~/t.py 'clear; find / -iname "KDD*" 2>/dev/null | head; curl -s -o /dev/null -w "p8001:%{http_code}\n" http://localhost:8001/; /home/jupyter/miniconda3/envs/ai/bin/python -c "import seaborn,matplotlib;print(1)"; echo CHKDONE' 25
```

Result: dataset at `/ai/data/KDD+.txt`, portal answers `200`, seaborn and matplotlib import fine.

`t.py` is the compact version of `run_on_target.py`. One-time setup on the Pwnbox:

```bash
python3 -m venv ~/v && ~/v/bin/pip install websocket-client requests
```

## 3. Write the script on the Pwnbox
I typed `train_and_upload.py` into the Pwnbox terminal with a heredoc (`cat > ~/nad.py <<'EOF' ... EOF`), saved as `~/nad.py`. The comments were left out to keep the typing short.

## 4. Upload it and run it on the VM

```bash
~/v/bin/python ~/t.py 'cd /ai; clear; /home/jupyter/miniconda3/envs/ai/bin/python nad.py 2>&1 | tail -25; echo JOBDONE' 150 ~/nad.py
```

- `cd /ai` because Jupyter's root (where uploads land and where `data/` lives) is `/ai`.
- It uses the `ai` env's Python so scikit-learn is found.
- The script trains, prints metrics, saves `network_anomaly_detection_model.joblib` and POSTs it to `http://localhost:8001/api/upload`.

## 5. Output

```
Test set evaluation
  Accuracy : 0.9949
  Precision: 0.9947
  Recall   : 0.9949
  F1-Score : 0.9947
Model saved to network_anomaly_detection_model.joblib
{ "accuracy": 0.9976..., "flag": "HTB{...}" }
```

Submit the flag in Question 1 on the lab page.

## Troubleshooting (carried over from the spam lab)

| Problem | Fix |
|---|---|
| `No module named sklearn` on the Pwnbox | Run on the VM with `/home/jupyter/miniconda3/envs/ai/bin/python` |
| Jupyter terminal creation fails with `KeyError: 'name'` | XSRF check: GET `/tree`, send the `_xsrf` cookie as the `X-XSRFToken` header |
| File not found on the VM | Jupyter root is `/ai`, not `/home/jupyter`; `cd /ai` |
| Typing goes nowhere in the Pwnbox | Click into the terminal first |
| Keys act as if Alt is held | Reload the Academy page |
| VM can't download anything | It has no internet; use files already on it or upload them |

## Cheat sheet

```bash
cd /ai
/home/jupyter/miniconda3/envs/ai/bin/python train_and_upload.py
```
