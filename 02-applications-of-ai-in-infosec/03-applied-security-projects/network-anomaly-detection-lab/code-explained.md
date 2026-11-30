# Code explained in plain English

Covers `train_and_upload.py` and the notebook (same code; the notebook adds a chart).

## 1. The big picture
Imagine a security guard watching a building's door log. Each row says who came in, how long they stayed, how much they carried, and how many times they tried the handle. The guard has seen thousands of past logs labelled "normal" or "attack type X". We teach a computer (a **Random Forest**) to do the same: look at a new row and say which label fits.

A Random Forest is many small decision trees, each asking yes/no questions ("did this connection send more than N bytes?"). Each tree votes and the majority wins. Many weak voters are more reliable than one.

Our five labels: **0 Normal, 1 DoS** (flooding a service), **2 Probe** (scanning for open ports), **3 Privilege** (trying to become admin), **4 Access** (guessing passwords, getting in without rights).

## 2. Basics you need
- **DataFrame (`df`)**: a table in memory, from the `pandas` library. Rows are connections, columns are measurements.
- **Feature**: one input column the model looks at. **Label**: the answer column we want it to predict.
- **Training vs test**: we hide some rows while training, then check the model on them. It's like studying with practice questions and then sitting a different exam.
- **One-hot encoding**: models only understand numbers. A column holding "tcp" / "udp" / "icmp" becomes three columns of 0 and 1 (`protocol_type_tcp` is 1 when the row is TCP).

## 3. Cell map (notebook)
| Cell | Purpose |
|---|---|
| Imports | Load the libraries |
| Dataset | Use `data/KDD+.txt` if present, else download and unzip |
| Load | Read the file and name the 43 columns |
| Label | Group attack names into 5 classes |
| Features | One-hot encode text columns, add 34 numeric ones |
| Split | Train / validation / test |
| Train | Fit the Random Forest |
| Evaluate | Print metrics, draw confusion matrix |
| Save | Write the `.joblib` file |
| Upload | Send it to the portal |

## 4. The code, piece by piece

```python
import json, joblib, pandas as pd, requests
```
`json` pretty-prints the portal's reply. `joblib` saves the trained model to a file. `pandas` handles tables. `requests` talks to web servers.

```python
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
```
Tools from scikit-learn: the model, the scoring functions, and the data splitter.

```python
file_path = "data/KDD+.txt"
```
Where the dataset sits on the VM. The VM has no internet, so the lab provides it there.

```python
columns = [ "duration", "protocol_type", ... "attack", "level" ]
df = pd.read_csv(file_path, names=columns)
```
The file has no header line, so we give the 43 names ourselves. `read_csv` turns the text file into a table.

Some of the columns, in plain words: `duration` seconds the connection lasted; `src_bytes` / `dst_bytes` bytes sent and received; `num_failed_logins` failed password attempts; `serror_rate` share of connections ending in SYN errors (a classic flood sign); `attack` the true label name; `level` how hard the row is to classify.

```python
df["attack_flag"] = df["attack"].apply(lambda a: 0 if a == "normal" else 1)
```
Makes a simple normal/attack column. `apply` runs the little function on every row. The lab builds it but we train on the 5-class label below.

```python
dos_attacks = [...]; probe_attacks = [...]; privilege_attacks = [...]; access_attacks = [...]
def map_attack(attack): ...
df["attack_map"] = df["attack"].apply(map_attack)
```
The dataset has dozens of attack names such as `neptune`, `smurf`, `nmap`, `guess_passwd`. We put each into a family and give it a number: DoS 1, Probe 2, Privilege 3, Access 4. Anything not listed (really just "normal") is 0. `attack_map` is our answer column.

```python
encoded = pd.get_dummies(df[["protocol_type", "service"]])
```
One-hot encodes the two text columns (`service` is things like http, ftp, smtp). Result: many 0/1 columns.

