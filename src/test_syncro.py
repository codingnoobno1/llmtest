# -*- coding: utf-8 -*-
"""
Syncro suitability test: Qwen2.5-Coder-0.5B
Tests: FastAPI backend gen, frontend detection, React hooks, shadcn components
"""
import requests, json

API = "http://127.0.0.1:8000/api/predict"

tests = [
    # --- FASTAPI BACKEND ---
    ("FastAPI: CRUD route", """from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

class Project(BaseModel):
    name: str
    description: str

@app.post("/projects")
def create_project(project: Project):
    return"""),

    ("FastAPI: Auth middleware", """from fastapi import Depends, HTTPException, Header

def get_current_user(authorization: str = Header(...)):
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="""),

    ("FastAPI: File upload endpoint", """from fastapi import FastAPI, UploadFile, File

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    contents = await file.read()
    return"""),

    ("FastAPI: WebSocket endpoint", """from fastapi import WebSocket

@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    await websocket.accept()
    while True:
        data = await websocket.receive_text()
        await websocket.send_text("""),

    # --- FRONTEND DETECTION ---
    ("React: useState hook", """import { useState } from 'react'

export function ProjectForm() {
  const [name, setName] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async () => {
    setLoading(true)"""),

    ("React: useEffect + fetch", """import { useEffect, useState } from 'react'

export function ProjectList() {
  const [projects, setProjects] = useState([])

  useEffect(() => {
    fetch('/api/projects')
      .then(r => r.json())
      .then(data =>"""),

    ("shadcn: Button component", """import { Button } from '@/components/ui/button'
import { Card, CardHeader, CardTitle } from '@/components/ui/card'

export function ProjectCard({ project }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{project.name}</CardTitle>
      </CardHeader>
      <Button onClick={() =>"""),

    ("shadcn: Form with Input", """import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

export function CreateProjectForm({ onSubmit }) {
  return (
    <form onSubmit={onSubmit}>
      <Label htmlFor="name">Project Name</Label>
      <Input id="name" placeholder="""),

    # --- API DETECTION ---
    ("Detect API routes from component", """// Syncro: detect all API calls in this component
const fetchProjects = () => fetch('/api/projects')
const createProject = (data) => fetch('/api/projects', { method: 'POST', body: JSON.stringify(data) })
const deleteProject = (id) => fetch(`/api/projects/${id}`, { method: 'DELETE' })

// FastAPI routes needed:
// GET"""),

    ("State management: Zustand store", """import { create } from 'zustand'

interface ProjectStore {
  projects: Project[]
  loading: boolean
  fetchProjects: () => Promise<void>
}

export const useProjectStore = create<ProjectStore>((set) => ({
  projects: [],
  loading: false,
  fetchProjects: async () => {
    set({ loading: true })
    const res = await fetch('/api/projects')
    const data = await res.json()
    set({"""),
]

results = []
print("=" * 60)
print("SYNCRO SUITABILITY TEST — Qwen2.5-Coder-0.5B")
print("=" * 60)

for label, prompt in tests:
    print(f"\n[TEST] {label}")
    print(f"PROMPT (last line): ...{prompt.strip().splitlines()[-1]}")
    try:
        r = requests.post(API, json={"prompt": prompt}, timeout=60)
        data = r.json()
        if not r.ok:
            print(f"ERROR: {data.get('detail')}")
            results.append((label, "", False))
            continue

        raw = data["results"]
        if isinstance(raw, list) and raw and "generated_text" in raw[0]:
            raw = raw[0]["generated_text"]
        generated = raw[len(prompt):].strip()[:300]
        print(f"OUTPUT:\n{generated}")

        ok = bool(generated and len(generated) > 10 and generated != prompt.strip())
        results.append((label, generated, ok))
    except Exception as e:
        print(f"EXCEPTION: {e}")
        results.append((label, "", False))

print("\n" + "=" * 60)
print("SUMMARY")
print("=" * 60)
passed = sum(1 for _, _, ok in results if ok)
print(f"Passed: {passed}/{len(results)}\n")
for label, out, ok in results:
    mark = "PASS" if ok else "FAIL"
    print(f"  [{mark}] {label}")

print("\nVERDICT:")
if passed >= 8:
    print("EXCELLENT — Qwen2.5-Coder-0.5B can assist Syncro backend+frontend generation.")
elif passed >= 6:
    print("GOOD — Useful for boilerplate. Complex patterns need prompt tuning.")
elif passed >= 4:
    print("PARTIAL — Only reliable for simple completions.")
else:
    print("POOR — Not suitable for Syncro code generation.")
