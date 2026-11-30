# Skills Assessment Lab (IMDB sentiment)

HTB Academy, module "Applications of AI in InfoSec", final section "Skills Assessment".
Task: train a model that predicts whether a movie review is positive (1) or negative (0), then upload it to the lab portal.

| File | What it is |
|---|---|
| `skills-assessment-lab.ipynb` | The lab as a Jupyter notebook (outputs cleared) |
| `train_and_upload.py` | Same code as a script. This is what ran on the lab VM |
| `run_on_target.py` | Helper that runs a command on the VM through its Jupyter terminal |
| `walkthrough.md` | Every step and command, with problems and fixes |
| `code-explained.md` | Plain-English, line-by-line explanation of the code |

## Pipeline in one line
`train.json` / `test.json` (25,000 reviews each) -> `CountVectorizer(max_features=5000, stop_words="english")` -> `MultinomialNB` in one sklearn `Pipeline` -> `joblib.dump("skills_assessment.joblib")` -> POST to `localhost:5000/api/upload`.

## My results
- Test accuracy on `test.json`: 83.29% (I aimed for the 75 to 87% range; TF-IDF + logistic regression would give about 88%).
- The portal accepted the model and returned a flag (not stored in this repo); its own "accuracy" field showed 1.0, which is a different measure from the test split.

## Notes
- Portal is on port 5000 here (spam 8000, network anomaly 8001, malware 8002).
- The VM has no internet and no copy of the dataset. The zip (24 MB, `skills_assessment_data.zip`) was downloaded on the Pwnbox and uploaded to `/ai` through Jupyter.
- The VM has scikit-learn 1.5.2, so train there; a model pickled with a different scikit-learn version may not load in the portal.
- The raw review text goes to the model, so the vectorizer has to be inside the saved pipeline.
