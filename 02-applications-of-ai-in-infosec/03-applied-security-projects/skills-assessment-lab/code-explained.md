# Code explained in plain English

Covers `train_and_upload.py` and the notebook (same code).

## 1. The big picture
We want a program that reads a movie review and says "positive" or "negative". We show it 25,000 reviews that humans already labelled. It counts which words show up more in good reviews ("wonderful", "great") and which show up more in bad ones ("waste", "boring"). For a new review it adds up that evidence and picks the likelier side. This is **Naive Bayes**: "naive" because it treats every word as an independent clue, which is not true but works surprisingly well for text.

Security link: the same technique powers spam filters, phishing detection and text moderation, like the spam lab earlier in this module.

## 2. Basics you need
- **Label**: the right answer (1 positive, 0 negative).
- **Bag of words**: the review becomes a table of word counts; word order is ignored.
- **Pipeline**: several steps chained into one object.
- **Accuracy**: share of test reviews classified correctly.
- **joblib**: saves a Python object to a file so another program can load it.

## 3. The code, piece by piece

```python
import json, os, zipfile, joblib, requests
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
```
`json` reads the data files, `zipfile` unpacks the download, `joblib` saves the model, `requests` uploads it. The three `sklearn` imports are the word counter, the Naive Bayes classifier and the pipeline.

```python
MIN_ACC, MAX_ACC = 0.75, 0.87
MODEL_FILE = "skills_assessment.joblib"
```
The accuracy window I wanted (the script only uploads if the model lands inside it) and the file name the lab expects.

```python
if not os.path.exists("train.json"):
    with zipfile.ZipFile("skills_assessment_data.zip") as z:
        z.extractall(".")
```
Unzip once; skip if `train.json` is already there.

```python
train = json.load(open("train.json"))
X_train, y_train = [d["text"] for d in train], [d["label"] for d in train]
```
Each entry is `{"text": "...", "label": 1}`. We split them into two parallel lists: the reviews (`X`) and the answers (`y`). Same for the test file.

```python
model = Pipeline([
    ("vectorizer", CountVectorizer(max_features=5000, stop_words="english")),
    ("classifier", MultinomialNB()),
])
```
Step 1 `CountVectorizer`: learns a vocabulary of the 5,000 most common words (`max_features`) and turns each review into 5,000 counts. `stop_words="english"` drops filler words such as "the" and "and". Step 2 `MultinomialNB`: Naive Bayes for count data.
Why a pipeline? The portal sends **raw text**. The saved model must do the counting itself, otherwise it would receive text it cannot read.

```python
model.fit(X_train, y_train)
```
Training: the vectorizer builds its vocabulary from the training reviews, then Naive Bayes learns how often each word appears in positive versus negative reviews.

```python
acc = model.score(X_test, y_test)
```
Predicts all 25,000 test reviews (never seen in training) and returns the share it got right. I got 0.8329.

```python
joblib.dump(model, MODEL_FILE)
```
Saves the whole pipeline (vocabulary and learned word weights) to one file.

```python
if MIN_ACC <= acc <= MAX_ACC:
    with open(MODEL_FILE, "rb") as model_file:
        response = requests.post("http://localhost:5000/api/upload", files={"model": model_file})
    print(json.dumps(response.json(), indent=4), flush=True)
```
If the accuracy is in the window, send the file (`"rb"` = read as raw bytes) to the portal as a form upload called `model`, and print its JSON answer, which contains the flag.

## 4. Terminal commands used
| Command | Meaning |
|---|---|
| `wget -q -O file URL` | Download a file quietly and name it `file` |
| `ls -la file` | Show its size (check it matches) |
| `cat > ~/sa.py <<'EOF' ... EOF` | Write the text between the markers into a file |
| `t.py '<cmd>' 150 file1 file2` | Upload the files to the VM, run `<cmd>` there, watch 150 s |
| `cd /ai` | Go to Jupyter's root on the VM |

## 5. Security angles
- A model that classifies text is itself an attack surface: attackers can pad spam with positive-sounding words to push a bag-of-words model the wrong way (adversarial text).
- Loading a joblib/pickle file runs code. The portal loads what we upload, and you should never load model files from untrusted people.
- Dataset downloads should be size- and source-checked; here the Pwnbox copy was 24,479,290 bytes, identical to the browser download.

## 6. Glossary
- **Naive Bayes**: classifier that multiplies per-word probabilities.
- **Stop words**: very common words ignored in counting.
- **Vocabulary**: the list of words the model knows.
- **Overfitting**: memorising training reviews instead of learning general patterns.

## 7. Exercises
1. Swap `CountVectorizer` for `TfidfVectorizer` and the classifier for `LogisticRegression`; compare accuracy (about 88%).
2. Change `max_features` to 1,000 and 20,000. How does accuracy move?
3. Add `ngram_range=(1, 2)` so word pairs like "not good" count as features.
4. Print the 20 words with the highest weight for each class.
