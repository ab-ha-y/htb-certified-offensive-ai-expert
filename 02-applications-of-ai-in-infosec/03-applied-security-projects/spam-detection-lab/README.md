# Spam Detection Lab

> HTB Certified Offensive AI Expert -- Study Notes
> Module: Applications of AI in InfoSec | Section: Model Evaluation (Spam Detection)

Lab task: train a spam classifier, upload the saved model to the evaluation portal on the Playground VM, and get a flag back if the model is good enough. The flag is not stored in this repo; run the lab to get your own.

## Files

| File | What it is |
|------|------------|
| `walkthrough.md` | Everything I did in order, with every command, the errors I hit, and what I learned. Start here. |
| `code-explained.md` | Every piece of the notebook and both scripts explained line by line in plain English, with a glossary and exercises. |
| `spam-detection-lab.ipynb` | The lab as a notebook: load data, preprocess, train, save, upload. Outputs are cleared. |
| `train_and_upload.py` | The same code as one script. This is what actually ran on the VM. |
| `run_on_target.py` | Helper that uploads files to the VM's Jupyter and runs a command there (see below). |

## The pipeline

```
raw SMS -> lowercase -> strip non [a-z $ !] -> tokenize -> drop stop words -> Porter stem
        -> CountVectorizer (unigrams + bigrams, min_df=1, max_df=0.9)
        -> MultinomialNB, alpha tuned by GridSearchCV (5-fold, F1)
        -> joblib.dump -> POST to http://localhost:8000/api/upload
```

Two things that matter:

- The model is a scikit-learn `Pipeline` holding both the vectorizer and the classifier, so the portal can feed it text and get predictions in one call.
- The preprocessing function has to match what the portal does to its own test messages, or the vocabulary will not line up.

## Result from my run

| Measure | Value |
|---------|-------|
| Rows in dataset | 5572 |
| Best alpha | 0.2 |
| Cross-validated F1 | 0.9388 |
| Portal accuracy | 0.913 |

## How it was run

The Pwnbox has no scikit-learn, but the Playground VM does (Python env `ai`, scikit-learn 1.5.2). The VM has no internet, but it already has the dataset at `data/sms_spam_collection/SMSSpamCollection` and the nltk data. Training on the VM also avoids pickle version mismatches, because the portal loads the model with the same library versions.

1. Spawn the target on the lab page and note its IP.
2. On the Pwnbox, make a virtualenv with `websocket-client` and `requests`.
3. Edit `HOST` in `run_on_target.py` to the target's IP, then run `train_and_upload.py` on the VM through it.

Easier alternative: open Jupyter at `http://<VM-IP>:8888` in the Pwnbox browser, open `spam-detection-lab.ipynb`, and run all cells.

## Notes to self

- Jupyter's root directory on the VM is `/ai`; uploaded files land there.
- Jupyter on the VM needs no token, but writes need an `_xsrf` token header.
- A stuck modifier key in the Pwnbox display can put an escape prefix on every typed character; reloading the Academy page reconnects the display and fixes it.