```python
numeric_features = [ ...34 names... ]
train_set = encoded.join(df[numeric_features])
multi_y = df["attack_map"]
```
We pick the numeric columns we want (leaving out a few such as `land`, `logged_in` that the lesson skips), and glue them next to the one-hot columns. `train_set` is the inputs (X); `multi_y` is the answers (y). The column **order and names** must match what the portal builds, which is why we follow the lesson exactly.

```python
train_X, test_X, train_y, test_y = train_test_split(train_set, multi_y, test_size=0.2, random_state=1337)
multi_train_X, multi_val_X, multi_train_y, multi_val_y = train_test_split(train_X, train_y, test_size=0.3, random_state=1337)
```
First split: 80% for building, 20% locked away as the **test set**. Second split: the 80% is cut again, 70% to **train** and 30% as a **validation set** for a first check. `random_state=1337` fixes the shuffle so everyone gets the same split.

```python
rf_model_multi = RandomForestClassifier(random_state=1337)
rf_model_multi.fit(multi_train_X, multi_train_y)
```
Creates the forest (default 100 trees) and `fit` trains it on the training rows and their labels.

```python
def report(name, X, y):
    predictions = rf_model_multi.predict(X)
    ...
```
`predict` asks the model for a label per row. We compare with the true labels:
- **Accuracy**: share of rows predicted correctly.
- **Precision**: when it says "attack of type X", how often is it right.
- **Recall**: of all real type X attacks, how many it caught.
- **F1**: a balance of precision and recall.
`average="weighted"` averages the five classes, weighting each by its size.

```python
joblib.dump(rf_model_multi, "network_anomaly_detection_model.joblib")
```
Saves the trained model to disk, like saving a game.

```python
with open(model_filename, "rb") as model_file:
    response = requests.post("http://localhost:8001/api/upload", files={"model": model_file})
print(json.dumps(response.json(), indent=4))
```
Opens the file in binary mode and sends it as a form upload named `model` to the grading portal. The portal loads it, tests it on its own hidden data and replies with the accuracy and a flag when it's good enough.

## 5. The confusion matrix (notebook only)
A 5 by 5 grid: rows are the true class, columns the predicted class. A perfect model fills only the diagonal. Off-diagonal cells show which attack types get mixed up (usually the rare Privilege and Access ones).

## 6. Terminal commands used
| Command | Meaning |
|---|---|
| `cat > file <<'EOF' ... EOF` | Write everything between the markers into a file |
| `~/v/bin/python ~/t.py '<cmd>' 150 file` | Upload `file` to the VM, run `<cmd>` there, watch 150 seconds |
| `cd /ai` | Go to Jupyter's root folder on the VM |
| `... \| tail -25` | Show only the last 25 lines |
| `find / -iname "KDD*" 2>/dev/null` | Search the disk for the dataset, hiding permission errors |
| `curl -s -o /dev/null -w "%{http_code}"` | Print only the HTTP status of a URL |

## 7. Security angles
- Real IDS models learn from flow features exactly like these. DoS and Probe are easy because they leave loud statistical fingerprints; Privilege and Access attacks are rare and look like normal logins, so they are the hard classes.
- NSL-KDD is old and clean. Real traffic is encrypted, messy and drifts over time, so a lab score of 99% does not carry over to production.
- Uploading a pickled/joblib model to a server is a risk: loading it can run arbitrary code. Never load models from people you don't trust.
- An attacker who knows the features can shape traffic (slow scans, small packets) to evade the model.

## 8. Glossary
- **Random Forest**: many decision trees voting together.
- **Overfitting**: memorising the training rows and doing badly on new ones.
- **Validation set**: rows used to check the model while you are still tuning it.
- **Test set**: the final exam, used once.
- **Serialization**: saving a Python object to a file (joblib).

## 9. Exercises
1. Change `n_estimators` (try 10 and 300) and compare F1.
2. Train on `attack_flag` instead and see how binary accuracy compares.
3. Print `rf_model_multi.feature_importances_` next to the column names. Which features matter most?
4. Drop all `dst_host_*` columns and see which class suffers.
