# ⚡ DoonPulse AI — Dehradun "What-If" Traffic & Commute Simulator

An interactive **Digital Twin & Generative AI Decision Support System** built for **Dehradun's urban road network**.

Unlike Google Maps (which only shows live traffic *right now*), **DoonPulse AI** lets commuters and city planners test **future "What-If" scenarios**—such as landslides, road closures, monsoon rain, and tourist rushes—before they happen, automatically discovering alternative **main corridors and inner gali shortcuts**.

---

## ✨ Key Features

* **🎛️ Interactive "What-If" Scenario Studio:** 1-click presets (`Normal Day`, `Tourist Rush`, `UPES Landslide`, `Rajpur Closed`) and a live **Traffic Volume Slider** (`0.8x` to `1.6x`).
* **🛣️ Main Roads + Inner Galis:** Models **17 Dehradun junctions & 26 real curved road corridors**, including local inner **galis & shortcuts** (`Paltan Bazaar Gali`, `Garhi Cantt Gali`, `Survey Chowk`, `GMS Road`, `Canal Road`).
* **🗺️ Real Turn-by-Turn Street Geometry:** Uses cached OSRM road curves on an interactive **Leaflet.js** glassmorphic map with animated route flow.
* **🤖 Natural Language AI Advisor:** Ask questions in plain English (e.g., *"Best gali shortcut from Clock Tower to ISBT"* or *"Heavy rain near UPES"*) and watch the map update automatically.
* **🚫 Click-to-Block Roads:** Click any road segment directly on the map to block or reopen it and see instant detour routing + delay comparison.

---

## 🛠️ Tech Stack

* **Frontend:** HTML5, CSS3 (Glassmorphism), Vanilla JavaScript, Leaflet.js, OSRM Road Geometries
* **Backend:** Python, Flask, Gunicorn
* **Graph & Traffic Physics:** NetworkX, Dijkstra's Shortest Path, Bureau of Public Roads (BPR) Delay Equation
* **Machine Learning:** Scikit-Learn (`RandomForestRegressor` for hourly congestion forecasting)
* **GenAI / NLP:** Gemini / Claude API (optional) + Autonomous Local Scenario Parser & Dehradun Precedent Knowledge Base

---

## 🚀 Run Locally

```bash
git clone https://github.com/Rudraksh-2005/DoonPulse-AI.git
cd DoonPulse-AI
pip install -r requirements.txt
python backend/app.py
```

Open **[http://localhost:5000](http://localhost:5000)** in your browser.

---

## ☁️ One-Click Cloud Deployment (Render / Railway)

This repository is pre-configured with `requirements.txt`, `Procfile`, and `render.yaml`:

1. Push this repo to GitHub (`https://github.com/Rudraksh-2005/DoonPulse-AI`).
2. On **[Render.com](https://render.com)**: Click **New ➔ Blueprint** (or **Web Service**), connect `Rudraksh-2005/DoonPulse-AI`, and deploy—it automatically runs:
   ```bash
   gunicorn backend.app:app --bind 0.0.0.0:$PORT --workers 2 --timeout 120
   ```
3. *(Optional)* Add `GEMINI_API_KEY` or `ANTHROPIC_API_KEY` in Environment Variables if you want live cloud LLM responses; otherwise the built-in Autonomous Local Engine works 100% out of the box.
