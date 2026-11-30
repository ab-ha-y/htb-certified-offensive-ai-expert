# Spam Detection Lab: Every Piece of Code Explained in Plain English

> HTB Certified Offensive AI Expert -- Study Notes
> Module: Applications of AI in InfoSec | Section 14: Model Evaluation (Spam Detection)

This guide explains every line of the notebook and both scripts for someone new to coding. No ML or Python knowledge is assumed. Read it next to the files:

- `spam-detection-lab.ipynb` (the notebook)
- `train_and_upload.py` (same code as the notebook, as one script)
- `run_on_target.py` (the helper that ran the script on the lab VM)

---

## Contents

1. [The big picture in one story](#1-the-big-picture-in-one-story)
2. [A few ideas you need first](#2-a-few-ideas-you-need-first)
3. [What a Jupyter notebook is, and how this one is laid out](#3-what-a-jupyter-notebook-is-and-how-this-one-is-laid-out)
4. [The notebook and `train_and_upload.py`, piece by piece](#4-the-notebook-and-train_and_uploadpy-piece-by-piece)
5. [`run_on_target.py`, line by line](#5-run_on_targetpy-line-by-line)
6. [The terminal commands, explained](#6-the-terminal-commands-explained)
7. [Security angles worth remembering](#7-security-angles-worth-remembering)
8. [Glossary](#8-glossary)
9. [Try it yourself](#9-try-it-yourself)

---

## 1. The big picture in one story

Imagine you hire a mail-room clerk and want them to sort junk mail from real mail. You do not write rules like "if it says FREE, bin it". Instead you hand them 5,572 text messages that someone already labeled "spam" or "ham" (ham = legitimate), and say: study these.

The clerk notices patterns: spam is full of words like "prize", "claim" and "urgent", while ham is full of "lunch", "tomorrow" and "ok". After studying, they can look at a brand new message and say "this feels 98% like spam".

That is machine learning. In this lab:

| Story | Real thing in the code |
|-------|------------------------|
| The labeled messages | The SMS Spam Collection dataset |
| Tidying messages before studying | Preprocessing (lowercase, remove junk, chop up, shorten words) |
| Turning words into numbers so a computer can study them | `CountVectorizer` |
| The clerk's way of thinking | Naive Bayes (`MultinomialNB`) |
| Trying different "study settings" and keeping the best | `GridSearchCV` |
| Saving the trained clerk's brain to a file | `joblib.dump` |
| An examiner who tests the clerk on messages they never saw | The evaluation portal |
| The examiner handing you a certificate if you pass | The flag |

The whole job is: tidy -> count words -> learn -> tune -> save -> hand in.

---

## 2. A few ideas you need first

**Code is a list of instructions.** The computer reads from the top and does one line at a time.

**Python** is the language used here. Lines starting with `#` are comments: notes for humans that the computer ignores.

**A variable** is a labeled box. `x = 5` puts 5 in a box named `x`. Later, `x` means 5.

**A function** is a reusable recipe with a name. `def preprocess_message(message):` defines a recipe called `preprocess_message` that takes one ingredient (`message`) and hands back a result with `return`.

**A library (or package)** is code somebody else already wrote and shared, so you do not start from zero. You bring it in with `import`. This lab uses pandas (tables), scikit-learn (machine learning), nltk (human language tools), requests (talk to websites), and joblib (save files).

**Quotes** mean text. `"hello"` is text. A number needs no quotes.

**Square brackets `[ ]`** make a list: `[1, 2, 3]`. Curly brackets `{ }` make a dictionary: a label-to-value lookup like `{"alpha": 0.2}`.

**A table of data** in pandas is called a DataFrame, and by habit people name the variable `df`. Think of a spreadsheet: columns have names, rows are items.

---

## 3. What a Jupyter notebook is, and how this one is laid out

A normal Python script runs top to bottom in one go. A **Jupyter notebook** is a document made of **cells** that you run one at a time, and the results show right under each cell. It is like a lab notebook where each step has its result written beneath it. Good for learning because you can see what every step did.

There are two kinds of cells:

- **Markdown cells** hold readable text (headings, explanations). They do nothing when run.
- **Code cells** hold Python. When you run one, Jupyter sends it to the **kernel**: a Python process running in the background that remembers everything you did earlier. That is why order matters: a later cell uses boxes (variables) made by earlier cells. If you skip a cell, a later one can fail with "name not defined".

Behind the scenes, an `.ipynb` file is just a text file in a format called JSON. A shortened view of ours:

```json
{
 "cells": [
  { "cell_type": "markdown", "source": ["# Spam Detection Lab ..."] },
  { "cell_type": "code", "source": ["import io\n", "import re\n", "..."],
    "outputs": [], "execution_count": null }
 ],
 "metadata": { "kernelspec": { "name": "python3" } },
 "nbformat": 4
}
```

- `cells` is the list of cells, in order.
- `source` is the text inside a cell, one list entry per line.
- `outputs: []` and `execution_count: null` mean "never run, nothing saved". I cleared them on purpose so the flag never ends up in Git.
- `kernelspec` says which Python engine to use.

You never need to edit this JSON by hand. Jupyter does it for you.

### The 12 cells in this notebook

| # | Type | What it does |
|---|------|--------------|
| 1 | Markdown | Title and a summary of the pipeline |
| 2 | Code | Imports (brings in all the libraries) |
| 3 | Markdown | Heading: "1. Load the dataset" |
| 4 | Code | Loads the messages into a table |
| 5 | Markdown | Heading: "2. Preprocess" |
| 6 | Code | Cleans every message and makes the 0/1 labels |
| 7 | Markdown | Heading: "3. Train" |
| 8 | Code | Builds the pipeline, tunes it, picks the best model |
| 9 | Markdown | Heading: "4. Save the model" |
| 10 | Code | Saves the model to a file |
| 11 | Markdown | Heading: "5. Upload for evaluation" |
| 12 | Code | Sends the file to the portal and prints the result |

`train_and_upload.py` is the same code from the code cells, joined into one file so it can run without Jupyter.

---

## 4. The notebook and `train_and_upload.py`, piece by piece

### Cell 2: the imports

```python
import io
import re
import zipfile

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
```

This is like laying all your tools on the bench before starting. Nothing is "done" yet.

| Line | What it brings in | Why we need it |
|------|-------------------|----------------|
| `import io` | Tools for working with data held in memory | To open a downloaded zip without saving it first |
| `import re` | "Regular expressions": a mini language for finding text patterns | To strip unwanted characters |
| `import zipfile` | Tools for `.zip` files | The dataset arrives zipped |
| `import joblib` | A tool for saving Python objects to disk | To save the trained model |
| `import nltk` | The Natural Language Toolkit | Word-splitting and word lists |
| `import pandas as pd` | pandas, nicknamed `pd` | Holding the messages in a table |
| `import requests` | A friendly way to talk to websites | To download the dataset and upload the model |
| `from nltk.corpus import stopwords` | The list of "filler words" | To drop words like "the" and "is" |
| `from nltk.stem import PorterStemmer` | A tool that shortens words to their roots | "winning" and "wins" both become "win" |
| `from nltk.tokenize import word_tokenize` | A smart word splitter | Splits a sentence into words and punctuation |
| `from sklearn...CountVectorizer` | Turns text into word counts | Computers need numbers |
| `from sklearn...GridSearchCV` | Tries many settings and scores each | Finds the best setting |
| `from sklearn...MultinomialNB` | The Naive Bayes learner | The actual "clerk" |
| `from sklearn...Pipeline` | Chains steps into one object | Vectorizer + learner travel together |

`import X as Y` just gives a short nickname. `from X import Y` pulls one named item out of a library so you can use it directly.

```python
for pkg in ("punkt", "punkt_tab", "stopwords"):
    nltk.download(pkg, quiet=True)
```

nltk keeps its language data (word lists, sentence-splitting rules) in separate downloads. This loop goes through three names and downloads each one.

- `for pkg in (...)`: do the indented line once for each item, with `pkg` set to each name in turn.
- `punkt` and `punkt_tab` are the data `word_tokenize` needs to split text (the second is the newer file format).
- `stopwords` is the list of filler words.
- `quiet=True` means "do not print progress".

On the lab VM there is no internet, so these downloads fail silently, and that is fine because the VM already has the data installed. You will see a `[nltk_data] ... Temporary failure in name resolution` message in the output. It is harmless.

### Cell 4: load the dataset

```python
from pathlib import Path

local_copy = Path("data/sms_spam_collection/SMSSpamCollection")

if local_copy.exists():
    dataset_path = local_copy
else:
    url = "https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip"
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(response.content)) as z:
        z.extract("SMSSpamCollection", ".")
    dataset_path = Path("SMSSpamCollection")

df = pd.read_csv(dataset_path, sep="\t", header=None, names=["label", "message"])
print(df.shape)
print(df["label"].value_counts())
```

The goal: end up with a table called `df` with two columns, `label` (spam or ham) and `message` (the text).

- `Path(...)` represents a file location. `local_copy.exists()` asks "is there a file there?"
- **If yes** (as on the lab VM), use it. **If no**, download it:
  - `requests.get(url, timeout=60)` fetches the zip. `timeout=60` means "give up after 60 seconds instead of hanging forever".
  - `response.raise_for_status()` stops with an error if the website answered "not found" or "forbidden". Without it, the code would carry on pretending it got data.
  - `io.BytesIO(response.content)` wraps the downloaded bytes so they behave like a file. `zipfile.ZipFile(...)` opens that "file" as a zip. `z.extract("SMSSpamCollection", ".")` pulls the one file out into the current folder (`.` means "here"). `with ... as z:` closes the zip neatly when done.
- `pd.read_csv(...)` reads a table from a text file:
  - `sep="\t"` means columns are separated by a tab character (`\t` is how you write a tab).
  - `header=None` means "the file has no title row".
  - `names=["label", "message"]` gives the two columns their names.
- `print(df.shape)` shows the size as (rows, columns). I got `(5572, 2)`: 5,572 messages, 2 columns.
- `df["label"].value_counts()` counts how many rows are "ham" and how many are "spam". About 13% are spam.

### Cell 6: preprocessing

Computers are literal. "FREE!!!", "free" and "Free" look like three different words unless you tidy up first.

```python
stop_words = set(stopwords.words("english"))
stemmer = PorterStemmer()
```

- `stopwords.words("english")` is the list of common filler words (the, is, at, and so on). `set(...)` turns it into a structure that answers "is this word in the list?" very fast.
- `PorterStemmer()` creates the word-shortener tool and puts it in the box `stemmer`.

```python
def preprocess_message(message):
    message = message.lower()
    message = re.sub(r"[^a-z\s$!]", "", message)
    tokens = word_tokenize(message)
    tokens = [word for word in tokens if word not in stop_words]
    tokens = [stemmer.stem(word) for word in tokens]
    return " ".join(tokens)
```

This recipe takes one message and returns a cleaned-up version. Step by step:

1. `message.lower()`: make everything lowercase. "FREE" becomes "free".
2. `re.sub(r"[^a-z\s$!]", "", message)`: delete every character that is **not** allowed.
   - `re.sub(pattern, replacement, text)` means "replace what matches the pattern with the replacement". The replacement here is `""` (nothing), so matches are deleted.
   - The pattern `[^a-z\s$!]` reads as: `[ ]` any one character from this set; `^` at the start means "NOT"; `a-z` the letters a to z; `\s` any whitespace (space, tab, newline); `$` and `!` literally a dollar sign and an exclamation mark. So: "match anything that is not a letter, whitespace, `$` or `!`", then delete it. Numbers, apostrophes, full stops, URLs' slashes and so on vanish.
   - The `r` before the quote says "treat backslashes literally", which regex needs.
3. `word_tokenize(message)`: chop the text into a list of **tokens** (words and punctuation marks).
4. `[word for word in tokens if word not in stop_words]`: a **list comprehension**, a compact loop. It reads "make a new list containing each `word` from `tokens`, but only if it is not a filler word."
5. `[stemmer.stem(word) for word in tokens]`: "make a new list where each word is replaced by its stem". "congratulations" becomes something like "congratul", "claiming" becomes "claim".
6. `" ".join(tokens)`: glue the list back into one string with spaces between.
7. `return` hands the result back.

A rough example (the exact result can differ slightly):

```
Before: "Congratulations! You've won a $1000 Walmart gift card. Go to http://bit.ly/1234 to claim now."
After:  something like "congratul ! youv $ walmart gift card go httpbitly claim"
```

```python
df["message"] = df["message"].apply(preprocess_message)
y = df["label"].apply(lambda x: 1 if x == "spam" else 0)
```

- `df["message"].apply(preprocess_message)` runs the recipe on **every** message and stores the cleaned text back in the same column.
- The second line builds `y`, the **answer key**: for each label, `1` if it is spam, else `0`. `lambda x: ...` is a tiny one-line anonymous function. Models need numbers, not the words "spam" and "ham".

Important: the portal cleans **its** test messages with the same recipe. If yours differed, the portal would speak a different "language" than your model learned.

### Cell 8: train

```python
vectorizer = CountVectorizer(min_df=1, max_df=0.9, ngram_range=(1, 2))
```

**CountVectorizer** turns each message into a row of word counts (a "bag of words": order is ignored, only counts matter). Picture a giant table: one column per word in the vocabulary, one row per message, each cell holding how many times that word appears.

Its three settings:

- `min_df=1`: keep a word if it appears in at least 1 message (so keep everything).
- `max_df=0.9`: drop a word that appears in more than 90% of messages. If nearly every message has it, it cannot help tell spam from ham.
- `ngram_range=(1, 2)`: count single words **and** pairs of neighbouring words. "free prize" becomes the features "free", "prize" and "free prize". Pairs catch phrases that single words miss.

A detail worth knowing: CountVectorizer by default only keeps tokens of two or more letters or digits, so the lone `$` and `!` that preprocessing kept are quietly ignored when counting. Spam clues still come through in the words.

```python
pipeline = Pipeline([
    ("vectorizer", vectorizer),
    ("classifier", MultinomialNB()),
])
```

A **Pipeline** is an assembly line with named stations: first `vectorizer` (text to counts), then `classifier` (counts to a verdict). Why bother? Because the portal will hand your saved object some text and expect an answer. A pipeline does both steps itself. If you saved only the classifier, the portal would have to know how to count words your way.

**MultinomialNB** is the "clerk's way of thinking", Naive Bayes:

- "Bayes" refers to a method for updating a guess when you see evidence.
- It learns: among spam messages, how common is each word? Among ham, how common? For a new message it asks "how likely is this set of words if it were spam, versus if it were ham?" and picks the more likely side.
- "Naive" because it pretends each word is independent of the others. That is not strictly true ("free" and "prize" often travel together), but the simplification works surprisingly well and is very fast.
- "Multinomial" means it works with word counts.

```python
param_grid = {"classifier__alpha": [0.01, 0.1, 0.15, 0.2, 0.25, 0.5, 0.75, 1.0]}
```

A **parameter** is a setting you choose before learning. Naive Bayes has one that matters, **alpha**, the smoothing strength. Without smoothing, a word never seen in spam during study would make the "this is spam" probability exactly zero, wiping out everything else. Alpha adds a tiny pretend count to every word so nothing is ever impossible. Small alpha trusts the data closely, large alpha is more cautious.

`classifier__alpha` means "the `alpha` setting of the station named `classifier`" (double underscore, the pipeline's way of pointing inside a station). The list holds 8 values to try.

```python
grid_search = GridSearchCV(pipeline, param_grid, cv=5, scoring="f1")
grid_search.fit(df["message"], y)
```

**GridSearchCV** tries every value in the grid and scores each fairly:

- `cv=5` is **5-fold cross-validation**. The data is split into 5 equal slices. Study on 4 slices, test on the 5th, then rotate until each slice has been the test once, and average the 5 scores. This stops the model from "passing" by memorising the exam.
- `scoring="f1"` says how to grade. **F1** balances two things: precision (of the messages I called spam, how many really were?) and recall (of all the real spam, how much did I catch?). Plain accuracy can mislead because only about 13% of messages are spam: a clerk who says "ham" every time is 87% accurate and completely useless. F1 punishes that.
- `.fit(messages, y)` means "go and do it": 8 alpha values x 5 folds = 40 trainings, then one final training of the winner on all the data. That is why the run takes about a minute.

```python
best_model = grid_search.best_estimator_
print("Best model parameters:", grid_search.best_params_)
print("Best cross-validated F1:", round(grid_search.best_score_, 4))
```

- `best_estimator_` is the winning pipeline, already retrained on everything.
- `best_params_` shows the winning setting. Mine: `{'classifier__alpha': 0.2}`.
- `best_score_` is its average F1 across the 5 test slices. Mine: 0.9388 (1.0 would be perfect). `round(x, 4)` trims to 4 decimals.

### Cell 10: save the model

```python
model_filename = "spam_detection_model.joblib"
joblib.dump(best_model, model_filename)
print("Model saved to", model_filename)
```

Training takes a minute, so you do not want to repeat it every time. `joblib.dump(object, filename)` freezes the trained pipeline into a file; `joblib.load(filename)` brings it back later. This file is the "trained clerk's brain" that gets handed in.

### Cell 12: upload for evaluation

```python
import json

url = "http://localhost:8000/api/upload"

with open(model_filename, "rb") as model_file:
    files = {"model": model_file}
    response = requests.post(url, files=files)

print(json.dumps(response.json(), indent=4))
```

- `localhost` means "this same machine". The code runs on the lab VM, and the portal is also on the VM at port 8000, so it points at itself. (`/api/upload` is the portal's upload address.)
- `open(model_filename, "rb")`: open the file for reading ("r") in **binary** ("b") mode, because it is not plain text. `with ... as model_file:` closes it cleanly afterwards.
- `files = {"model": model_file}`: the label `"model"` is the name of the form field the portal expects. It is the same idea as choosing a file in a web page's upload box, where the box has an internal name.
- `requests.post(url, files=files)` sends the upload. `post` is the web request type used for sending data.
- `response.json()` turns the portal's reply into a Python dictionary; `json.dumps(..., indent=4)` prints it neatly spread over lines.

The reply has two fields: `accuracy` (my run: about 0.913, meaning 91.3% right on the portal's secret messages) and `flag` (the proof you passed).

### `train_and_upload.py` versus the notebook

Same code, with two small differences:

- It reads `"SMSSpamCollection"` directly instead of the "check, else download" logic, because I uploaded a copy of the dataset next to it.
- Everything is in one file with comments, so you run it with `python train_and_upload.py` and nothing is shown until it ends.

---

## 5. `run_on_target.py`, line by line

**Why this file exists.** The Pwnbox (my desktop in the browser) had no machine-learning libraries, but the lab VM did. The portal also lives on the VM. So the training had to run **on the VM**. Jupyter on the VM happens to offer a terminal over the network, and this script uses that: send files across, run a command there, and print what comes back.

```python
import base64
import json
import sys
import time

import requests
import websocket
```

- `base64` turns any file into plain text letters so it can travel inside a JSON message.
- `json` writes and reads JSON.
- `sys` gives access to the words typed after the script name.
- `time` is a clock.
- `requests` makes web requests. `websocket` (from the `websocket-client` package I installed) holds a live two-way connection.

```python
HOST = "10.129.205.188:8888"
BASE = "http://" + HOST
```

`HOST` is the VM's address and the Jupyter port. This IP changes each time you spawn a target, so you edit it. `BASE` just glues `http://` on the front so it is written once.

```python
command, watch_seconds, files = sys.argv[1], float(sys.argv[2]), sys.argv[3:]
```

`sys.argv` is the list of everything typed on the command line. For `python run_on_target.py 'cd /ai' 90 a.py b.csv`:

- `sys.argv[0]` is the script name itself,
- `sys.argv[1]` is `'cd /ai'`: the command to run on the VM,
- `sys.argv[2]` is `90`: how many seconds to keep listening (`float(...)` turns the text "90" into a number),
- `sys.argv[3:]` is everything from the third word on: the files to upload.

This one line fills three boxes at once.

```python
session = requests.Session()
session.get(BASE + "/tree")
xsrf = session.cookies.get("_xsrf", "")
headers = {"X-XSRFToken": xsrf}
```

This is the part that failed the first time, and it teaches something real.

- A `Session` is a browser-like object that remembers cookies between requests.
- Jupyter protects itself against **XSRF** (cross-site request forgery: a malicious page tricking your browser into sending commands to a site where you are logged in). Its defence is like a ticket stub. When you first visit, Jupyter gives you a secret stub in a cookie called `_xsrf`. Any request that **changes** something must show the same stub in a header called `X-XSRFToken`. A forged request from another site cannot read your cookie, so it cannot show the stub.
- `session.get(BASE + "/tree")` is a harmless first visit so Jupyter hands over the stub. We read it from the cookies (`""` is the fallback if there is none) and put it in `headers` for later.

My first version skipped this and got `KeyError: 'name'`, because Jupyter refused the unstamped request and replied with an error message instead of a terminal name.

```python
for path in files:
    body = {
        "type": "file",
        "format": "base64",
        "content": base64.b64encode(open(path, "rb").read()).decode(),
    }
    session.put(BASE + "/api/contents/" + path.split("/")[-1], headers=headers, json=body).raise_for_status()
```

For each file to upload:

- `open(path, "rb").read()` reads the file's raw bytes.
- `base64.b64encode(...)` turns the bytes into base64, and `.decode()` turns that into normal text.
- `body` is the JSON package Jupyter's file API expects: it is a file, in base64 form, with this content.
- `path.split("/")[-1]` keeps only the file name from a path (`~/job.py` becomes `job.py`).
- `session.put(...)` sends it with the ticket stub (`headers`). `put` is the web request type for "store this here". The file lands in Jupyter's root folder, `/ai`.
- `.raise_for_status()` stops with an error if Jupyter refused.

```python
terminal = session.post(BASE + "/api/terminals", headers=headers).json()["name"]
```

Asks Jupyter to open a new terminal and reads the terminal's `name` (like `"1"`) from the reply.

```python
cookies = "; ".join(k + "=" + v for k, v in session.cookies.items())
ws = websocket.create_connection(
    "ws://" + HOST + "/terminals/websocket/" + terminal, timeout=5, cookie=cookies
)
```

A normal web request is like sending a letter and waiting for a reply: one question, one answer. A **websocket** is like an open phone line: either side can talk at any time, which is what a live terminal needs. The first line rebuilds the cookie text, and the second dials in with a 5-second patience limit on listening.

```python
ws.send(json.dumps(["stdin", command + "\n"]))
```

Types the command into the terminal. Jupyter terminals speak in small JSON lists: `["stdin", "text"]` means "this is keyboard input", and what comes back is `["stdout", "text"]` (screen output). The `"\n"` is the Enter key.

```python
start = time.time()
while time.time() - start < watch_seconds:
    try:
        message = json.loads(ws.recv())
    except Exception:
        continue
    if message[0] == "stdout":
        print(message[1], end="", flush=True)
```

Listen and print until time is up:

- `time.time() - start` is seconds elapsed. `while` repeats the indented block as long as that is under the limit.
- `ws.recv()` waits for the next message, but for at most 5 seconds. If nothing arrives it raises an error. `try/except` catches that, and `continue` goes round again, which also lets the loop check the clock.
- If a message is screen output (`"stdout"`), print its text. `end=""` stops `print` adding an extra blank line, and `flush=True` shows it immediately.

**Shorter copy:** on the Pwnbox I typed a trimmed version (no comments) as `~/t.py` to save typing. It does the same thing.

---

## 6. The terminal commands, explained

A **terminal** is a text window where you type commands. Here is every kind of command used and what its pieces mean.

| Command piece | Meaning |
|---------------|---------|
| `nmap -Pn -sV -p 22,8000,8888 IP` | Scan a machine. `-Pn` skip "is it alive?" pings, `-sV` identify software and versions, `-p` only check these ports. A **port** is a numbered door on a machine; each service listens on one. |
| `curl` | Make a web request from the terminal. |
| `-s` | Silent: hide the progress bar. |
| `-o /dev/null` | Throw the page body away (`/dev/null` is a black hole). |
| `-w "uci:%{http_code}\n"` | After the request, print the status code. 200 means OK. |
| `-I` | Ask for the headers only (a quick "are you there?"). |
| `-m 8` | Give up after 8 seconds. |
| `-L` | Follow redirects. |
| `-i` | Include the response headers in the output. |
| `-X POST` | Use the POST request type. |
| `python3 -m venv ~/v` | Make a private, isolated Python workspace (a "virtual environment") in folder `v`, so installs do not disturb the system. |
| `~/v/bin/pip -q install ...` | Install libraries into that workspace. `-q` is quiet. |
| `A && B` | Run B only if A succeeded. |
| `A ; B` | Run B after A regardless. |
| `A \| B` | Pipe: feed A's output into B. `tail -20` keeps the last 20 lines; `head -c 600` keeps the first 600 characters. |
| `2>&1` | Merge error messages into the normal output so both pass through the pipe. |
| `2>/dev/null` | Throw away error messages (for example "permission denied" noise from `find`). |
| `cat > file <<'EOF' ... EOF` | A **heredoc**: write everything typed up to the line `EOF` into a file. The quotes around `'EOF'` stop the shell from reinterpreting `$` and backslashes in your text. |
| `cd /ai` | Change folder. Plain `cd` goes to your home folder. |
| `find / -name job.py` | Search the whole disk (`/`) for a file with that name. |
| `unzip -o -q s.zip file` | Extract one file from a zip. `-o` overwrite, `-q` quiet. |
| `wc -l file` | Count lines in a file. |
| `~` | Shortcut for your home folder. |

The command that did the real work:

```bash
~/v/bin/python ~/t.py 'cd /ai; clear; /home/jupyter/miniconda3/envs/ai/bin/python job.py 2>&1 | tail -20; echo JOBDONE' 90
```

Read it left to right:

1. `~/v/bin/python ~/t.py`: run my helper using the Python from my private workspace.
2. The text in single quotes is the command **sent to the VM**: go to `/ai`, clear the screen, run `job.py` using the VM's machine-learning Python (`/home/jupyter/miniconda3/envs/ai/bin/python`, the path found in Jupyter's kernel list), keep the last 20 lines of output, then print `JOBDONE` so I know it finished.
3. `90`: listen for 90 seconds.

---

## 7. Security angles worth remembering

- **Loading a model file can run code.** `joblib` files are built on Python's "pickle" format, and unpickling an untrusted file can execute whatever the file's author wanted. The portal loads files that users upload, which is exactly the situation where this becomes a vulnerability. Only ever load models from sources you trust. This idea comes back in the module on attacking AI applications and model deployment.
- **An open Jupyter is a remote shell.** The lab's Jupyter needed no password, and I was able to open a terminal on the machine from the network. In real life, an exposed, unauthenticated Jupyter is a serious finding.
- **XSRF tokens** are a simple, useful defence. Now you have seen one from the client side.
- **Match training and serving.** A model is only as good as how closely real-world input matches what it learned from: same preprocessing, same library versions.

---

## 8. Glossary

| Term | Plain meaning |
|------|---------------|
| Ham | A legitimate (not spam) message |
| Dataset | The collection of example messages with labels |
| Label | The right answer for an example (spam or ham) |
| Feature | A measurable clue the model uses (here: how often a word or word pair appears) |
| Token | One chopped-up piece of text, usually a word |
| Stop words | Very common filler words (the, is, a) |
| Stemming | Cutting words down to a root ("claiming" to "claim") |
| Bag of words | Representing text as word counts, ignoring order |
| N-gram | A run of N words in a row (2 = bigram) |
| Model | The learned "brain" that makes predictions |
| Training / fitting | The learning step |
| Parameter / hyperparameter | A setting you choose before training (like alpha) |
| Grid search | Trying every setting in a list and keeping the best |
| Cross-validation | Repeatedly training on part of the data and testing on the rest, to judge fairly |
| Precision | Of everything I flagged, how much was truly spam |
| Recall | Of all the true spam, how much I caught |
| F1 | A single score balancing precision and recall |
| Pipeline | Several steps chained into one object |
| Kernel | The background Python process behind a notebook |
| Serialization | Turning an object into a file (and back) |
| Port | A numbered door on a machine where a service listens |
| XSRF | Tricking your browser into sending unwanted requests; stopped by secret tokens |
| Websocket | A live two-way connection |

---

## 9. Try it yourself

Change one thing at a time and re-run the notebook. Each is a small experiment to build intuition:

1. **Shrink the grid**: use `[0.01, 1.0]`. Does the best alpha change?
2. **Drop the pairs**: set `ngram_range=(1, 1)`. Does the cross-validated F1 go down? (The lab text hints it matters.)
3. **Skip stemming**: remove the stemming line in `preprocess_message`. Better or worse?
4. **Print the 20 most spam-like words**: after training, look at `best_model.named_steps["classifier"].feature_log_prob_` together with `best_model.named_steps["vectorizer"].get_feature_names_out()` and sort. This shows what the clerk actually learned.
5. **Test your own message**: `best_model.predict([preprocess_message("Win a free iPhone now!!!")])` gives 1 for spam, 0 for ham. Remember to preprocess first.
6. **Break it on purpose**: skip the lowercase step and re-train. Then read the cross-validated F1.
