"""
Batch test CodeGen-350M for FastAPI REST architecture suitability.
"""
import requests
import json

API = "http://127.0.0.1:8000/api/predict"
TASK = "code-generation-codegen"

prompts = [
    # 1. Basic FastAPI app
    'from fastapi import FastAPI\napp = FastAPI()\n\n@app.get("/")\ndef root():\n    return',

    # 2. POST endpoint with body
    'from fastapi import FastAPI\nfrom pydantic import BaseModel\n\nclass Item(BaseModel):\n    name: str\n    price: float\n\n@app.post("/items")\ndef create_item(item: Item):\n    return',

    # 3. GET with path param
    '@app.get("/users/{user_id}")\ndef get_user(user_id: int):\n    return',

    # 4. CRUD - delete
    '@app.delete("/items/{item_id}")\ndef delete_item(item_id: int):\n    return',

    # 5. DB session dependency
    'from sqlalchemy.orm import Session\nfrom fastapi import Depends\n\ndef get_db():\n    db = SessionLocal()\n    try:\n        yield db\n    finally:',

    # 6. Auth header
    'from fastapi import Header, HTTPException\n\ndef verify_token(x_token: str = Header(...)):\n    if x_token != "secret":\n        raise',

    # 7. Response model
    'from pydantic import BaseModel\n\nclass UserResponse(BaseModel):\n    id: int\n    name: str\n    email: str\n\n@app.get("/users/{id}", response_model=UserResponse)\ndef get_user(id: int):\n    return',

    # 8. List endpoint
    '@app.get("/items")\ndef list_items(skip: int = 0, limit: int = 10):\n    return',

    # 9. Error handling
    'from fastapi import HTTPException\n\n@app.get("/items/{item_id}")\ndef get_item(item_id: int):\n    item = db.get(item_id)\n    if not item:\n        raise HTTPException(status_code=404,',

    # 10. PUT update
    '@app.put("/items/{item_id}")\ndef update_item(item_id: int, item: Item):\n    return',
]

labels = [
    "1. Basic root endpoint",
    "2. POST with Pydantic body",
    "3. GET with path param",
    "4. DELETE endpoint",
    "5. DB session dependency",
    "6. Auth token header",
    "7. Response model",
    "8. List with pagination",
    "9. 404 error handling",
    "10. PUT update endpoint",
]

results = []
for label, prompt in zip(labels, prompts):
    print(f"\n{'='*60}")
    print(f"TEST {label}")
    print(f"PROMPT: {prompt[:80]}...")
    try:
        r = requests.post(API, json={"prompt": prompt, "task": TASK}, timeout=30)
        data = r.json()
        output = data.get("results", "ERROR")
        if isinstance(output, list):
            output = output[0].get("generated_text", str(output))
        # Only show the generated part (after the prompt)
        generated = output[len(prompt):].strip()
        print(f"GENERATED: {generated[:200]}")
        results.append({"test": label, "generated": generated, "ok": bool(generated and len(generated) > 5)})
    except Exception as e:
        print(f"ERROR: {e}")
        results.append({"test": label, "generated": "", "ok": False})

print(f"\n{'='*60}")
print("SUMMARY")
passed = sum(1 for r in results if r["ok"])
print(f"Usable outputs: {passed}/{len(results)}")
for r in results:
    status = "✅" if r["ok"] else "❌"
    print(f"  {status} {r['test']}")

print("\nVERDICT:")
if passed >= 8:
    print("GOOD — CodeGen-350M can assist FastAPI REST generation for Syncro.")
elif passed >= 5:
    print("PARTIAL — Useful for boilerplate but needs prompt engineering for complex patterns.")
else:
    print("POOR — Not reliable enough for Syncro FastAPI generation.")
