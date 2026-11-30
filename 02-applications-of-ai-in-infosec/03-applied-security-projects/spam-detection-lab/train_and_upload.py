"""Train the spam classifier and upload it to the lab's evaluation portal.

This is the same code as spam-detection-lab.ipynb as a plain script. It runs on
the Playground VM (where scikit-learn and the dataset live) and talks to the
evaluation portal on localhost:8000.

Run from the Jupyter root on the VM (/ai):
    /home/jupyter/miniconda3/envs/ai/bin/python train_and_upload.py
"""

import json
import re

import joblib
import nltk
import pandas as pd
import requests
from nltk.corpus import stopwords
from nltk.stem import PorterStemmer
from nltk.tokenize import word_tokenize
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.model_selection import GridSearchCV
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

# The VM has no internet; the nltk data is already installed there, so these
# downloads just fail quietly. On your own machine they fetch the data.
for pkg in ("punkt", "punkt_tab", "stopwords"):
    nltk.download(pkg, quiet=True)

# The dataset path on the VM. Upload a copy of SMSSpamCollection next to this
# script and use "SMSSpamCollection" instead if you run it somewhere else.
df = pd.read_csv("SMSSpamCollection", sep="\t", header=None, names=["label", "message"])
print(df.shape)

stop_words = set(stopwords.words("english"))
stemmer = PorterStemmer()


def preprocess_message(message):
    # Must match the preprocessing the evaluation portal applies to its own messages.
    message = message.lower()
    message = re.sub(r"[^a-z\s$!]", "", message)
    tokens = word_tokenize(message)
    tokens = [word for word in tokens if word not in stop_words]
    tokens = [stemmer.stem(word) for word in tokens]
    return " ".join(tokens)


df["message"] = df["message"].apply(preprocess_message)
y = df["label"].apply(lambda x: 1 if x == "spam" else 0)

# Bag-of-words with unigrams and bigrams, then Multinomial Naive Bayes.
vectorizer = CountVectorizer(min_df=1, max_df=0.9, ngram_range=(1, 2))
pipeline = Pipeline([("vectorizer", vectorizer), ("classifier", MultinomialNB())])

# alpha is the smoothing strength; grid search picks it with 5-fold CV on F1.
param_grid = {"classifier__alpha": [0.01, 0.1, 0.15, 0.2, 0.25, 0.5, 0.75, 1.0]}
grid_search = GridSearchCV(pipeline, param_grid, cv=5, scoring="f1")
grid_search.fit(df["message"], y)

best_model = grid_search.best_estimator_
print("Best model parameters:", grid_search.best_params_)
print("Best cross-validated F1:", round(grid_search.best_score_, 4))

model_filename = "spam_detection_model.joblib"
joblib.dump(best_model, model_filename)
print("Model saved to", model_filename)

# Upload for evaluation. The response contains the flag if the model is good enough.
url = "http://localhost:8000/api/upload"
with open(model_filename, "rb") as model_file:
    response = requests.post(url, files={"model": model_file})
print(json.dumps(response.json(), indent=4))
