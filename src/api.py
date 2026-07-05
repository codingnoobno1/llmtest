from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
import gc, os, json, threading, time

from model import DistilBertRunner

app = FastAPI(title="ML Model Playground")

# All available models
MODEL_REGISTRY = {
    "sentiment-analysis": {
        "name": "Sentiment Analysis",
        "description": "DistilBERT SST-2 — positive/negative classification",
        "hf_id": "distilbert-base-uncased-finetuned-sst-2-english",
        "size": "260 MB",
        "category": "nlp",
    },
    "fill-mask": {
        "name": "Fill Mask",
        "description": "DistilBERT Base — predict masked tokens",
        "hf_id": "distilbert-base-uncased",
        "size": "260 MB",
        "category": "nlp",
    },
    "code-generation": {
        "name": "TinyStarCoder-Py",
        "description": "Python-trained code completion, smallest",
        "hf_id": "bigcode/tiny_starcoder_py",
        "size": "164 MB",
        "category": "code",
    },
    "code-generation-codegen": {
        "name": "CodeGen-350M",
        "description": "Salesforce CodeGen mono — solid Python completions",
        "hf_id": "Salesforce/codegen-350M-mono",
        "size": "700 MB",
        "category": "code",
    },
    "code-generation-qwen": {
        "name": "Qwen2.5-Coder-0.5B",
        "description": "Alibaba Qwen — strong small code model",
        "hf_id": "Qwen/Qwen2.5-Coder-0.5B",
        "size": "1 GB",
        "category": "code",
    },
    "code-generation-phi": {
        "name": "Phi-1.5",
        "description": "Microsoft Phi-1.5 — best quality under 3B",
        "hf_id": "microsoft/phi-1_5",
        "size": "2.8 GB",
        "category": "code",
    },
    "code-generation-deepseek": {
        "name": "DeepSeek-Coder-1.3B",
        "description": "DeepSeek Coder — excellent FastAPI & REST generation",
        "hf_id": "deepseek-ai/deepseek-coder-1.3b-base",
        "size": "2.6 GB",
        "category": "code",
    },
    "code-generation-starcoder2": {
        "name": "StarCoder2-3B",
        "description": "BigCode StarCoder2 — state-of-the-art open code model",
        "hf_id": "bigcode/starcoder2-3b",
        "size": "6 GB",
        "category": "code",
    },
}

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
MODELS_DIR = os.path.join(BASE_DIR, "models")

# One loaded model at a time
current_task: str | None = None
current_runner: DistilBertRunner | None = None

# Download state: task -> {status, progress, error}
download_state: dict = {}


def is_downloaded(task: str) -> bool:
    path = os.path.join(MODELS_DIR, task)
    return os.path.exists(path) and any(
        f.endswith((".safetensors", ".bin", ".pt"))
        for f in os.listdir(path)
    ) if os.path.exists(path) else False


def do_download(task: str):
    download_state[task] = {"status": "downloading", "progress": 0, "error": None}
    try:
        from huggingface_hub import snapshot_download
        from model import MODEL_MAP
        import shutil

        model_name, _ = MODEL_MAP[task]
        local_dir = os.path.join(MODELS_DIR, task)

        print(f"[DOWNLOAD] Downloading '{model_name}' -> {local_dir}...")
        try:
            snapshot_download(
                repo_id=model_name,
                local_dir=local_dir,
                ignore_patterns=["*.msgpack", "*.h5", "flax_model*", "tf_model*", "rust_model*"],
            )
            print(f"[DOWNLOAD] '{task}' complete.")
            download_state[task] = {"status": "done", "progress": 100, "error": None}
        except Exception as e:
            shutil.rmtree(local_dir, ignore_errors=True)
            raise e
    except Exception as e:
        print(f"[DOWNLOAD ERROR] {task}: {e}")
        download_state[task] = {"status": "error", "progress": 0, "error": str(e)}


class LoadRequest(BaseModel):
    task: str

class DownloadRequest(BaseModel):
    task: str

class PromptRequest(BaseModel):
    prompt: str


@app.get("/api/models")
async def list_models():
    result = {}
    for task, info in MODEL_REGISTRY.items():
        result[task] = {
            **info,
            "downloaded": is_downloaded(task),
            "download_state": download_state.get(task, None),
        }
    return result


@app.get("/api/status")
async def status():
    return {"loaded": current_task}


@app.post("/api/download")
async def download_model(request: DownloadRequest):
    task = request.task
    if task not in MODEL_REGISTRY:
        raise HTTPException(status_code=400, detail="Unknown model.")
    if is_downloaded(task):
        return {"status": "already_downloaded"}
    if download_state.get(task, {}).get("status") == "downloading":
        return {"status": "already_downloading"}

    thread = threading.Thread(target=do_download, args=(task,), daemon=True)
    thread.start()
    return {"status": "started"}


@app.get("/api/download/status/{task}")
async def download_status(task: str):
    if task not in MODEL_REGISTRY:
        raise HTTPException(status_code=400, detail="Unknown model.")
    return {
        "downloaded": is_downloaded(task),
        "state": download_state.get(task, None),
    }


@app.post("/api/load")
async def load_model(request: LoadRequest):
    global current_task, current_runner

    if request.task not in MODEL_REGISTRY:
        raise HTTPException(status_code=400, detail="Unknown task.")
    if not is_downloaded(request.task):
        raise HTTPException(status_code=400, detail="Model not downloaded yet.")
    if current_task == request.task:
        return {"status": "already_loaded", "task": current_task}

    if current_runner is not None:
        del current_runner
        current_runner = None
        current_task = None
        gc.collect()

    try:
        current_runner = DistilBertRunner(task=request.task)
        current_task = request.task
        return {"status": "loaded", "task": current_task}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/predict")
async def predict(request: PromptRequest):
    if current_runner is None:
        raise HTTPException(status_code=400, detail="No model loaded.")
    try:
        results = current_runner.run_prompt(request.prompt)
        return {"results": results}
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
async def read_index():
    return FileResponse(os.path.join(static_dir, "index.html"))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="127.0.0.1", port=8000, reload=True)
