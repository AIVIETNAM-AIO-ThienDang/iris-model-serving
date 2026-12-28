# Iris Classification API

This FastAPI service predicts the species of an iris flower from four measurements. A scikit-learn logistic regression model classifies each sample as `setosa`, `versicolor`, or `virginica`. The API returns the predicted class, the probability of each species, and inference time.

The project demonstrates how to package a model with Docker, check service readiness, and log predictions.

## Quick start with Docker

Start Docker Engine and open a terminal in the directory containing `Dockerfile` and `main.py`. Make sure port 8004 is available.

```bash
docker build -t iris-api:1.0 .
docker run -d --name iris-container -p 127.0.0.1:8004:8004 -v iris-logs:/app/logs iris-api:1.0
docker ps
```

During the image build, Docker runs `train_model.py` to generate `model.pkl` and `model_meta.json`. FastAPI loads the model into memory at startup and reuses it across requests.

Open the [readiness endpoint](http://localhost:8004/ready). Once it returns `"status": "ready"`, open [Swagger UI](http://localhost:8004/docs).

## Make a prediction

In Swagger UI, select **POST /predict → Try it out**. Leave `min_confidence` at its default value of `0`, paste the JSON below into **Request body**, and select **Execute**. Each measurement must be greater than 0 and at most 20 cm.

```json
{
  "sepal_length": 5.1,
  "sepal_width": 3.5,
  "petal_length": 1.4,
  "petal_width": 0.2
}
```

### Example response (HTTP 200)

```json
{
  "model": "iris-logreg",
  "predicted_label": "setosa",
  "predicted_class": 0,
  "confidence": 0.9816,
  "inference_time_ms": 1.2536,
  "probabilities": [
    {"label": "setosa", "probability": 0.9816},
    {"label": "versicolor", "probability": 0.0184},
    {"label": "virginica", "probability": 0.0}
  ]
}
```

- `confidence` is the highest class probability for this sample.
- `inference_time_ms` measures the time spent in `IrisModel.predict()` using `time.perf_counter()`. It excludes network latency and HTTP processing. Actual timings vary.
- `min_confidence` is a query parameter between 0 and 1. To test the threshold, send the same sample to `POST /predict?min_confidence=1`. If the highest probability is below 1, the API returns `LOW_CONFIDENCE`.

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Check whether the API responds |
| GET | `/ready` | Check whether the model and class labels are loaded |
| POST | `/predict` | Predict the species of one flower |
| GET | `/models/{model_id}` | View the algorithm, dataset, and classes for a model such as [iris-logreg](http://localhost:8004/models/iris-logreg) |
| GET | `/debug/boom` | Trigger a 500 error to test exception handling during development |

### Error responses

| HTTP status | Error code | Cause |
|---|---|---|
| 400 | `LOW_CONFIDENCE` | The highest class probability is below the requested threshold |
| 404 | `MODEL_NOT_FOUND` | The model ID is unknown |
| 422 | `VALIDATION_ERROR` | The request body or query parameter is invalid |
| 500 | `INTERNAL_ERROR` | An unexpected error occurred while processing the request |

If the API is running but the model or class labels are unavailable, `/ready` returns HTTP 503 with `"status": "not_ready"`. If model loading fails during startup, the application may exit before it can accept requests.

## Monitor and manage the container

Docker periodically checks `/ready`. Run `docker ps` to check container health and use the following command to follow the logs.

```bash
docker logs -f iris-container
```

Press **Ctrl + C** to stop following the logs. The container keeps running. Each successful prediction logs the predicted label, confidence, and inference time. Predictions below the threshold generate a `WARNING`. The `iris-logs` volume preserves the log file at `/app/logs/app.log` across container replacements.

| Task | Command |
|---|---|
| Stop the container | `docker stop iris-container` |
| Start the existing container | `docker start iris-container` |
| Read the log file while the container is running | `docker exec iris-container cat /app/logs/app.log` |

## Run locally with Python

Use Python 3.11. If the Docker container is using port 8004, stop it first. Open PowerShell in the directory containing `main.py` and run the following commands on Windows.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python train_model.py
python main.py
```

On Linux or macOS, create the environment with `python3 -m venv .venv`, activate it with `source .venv/bin/activate`, then run the last three commands above. After the first training run, start the API with `python main.py` to reuse the saved model and metadata.

## Project structure

| Component | Responsibility |
|---|---|
| `train_model.py` | Trains logistic regression on the Iris dataset and saves the model and metadata |
| `main.py` | Initializes FastAPI, manages the model lifecycle, and handles exceptions |
| `routers/prediction.py` | Routes requests and sets HTTP status codes |
| `schemas/prediction.py` | Validates inputs and defines response schemas with Pydantic |
| `services/prediction_service.py` | Measures inference time, applies the confidence threshold, and logs predictions |
| `services/errors.py` | Defines application-specific exceptions |
| `models/iris_model.py` | Loads the model, runs inference, and releases resources |
| `core/logger.py` | Configures console logging and log file rotation |
