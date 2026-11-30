"""
ML Congestion Forecasting Module
----------------------------------
Predicts a congestion index (0 = free flow, 1 = at capacity, >1 = over
capacity) for a road segment given: hour of day, day type (weekday/
weekend), and tourist-season flag.

IMPORTANT / HONESTY NOTE FOR REPORT:
This model is trained on a SYNTHETIC dataset generated using known
traffic engineering patterns (AM/PM peaks, weekend flattening, tourist
season multiplier for Char Dham Yatra months). It is a placeholder for
real historical data, which would come from Dehradun Smart City Ltd's
ITMS/CCTV system once institutional access is granted. The model
architecture (RandomForestRegressor) is production-realistic and would
be retrained on real data without any pipeline changes.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score


def generate_synthetic_dataset(n_days=180, seed=42):
    rng = np.random.default_rng(seed)
    rows = []
    for day in range(n_days):
        day_of_week = day % 7
        is_weekend = day_of_week in (5, 6)
        # Tourist season roughly April-June & Oct-Nov (Char Dham Yatra / autumn tourism)
        month = (day // 30) % 12
        tourist_season = month in (3, 4, 5, 9, 10)

        for hour in range(24):
            base = 0.35
            # AM peak 8-10, PM peak 17-20
            if 8 <= hour <= 10:
                base += 0.45
            elif 17 <= hour <= 20:
                base += 0.55
            elif 11 <= hour <= 16:
                base += 0.15

            if is_weekend:
                base *= 0.8

            if tourist_season:
                base *= 1.25

            noise = rng.normal(0, 0.06)
            congestion_index = max(0.05, base + noise)

            rows.append({
                "hour": hour,
                "day_of_week": day_of_week,
                "is_weekend": int(is_weekend),
                "tourist_season": int(tourist_season),
                "congestion_index": round(congestion_index, 3),
            })
    return pd.DataFrame(rows)


def train_model(df):
    X = df[["hour", "day_of_week", "is_weekend", "tourist_season"]]
    y = df["congestion_index"]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    model = RandomForestRegressor(n_estimators=200, max_depth=8, random_state=42)
    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    mae = mean_absolute_error(y_test, preds)
    r2 = r2_score(y_test, preds)
    return model, mae, r2


def predict_congestion(model, hour, day_of_week, tourist_season):
    is_weekend = int(day_of_week in (5, 6))
    X = pd.DataFrame([{
        "hour": hour, "day_of_week": day_of_week,
        "is_weekend": is_weekend, "tourist_season": int(tourist_season),
    }])
    return float(model.predict(X)[0])


if __name__ == "__main__":
    print("=" * 90)
    print("ML CONGESTION FORECASTING -- training on synthetic historical dataset")
    print("=" * 90)

    df = generate_synthetic_dataset()
    print(f"Generated {len(df)} hourly records across {df['hour'].nunique()} hours x "
          f"{df.shape[0]//24} days")

    model, mae, r2 = train_model(df)
    print(f"\nModel: RandomForestRegressor (200 trees, max_depth=8)")
    print(f"Test MAE : {mae:.4f}  (avg error in congestion index, 0-1+ scale)")
    print(f"Test R^2 : {r2:.4f}")

    print("\n--- Sample predictions ---")
    scenarios = [
        (9, 1, False, "Weekday morning peak, off-season"),
        (9, 1, True,  "Weekday morning peak, TOURIST SEASON"),
        (19, 5, False, "Weekend evening, off-season"),
        (14, 2, False, "Weekday midday, off-season"),
    ]
    for hour, dow, tourist, label in scenarios:
        pred = predict_congestion(model, hour, dow, tourist)
        level = "LOW" if pred < 0.5 else "MODERATE" if pred < 0.8 else "HIGH" if pred < 1.0 else "SEVERE"
        print(f"  {label:42s} -> predicted congestion index = {pred:.3f}  [{level}]")
