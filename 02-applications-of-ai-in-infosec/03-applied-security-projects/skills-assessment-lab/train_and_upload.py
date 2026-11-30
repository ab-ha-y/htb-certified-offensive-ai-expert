"""Skills Assessment: IMDB movie review sentiment (1 = positive, 0 = negative).

Trains a bag-of-words Naive Bayes pipeline, checks accuracy on test.json, saves the
pipeline with joblib and uploads it to the lab portal. Runs on the lab VM (scikit-learn
is installed there; it has no internet, so the dataset zip is uploaded to /ai first).

Run from the Jupyter root on the VM (/ai):
    /home/jupyter/miniconda3/envs/ai/bin/python train_and_upload.py
"""

import json
import os
import zipfile

import joblib
import requests
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

MIN_ACC, MAX_ACC = 0.75, 0.87   # only upload if the local test accuracy is in this window
MODEL_FILE = "skills_assessment.joblib"

# The zip holds train.json and test.json (25,000 reviews each, balanced).
if not os.path.exists("train.json"):
    with zipfile.ZipFile("skills_assessment_data.zip") as z:
        z.extractall(".")

train = json.load(open("train.json"))
test = json.load(open("test.json"))
X_train, y_train = [d["text"] for d in train], [d["label"] for d in train]
X_test, y_test = [d["text"] for d in test], [d["label"] for d in test]
print("train:", len(X_train), "test:", len(X_test), flush=True)

# One pipeline = turn text into word counts, then Naive Bayes.
# The portal receives raw review text, so the vectorizer must live inside the saved model.
model = Pipeline([
    ("vectorizer", CountVectorizer(max_features=5000, stop_words="english")),
    ("classifier", MultinomialNB()),
])
model.fit(X_train, y_train)
acc = model.score(X_test, y_test)
print("local test accuracy:", round(acc, 4), flush=True)

joblib.dump(model, MODEL_FILE)
print("saved", MODEL_FILE, flush=True)

if MIN_ACC <= acc <= MAX_ACC:
    with open(MODEL_FILE, "rb") as model_file:
        response = requests.post("http://localhost:5000/api/upload", files={"model": model_file})
    print(json.dumps(response.json(), indent=4), flush=True)
else:
    print("accuracy outside the target window, not uploading", flush=True)
print("JOBDONE", flush=True)
