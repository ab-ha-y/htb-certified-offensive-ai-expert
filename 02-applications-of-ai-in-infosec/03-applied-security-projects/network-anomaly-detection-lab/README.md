# Network Anomaly Detection Lab

HTB Academy, module "Applications of AI in InfoSec", section "Model Evaluation (Network Anomaly Detection)".
Task: train a model that classifies network connections and upload it to the lab portal for grading.

| File | What it is |
|---|---|
| `network-anomaly-detection-lab.ipynb` | The whole lab as a Jupyter notebook (outputs cleared) |
| `train_and_upload.py` | Same code as a script, no charts. This is what ran on the lab VM |
| `run_on_target.py` | Helper that runs a command on the VM through its Jupyter terminal (the Pwnbox has no scikit-learn) |
| `walkthrough.md` | Every step and command, in order, with problems and fixes |
| `code-explained.md` | Plain-English, line-by-line explanation of the code |

## Pipeline in one line
`KDD+.txt` -> name 43 columns -> group attacks into 5 classes -> one-hot encode `protocol_type` and `service` + 34 numeric columns -> split (random_state 1337) -> `RandomForestClassifier(random_state=1337)` -> save with joblib -> POST to `localhost:8001/api/upload`.

## My results
- Dataset: NSL-KDD ("KDD+"), 43 columns
- Test split (20%): accuracy 0.9949, weighted precision 0.9947, recall 0.9949, F1 0.9947
- Portal accuracy: 0.9976 (flag returned; not stored in this repo)

## Notes
- Classes: 0 Normal, 1 DoS, 2 Probe, 3 Privilege, 4 Access.
- The VM has no internet but already has the dataset at `/ai/data/KDD+.txt`.
- Portal is on port 8001 here (the spam lab used 8000).
- The VM IP changes on every spawn; edit `HOST` in `run_on_target.py`.
