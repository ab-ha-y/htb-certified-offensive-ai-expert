# Spam Detection Lab: Walkthrough and Every Command

> HTB Certified Offensive AI Expert -- Study Notes
> Module: Applications of AI in InfoSec | Section 14: Model Evaluation (Spam Detection)
> Date done: 30 Nov 2026

This is a record of what I did, in order, with every command, what it printed, and what went wrong. The flag is not recorded here; run the lab to get your own.

---

## 1. The task

Question: "What is the flag you get from submitting a good model for evaluation?"

Train a spam classifier, save it with `joblib`, upload it to the evaluation portal on the Playground VM, and the portal returns a flag if the model is good enough.

## 2. The three machines involved

```
 Browser (HTB Academy page)
      |
      |  Pwnbox: web-based Parrot Linux desktop. Has internet, NO scikit-learn.
      |     |
      |     |  VPN (10.10.x.x)
      |     v
      |  Target / Playground VM (10.129.x.x, IP changes each spawn)
      |     - port 8000  Flask evaluation portal  (/api/upload)
      |     - port 8888  Jupyter (no password)    root dir /ai
      |     - Python env "ai": scikit-learn 1.5.2, nltk 3.9.1, pandas 2.2.3
      |     - NO internet, but already has the dataset and nltk data
```

Why this matters: the only place that has the ML libraries is the target, and the portal is on the target's `localhost:8000`, so the training script has to run on the target.

## 3. Step by step

All commands below were typed in the Pwnbox terminal unless noted. `<VM-IP>` was `10.129.205.188` in my run; it changes every time you spawn.

### Step 1. Spawn the target

On the lab page, press **Spawn the target system** and wait about a minute for the IP to appear. The Pwnbox was already running (Connect to HTB, Pwnbox tab).

### Step 2. See what the target is running

```bash
nmap -Pn -sV -p 22,8000,8888 <VM-IP>
```

- `-Pn` skip the ping check (HTB targets often drop ping)
- `-sV` detect service versions
- `-p` only these ports

Result:

| Port | State | Service |
|------|-------|---------|
| 22 | closed | ssh |
| 8000 | open | Werkzeug httpd 3.1.3 (Python 3.11.10) = the evaluation portal |
| 8888 | open | Tornado httpd = Jupyter |

### Step 3. Check what the Pwnbox can do

```bash
python3 -c "import sklearn,nltk,pandas,joblib,sys;print(sklearn.__version__,nltk.__version__,sys.version.split()[0])"
curl -s -o /dev/null -w "uci:%{http_code}\n" https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip
curl -s -o /dev/null -w "jup:%{http_code}\n" http://<VM-IP>:8888/api/status
```

Result: `ModuleNotFoundError: No module named 'sklearn'` (Pwnbox has no ML libraries), `uci:200` (Pwnbox has internet), `jup:200` (Jupyter answers without a login).

### Step 4. Look at Jupyter from the outside

```bash
J=http://<VM-IP>:8888
curl -s $J/api/contents | python3 -c "import sys,json;d=json.load(sys.stdin);print([c['name'] for c in d['content']])"
curl -s -o /dev/null -w "term:%{http_code}\n" $J/api/terminals
curl -s $J/api/kernelspecs | head -c 150
pip --version; python3 --version
```

Result: one folder `['data']`, terminals API answers 200, and the Jupyter kernel runs `/home/jupyter/miniconda3/envs/ai/bin/python`. That path is how I call the right Python later.

### Step 5. Make a small virtualenv on the Pwnbox

I needed a websocket client to talk to Jupyter's terminal. Pwnbox's system Python is "externally managed", so a virtualenv is the clean way.

```bash
python3 -m venv ~/v && ~/v/bin/pip -q install websocket-client requests && echo PIPDONE
```

### Step 6. Write the helper that runs commands on the target

The helper uploads files to Jupyter and runs a command in a Jupyter terminal. The final version is `run_on_target.py` in this folder (I typed a shorter, comment-free copy as `~/t.py`).

It took three versions:

1. **Version 1** called `POST /api/terminals` directly and crashed with `KeyError: 'name'`.
2. To see why:
   ```bash
   curl -s -i -X POST http://<VM-IP>:8888/api/terminals | head -c 600
   ```
   The reply was a tiny 65-byte error plus a `Set-Cookie` header. Jupyter wants an **XSRF token** on any write (POST/PUT): do a GET first, read the `_xsrf` cookie, send it back in an `X-XSRFToken` header.
3. **Version 2** added the XSRF handling, which made terminals work.
4. **Version 3** added uploading files through the contents API (`PUT /api/contents/<name>`, base64) so I could send the script and dataset from the Pwnbox.

Test of version 2 (it ran this on the target and printed the result):

```bash
~/v/bin/python ~/t.py 'cd; pwd; /home/jupyter/miniconda3/envs/ai/bin/python -c "import sklearn,nltk,pandas;print(sklearn.__version__,nltk.__version__,pandas.__version__)"; curl -sI -m 8 https://archive.ics.uci.edu | head -1; echo ENDCHK' 20
```

Result: `1.5.2 3.9.1 2.2.3`, working directory `/home/jupyter`, and **no output from curl**, meaning the target has no internet.

### Step 7. Get the dataset onto the Pwnbox

The lab pages download the SMS Spam Collection from UCI. The target cannot, so I downloaded it on the Pwnbox (which can):

