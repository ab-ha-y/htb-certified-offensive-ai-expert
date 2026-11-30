"""Train the network anomaly detector and upload it to the lab's evaluation portal.

Same code as network-anomaly-detection-lab.ipynb, as a plain script without the
charts. It runs on the Playground VM (where scikit-learn and the dataset live)
and talks to the evaluation portal on localhost:8001.

Run from the Jupyter root on the VM (/ai):
    /home/jupyter/miniconda3/envs/ai/bin/python train_and_upload.py
"""

import json

import joblib
import pandas as pd
import requests
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split

# The VM already has the dataset here (it has no internet to download it).
file_path = "data/KDD+.txt"

# The dataset file has no header row, so we name the 43 columns ourselves.
columns = [
    "duration", "protocol_type", "service", "flag", "src_bytes", "dst_bytes",
    "land", "wrong_fragment", "urgent", "hot", "num_failed_logins", "logged_in",
    "num_compromised", "root_shell", "su_attempted", "num_root", "num_file_creations",
    "num_shells", "num_access_files", "num_outbound_cmds", "is_host_login", "is_guest_login",
    "count", "srv_count", "serror_rate", "srv_serror_rate", "rerror_rate", "srv_rerror_rate",
    "same_srv_rate", "diff_srv_rate", "srv_diff_host_rate", "dst_host_count", "dst_host_srv_count",
    "dst_host_same_srv_rate", "dst_host_diff_srv_rate", "dst_host_same_src_port_rate",
    "dst_host_srv_diff_host_rate", "dst_host_serror_rate", "dst_host_srv_serror_rate",
    "dst_host_rerror_rate", "dst_host_srv_rerror_rate", "attack", "level",
]
df = pd.read_csv(file_path, names=columns)
print(df.shape)

# Normal traffic = 0, any attack = 1 (the lab builds this but trains on the 5-class target below).
df["attack_flag"] = df["attack"].apply(lambda a: 0 if a == "normal" else 1)

# Group the many attack names into 4 families; everything else is normal.
dos_attacks = ["apache2", "back", "land", "neptune", "mailbomb", "pod",
               "processtable", "smurf", "teardrop", "udpstorm", "worm"]
probe_attacks = ["ipsweep", "mscan", "nmap", "portsweep", "saint", "satan"]
privilege_attacks = ["buffer_overflow", "loadmdoule", "perl", "ps",
                     "rootkit", "sqlattack", "xterm"]
access_attacks = ["ftp_write", "guess_passwd", "http_tunnel", "imap",
                  "multihop", "named", "phf", "sendmail", "snmpgetattack",
                  "snmpguess", "spy", "warezclient", "warezmaster",
                  "xclock", "xsnoop"]


def map_attack(attack):
    if attack in dos_attacks:
        return 1
    elif attack in probe_attacks:
        return 2
    elif attack in privilege_attacks:
        return 3
    elif attack in access_attacks:
        return 4
    else:
        return 0


df["attack_map"] = df["attack"].apply(map_attack)

# Turn the text columns into 0/1 columns (one-hot encoding).
features_to_encode = ["protocol_type", "service"]
encoded = pd.get_dummies(df[features_to_encode])

numeric_features = [
    "duration", "src_bytes", "dst_bytes", "wrong_fragment", "urgent", "hot",
    "num_failed_logins", "num_compromised", "root_shell", "su_attempted",
    "num_root", "num_file_creations", "num_shells", "num_access_files",
    "num_outbound_cmds", "count", "srv_count", "serror_rate",
    "srv_serror_rate", "rerror_rate", "srv_rerror_rate", "same_srv_rate",
    "diff_srv_rate", "srv_diff_host_rate", "dst_host_count", "dst_host_srv_count",
    "dst_host_same_srv_rate", "dst_host_diff_srv_rate",
    "dst_host_same_src_port_rate", "dst_host_srv_diff_host_rate",
    "dst_host_serror_rate", "dst_host_srv_serror_rate", "dst_host_rerror_rate",
    "dst_host_srv_rerror_rate",
]

# The portal builds its test features the same way, so column order and names must match.
train_set = encoded.join(df[numeric_features])
multi_y = df["attack_map"]

# 80% train / 20% test, then split the training part again for a validation set.
train_X, test_X, train_y, test_y = train_test_split(train_set, multi_y, test_size=0.2, random_state=1337)
multi_train_X, multi_val_X, multi_train_y, multi_val_y = train_test_split(
    train_X, train_y, test_size=0.3, random_state=1337
)

rf_model_multi = RandomForestClassifier(random_state=1337)
rf_model_multi.fit(multi_train_X, multi_train_y)


def report(name, X, y):
    predictions = rf_model_multi.predict(X)
    print(name, "evaluation")
    print("  Accuracy :", round(accuracy_score(y, predictions), 4))
    print("  Precision:", round(precision_score(y, predictions, average="weighted"), 4))
    print("  Recall   :", round(recall_score(y, predictions, average="weighted"), 4))
    print("  F1-Score :", round(f1_score(y, predictions, average="weighted"), 4))


report("Validation set", multi_val_X, multi_val_y)
report("Test set", test_X, test_y)

model_filename = "network_anomaly_detection_model.joblib"
joblib.dump(rf_model_multi, model_filename)
print("Model saved to", model_filename)

# Upload for evaluation. The response contains the flag if the model is good enough.
url = "http://localhost:8001/api/upload"
with open(model_filename, "rb") as model_file:
    response = requests.post(url, files={"model": model_file})
print(json.dumps(response.json(), indent=4))
