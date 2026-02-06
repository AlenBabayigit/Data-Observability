from fastapi import FastAPI, HTTPException
from data_observability import DataObservabilityMonitor
import uvicorn
import os

app = FastAPI(
    title="Data Observability API",
    version="1.0.0"
)

# Get the absolute path to the data directory
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")


@app.get("/observability")
async def hello_message():
    return {
            "status": "200 OK",
            "user": "Alen Babayigit",
            "advisor": "Prof. Dr. Murat Osman Unalir",
            "company": "Ege University Computer Engineering Department",
            "thesis-name": "Implementing an Open-Source Architecture for Data & AI Observability"
        }


@app.get("/observability/{dataset}")
async def check_observability(dataset: str):
    try:
        if dataset not in ["employee", "corrupt_employee"]:
            raise HTTPException(status_code=400, detail="Invalid dataset name")
        
        data_path = os.path.join(DATA_DIR, f"{dataset}.csv")
        if not os.path.exists(data_path):
            raise HTTPException(status_code=404, detail=f"Dataset file not found: {data_path}")
        
        monitor = DataObservabilityMonitor(data_path)
        results = monitor.run_all_checks()
        return {"status": "OK",
                "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@app.get("/observability/{dataset}/schema")
async def check_schema(dataset: str):
    try:
        if dataset not in ["employee", "corrupt_employee"]:
            raise HTTPException(status_code=400, detail="Invalid dataset name")
        
        monitor = DataObservabilityMonitor(f"../data/{dataset}.csv")
        return monitor.check_schema()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/observability/{dataset}/freshness")
async def check_freshness(dataset: str):
    try:
        if dataset not in ["employee", "corrupt_employee"]:
            raise HTTPException(status_code=400, detail="Invalid dataset name")
        
        monitor = DataObservabilityMonitor(f"../data/{dataset}.csv")
        return monitor.check_freshness()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/observability/{dataset}/volume")
async def check_volume(dataset: str):
    try:
        if dataset not in ["employee", "corrupt_employee"]:
            raise HTTPException(status_code=400, detail="Invalid dataset name")
        
        monitor = DataObservabilityMonitor(f"../data/{dataset}.csv")
        return monitor.check_volume()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/observability/{dataset}/distribution")
async def check_distribution(dataset: str):
    try:
        if dataset not in ["employee", "corrupt_employee"]:
            raise HTTPException(status_code=400, detail="Invalid dataset name")
        
        monitor = DataObservabilityMonitor(f"../data/{dataset}.csv")
        return monitor.check_distribution()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/observability/{dataset}/lineage")
async def check_lineage(dataset: str):
    try:
        if dataset not in ["employee", "corrupt_employee"]:
            raise HTTPException(status_code=400, detail="Invalid dataset name")
        
        monitor = DataObservabilityMonitor(f"../data/{dataset}.csv")
        return monitor.check_lineage()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
