# Walkthrough: Skills Assessment (IMDB sentiment)

Replace the IP with your own spawn's IP.

## 1. Read the task
The Skills Assessment page says: train a model that predicts whether an IMDB review is positive (1) or negative (0), save it as `skills_assessment.joblib` and upload it to `http://localhost:5000/api/upload` on the Playground VM. The dataset is behind the question's Download File button.

## 2. Look at the data
The zip (`skills_assessment_data.zip`, 24,479,290 bytes) holds `train.json` and `test.json`: 25,000 reviews each, `{"text": ..., "label": 0|1}`, 12,500 of each label. I downloaded it on my laptop, unzipped it and tried models locally first:

| Model | Test accuracy |
|---|---|
| Naive Bayes, 5,000 words | 0.833 |
| TF-IDF (20,000) + logistic regression | 0.884 |

## 3. Check the VM
```bash
~/v/bin/python ~/t.py 'clear; find / -maxdepth 5 \( -iname "*imdb*" -o -iname "skills_assess*" \) 2>/dev/null | head -5; ls /ai /ai/data; curl -s -o /dev/null -w "p5000:%{http_code}\n" http://localhost:5000/; /home/jupyter/miniconda3/envs/ai/bin/python -c "import sklearn,joblib;print(sklearn.__version__,joblib.__version__)"; echo CHKDONE' 30
```
Result: no IMDB data on the VM, portal answers `200` on 5000, scikit-learn 1.5.2.

## 4. Get the dataset onto the VM
The VM has no internet, so the file goes laptop or internet -> Pwnbox -> VM:
```bash
cd ~ && wget -q -O skills_assessment_data.zip https://cdn.services-k8s.prod.aws.htb.systems/content/modules/292/skills_assessment_data.zip
ls -la skills_assessment_data.zip      # 24479290 bytes, same as the browser download
```
(Same HTB content host the earlier datasets in this module came from.)

## 5. Write the script and run it on the VM
Typed `train_and_upload.py` into the Pwnbox as `~/sa.py` with a heredoc, then uploaded the zip and script to Jupyter's root (`/ai`) and ran it:
```bash
~/v/bin/python ~/t.py 'cd /ai; clear; /home/jupyter/miniconda3/envs/ai/bin/python sa.py 2>&1 | tail -15' 150 ~/skills_assessment_data.zip ~/sa.py
```
The script unzips, trains, prints the accuracy, saves the model, uploads it and prints the portal's answer.

## 6. Output
```
train: 25000 test: 25000
local test accuracy: 0.8329
saved skills_assessment.joblib
{ "accuracy": 1.0, "flag": "HTB{...}" }
JOBDONE
```
Copy the flag into Question 1. In leetspeak flags `l` is a real letter and `1` is a digit, so zoom in before copying.

## Troubleshooting
| Problem | Fix |
|---|---|
| Dataset not on the VM | Download on the Pwnbox (it has internet) and upload with `t.py` |
| Model fails to load in the portal | Train on the VM (same scikit-learn 1.5.2) and keep the vectorizer inside the pipeline |
| Typing goes nowhere in the Pwnbox | Click into the terminal first |
| Page reload loses your place | The Pwnbox and VM keep running; only the page layout moves |

## Cheat sheet
```bash
cd /ai
/home/jupyter/miniconda3/envs/ai/bin/python train_and_upload.py
```