```bash
cd ~ && curl -sL -o s.zip "https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip" && unzip -o -q s.zip SMSSpamCollection && wc -l SMSSpamCollection
```

Result: `5574 SMSSpamCollection`.

(Later I found the target already had its own copy at `/ai/data/sms_spam_collection/SMSSpamCollection`, so this upload was not actually needed. The notebook now checks for that path first.)

### Step 8. Write the training script on the Pwnbox

Typed as a heredoc, so the file contents go straight into `~/job.py`:

```bash
cat > ~/job.py <<'EOF'
... contents of train_and_upload.py ...
EOF
```

The quotes around `'EOF'` stop the shell from expanding `$` and backslashes inside the script. The script is `train_and_upload.py` in this folder.

### Step 9. First run: failed (wrong directory)

```bash
~/v/bin/python ~/t.py 'cd; clear; /home/jupyter/miniconda3/envs/ai/bin/python job.py 2>&1 | tail -25; echo JOBDONE' 120 ~/job.py ~/SMSSpamCollection
```

Result: `can't open file '/home/jupyter/job.py'`. The upload worked, but the terminal's home (`/home/jupyter`) is not Jupyter's root directory, which is where uploads go.

### Step 10. Find where the files went

```bash
~/v/bin/python ~/t.py 'clear; find / -name job.py -o -name SMSSpamCollection 2>/dev/null | head; echo FINDDONE' 25
```

Result:

```
/ai/SMSSpamCollection
/ai/job.py
/ai/data/sms_spam_collection/SMSSpamCollection
```

Jupyter's root is **`/ai`**.

### Step 11. Final run

```bash
~/v/bin/python ~/t.py 'cd /ai; clear; /home/jupyter/miniconda3/envs/ai/bin/python job.py 2>&1 | tail -20; echo JOBDONE' 90
```

This takes about a minute because grid search trains 8 alpha values x 5 folds on unigram+bigram features. The output appears only at the end because of `| tail`.

Result:

```
(5572, 2)
Best model parameters: {'classifier__alpha': 0.2}
Best cross-validated F1: 0.9388
Model saved to spam_detection_model.joblib
{ "accuracy": 0.913..., "flag": "HTB{...}" }
```

The `[nltk_data] ... Temporary failure in name resolution` lines are harmless: the script tries to download nltk data, cannot (no internet), and uses the data already installed on the target.

### Step 12. Submit

Copy the flag into the Question 1 box on the lab page and press Submit.

## 4. Things that went wrong (so I recognize them next time)

| Problem | Cause | Fix |
|---------|-------|-----|
| `KeyError: 'name'` creating a Jupyter terminal | Missing XSRF token on a POST | GET `/tree` first, send the `_xsrf` cookie value as `X-XSRFToken` |
| `can't open file '/home/jupyter/job.py'` | Terminal starts in `/home/jupyter`, uploads land in Jupyter root `/ai` | `cd /ai` first |
| `No module named 'sklearn'` on the Pwnbox | Only the target has the ML environment | Run the training on the target |
| Target cannot reach UCI or nltk servers | Target has no internet | Use the data already on the target, or upload it |
| Typed text went nowhere, or the page scrolled | The Pwnbox view is embedded in the page; it must be clicked to take keyboard focus, and the page layout shifts as output changes | Click inside the terminal before every typing action |
| Every typed character got an `^[` prefix and menus popped open | A modifier key (Alt) stuck in the remote desktop session | Reload the Academy page; the Pwnbox and target keep running and the display reconnects with clean keyboard state. Do not press **Reset** or **Terminate** |

## 5. What I learned

- **Why the model is a `Pipeline`:** the portal calls one object that vectorizes and classifies. Saving only the classifier would not work.
- **Why the preprocessing must match:** the vectorizer's vocabulary comes from the preprocessed training text, so the portal has to preprocess its test messages the same way.
- **Why train on the target:** a pickled scikit-learn model can fail or warn when loaded by a different scikit-learn version. Training with the same environment the portal uses avoids that.
- **Jupyter without a password is still a real remote shell:** anyone who can reach port 8888 can open a terminal. This is fine for a lab, and a classic finding in a real assessment.
- **Alpha** is Naive Bayes smoothing (how much a word never seen in spam is still allowed to count). Grid search found 0.2 best for F1.
- **F1 instead of accuracy:** spam is about 13% of the data, so accuracy alone can look good while missing spam. F1 balances precision and recall.

## 6. Faster way next time

Skip the helper entirely: in the Pwnbox, open Firefox, go to `http://<VM-IP>:8888`, open `spam-detection-lab.ipynb` (upload it from this folder with Jupyter's Upload button), and run all cells. The notebook reads the dataset already on the target and uploads to `localhost:8000` from there. I used the terminal route because typing into the Pwnbox desktop is easier in a terminal than in notebook cells.

## 7. Command cheat sheet (copy-paste order)

```bash
# 1. discover services
nmap -Pn -sV -p 22,8000,8888 <VM-IP>

# 2. one-time Pwnbox setup
python3 -m venv ~/v && ~/v/bin/pip -q install websocket-client requests

# 3. run the training script on the target (files upload to /ai)
~/v/bin/python run_on_target.py \
  'cd /ai; /home/jupyter/miniconda3/envs/ai/bin/python train_and_upload.py 2>&1 | tail -20' \
  90 train_and_upload.py
```

Remember to edit `HOST` in `run_on_target.py` to the new target IP first.
