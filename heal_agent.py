import subprocess
import json
import requests
import re
import os

# Configuration
MISTRAL_API_URL = "http://localhost:11434/api/generate"  # Local Ollama Mistral endpoint
MODEL_NAME = "mistral"
PROJECT_DIR = r"C:\Users\rober\ai_workspace\builds"
SRC_DIR = os.path.join(PROJECT_DIR, "src")

SYSTEM_PROMPT = """
You are an expert React / Three.js / WebGL SRE Agent specializing in self-healing code bases.
Analyze the provided stack trace and file source code. 
Return ONLY the fully corrected raw code file content without markdown code blocks, explanations, or prose.
"""

def query_mistral(prompt):
    payload = {
        "model": MODEL_NAME,
        "prompt": f"{SYSTEM_PROMPT}\n\n{prompt}",
        "stream": False
    }
    try:
        response = requests.post(MISTRAL_API_URL, json=payload)
        return response.json().get("response", "")
    except Exception as e:
        print(f"[Self-Healing Agent] Failed to connect to Mistral API: {e}")
        return None

def extract_target_file(error_log):
    # Regex to extract problematic file paths from Vite error logs
    match = re.search(r"src[/\\/\\]([A-Za-z0-9_]+\.(?:jsx?|tsx?))", error_log)
    if match:
        return os.path.join(SRC_DIR, match.group(1))
    return None

def heal_codebase(error_log):
    print("\n⚡ [Self-Healing Engine] Error detected in Vite dev server! Triggering Mistral...")
    
    target_file = extract_target_file(error_log)
    if not target_file or not os.path.exists(target_file):
        print("⚠️ Could not isolate target file from stack trace automatically.")
        return

    print(f"🔍 Inspecting problematic file: {target_file}")
    with open(target_file, "r", encoding="utf-8") as f:
        file_code = f.read()

    prompt = f"""
ERROR STACK TRACE:
{error_log}

FILE CONTENT ({os.path.basename(target_file)}):
{file_code}

Task: Fix the bug causing the import or runtime error and return the full updated file.
"""

    print("🤖 Prompting Mistral for self-healing patch...")
    corrected_code = query_mistral(prompt)

    if corrected_code:
        # Strip codeblock markers if Mistral includes them
        clean_code = re.sub(r"^```[a-zA-Z]*\n", "", corrected_code)
        clean_code = re.sub(r"\n```$", "", clean_code).strip()

        with open(target_file, "w", encoding="utf-8") as f:
            f.write(clean_code)
        
        print(f"✅ [Self-Healing Engine] Successfully applied patch to {os.path.basename(target_file)}!")
        print("🔄 Vite will now hot-reload the fixed component.\n")

def run_vite_with_monitoring():
    print("🚀 Launching Vite with Mistral Self-Healing Agent monitoring...")
    process = subprocess.Popen(
        ["npm", "run", "dev"],
        cwd=PROJECT_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        shell=True
    )

    error_buffer = []
    is_error = False

    for line in iter(process.stdout.readline, ""):
        print(line, end="")
        
        # Detect Vite error patterns
        if "Pre-transform error" in line or "Failed to resolve import" in line or "Error:" in line or "Plugin: vite:" in line:
            is_error = True
            error_buffer.append(line)
        elif is_error:
            error_buffer.append(line)
            if len(error_buffer) > 15 or "Click outside, press Esc" in line:
                full_error = "".join(error_buffer)
                heal_codebase(full_error)
                error_buffer = []
                is_error = False

if __name__ == "__main__":
    run_vite_with_monitoring()
