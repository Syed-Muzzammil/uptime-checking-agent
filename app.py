import requests
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json

app = FastAPI()

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------
# TOOL: Website checking function
# ---------------------------------------
def check_website(url: str):
    try:
        r = requests.get(url, timeout=5)
        return {"status": r.status_code, "ok": r.ok}
    except Exception as e:
        return {"error": str(e)}

# ---------------------------------------
# MODEL INPUT FORMAT
# ---------------------------------------
class Query(BaseModel):
    message: str

# ---------------------------------------
# CALL OLLAMA
# ---------------------------------------
def call_llm(prompt: str):
    """
    Sends a prompt to Ollama and reads streamed output properly.
    """
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={"model": "llama3.2", "prompt": prompt, "stream": True},
        stream=True
    )

    full_output = ""

    for line in response.iter_lines():
        if not line:
            continue
        try:
            obj = json.loads(line.decode())
            chunk = obj.get("response", "")
            full_output += chunk
        except:
            continue

    return full_output.strip()

# ---------------------------------------
# MAIN AGENT
# ---------------------------------------
@app.post("/ask")
def ask_agent(data: Query):
    user_msg = data.message.strip()

    # Step 1 — Ask Ollama to extract a URL if present
    prompt = f"""
    You are an agent that checks website uptime.

    From the following message, extract the website URL.
    If no URL is present, reply with ONLY:
    {{"url": null}}

    If a URL is present, reply with ONLY:
    {{"url": "extracted_url_here"}}

    Message: "{user_msg}"
    """

    llm_output = call_llm(prompt)

    # Try to parse JSON from LLM
    url = None
    try:
        obj = json.loads(llm_output)
        url = obj.get("url")
    except:
        url = None

    # Step 2 — If no URL present
    if not url:
        return {"answer": "Please provide a website like: check google.com"}

    # Step 3 — Run uptime check tool
    result = check_website(url)

    # Step 4 — Summarize using LLM
    summary_prompt = f"""
    Summarize this website check result in a friendly way:

    URL: {url}
    Result: {result}

    Keep output short.
    """

    final_text = call_llm(summary_prompt)

    return {"answer": final_text}

