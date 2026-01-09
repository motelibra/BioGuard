from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
from sklearn.ensemble import IsolationForest
import numpy as np
import datetime

app = FastAPI(title="BioGuard Risk Engine")

# --- Data Models ---
class BehaviorMetrics(BaseModel):
    dwell_times: List[float]   # ms key is held
    flight_times: List[float]  # ms between keys
    tilt_angles: List[float]   # Z-axis accelerometer data

class RiskRequest(BaseModel):
    user_id: str
    data: BehaviorMetrics

# --- In-Memory Model Store ---
# In production, you would save/load these from your PostgreSQL 'model_blob'
user_models = {}

@app.get("/")
def home():
    return {"status": "BioGuard Online", "version": "1.0.0"}

@app.post("/train/{user_id}")
async def train_user_profile(user_id: str, payload: BehaviorMetrics):
    """
    Initializes or updates the 'Behavioral DNA' for a user.
    """
    # Convert lists to a 2D NumPy array for Scikit-Learn
    X = np.column_stack((payload.dwell_times, payload.flight_times, payload.tilt_angles))
    
    # Isolation Forest: 0.1 contamination means we expect 10% 'noise' in training
    model = IsolationForest(n_estimators=100, contamination=0.1, random_state=42)
    model.fit(X)
    
    user_models[user_id] = model
    return {"message": f"Profile for {user_id} trained successfully."}

@app.post("/verify")
async def verify_risk(request: RiskRequest):
    """
    Calculates a risk score (0-100) based on current behavior vs stored profile.
    """
    if request.user_id not in user_models:
        raise HTTPException(status_code=404, detail="User profile not found. Please train first.")

    model = user_models[request.user_id]
    
    # Prepare live data
    X_live = np.column_stack((
        request.data.dwell_times, 
        request.data.flight_times, 
        request.data.tilt_angles
    ))

    # Calculate anomaly scores (-1 is anomaly, 1 is normal)
    predictions = model.predict(X_live)
    
    # Calculate Risk Score: Percentage of 'anomalous' points in the batch
    anomaly_count = np.count_nonzero(predictions == -1)
    risk_percentage = (anomaly_count / len(predictions)) * 100

    return {
        "user_id": request.user_id,
        "risk_score": round(risk_percentage, 2),
        "timestamp": datetime.datetime.now().isoformat(),
        "action": "STEP_UP" if risk_percentage > 75 else "ALLOW"
    }