import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
import pandas as pd, pickle, json
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score

DATA_PATH  = "data/csv/fraud_features.csv"
MODEL_PATH = "ml/models/fraud_model.pkl"
META_PATH  = "ml/models/metrics.json"

FEATURES = ["amount_requested","avg_repayment_30d","amount_vs_avg_ratio",
    "attempts_last_1h","attempts_last_24h","days_since_last_repayment",
    "is_new_device","is_new_debit_account","hour_of_day","is_weekend","card_utilisation_pct"]

def train():
    df = pd.read_csv(DATA_PATH)
    for col in ["is_new_device","is_new_debit_account","is_weekend"]:
        df[col] = df[col].map({"true":1,"false":0,True:1,False:0,1:1,0:0}).fillna(0).astype(int)
    X, y = df[FEATURES], df["fraud_label"]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
    model = RandomForestClassifier(n_estimators=100, class_weight="balanced", random_state=42)
    model.fit(X_train, y_train)
    try:
        auc = roc_auc_score(y_test, model.predict_proba(X_test)[:,1])
    except:
        auc = 0.0
    print(f"AUC: {auc:.3f}")
    os.makedirs("ml/models", exist_ok=True)
    pickle.dump(model, open(MODEL_PATH, "wb"))
    json.dump({"auc": auc, "features": FEATURES}, open(META_PATH, "w"))
    print(f"Model saved to {MODEL_PATH}")

if __name__ == "__main__":
    train()
