import os
import re
import json
import subprocess
from datetime import datetime
from typing import List, Tuple, Dict, Any
from pydantic import BaseModel, Field, ValidationError

from langchain_ollama import ChatOllama
from langchain_core.prompts import PromptTemplate

# =====================================================================
# 1. SETUP & CONFIGURATION
# =====================================================================
WORKSPACE_DIR = os.getcwd()
BUILD_DIR = os.path.join(WORKSPACE_DIR, "builds")
LOG_DIR = os.path.join(WORKSPACE_DIR, "logs")
AUDIT_LOG_FILE = os.path.join(LOG_DIR, "audit_log.json")
STATE_FILE = os.path.join(WORKSPACE_DIR, "project_state.json")

os.makedirs(BUILD_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

llm = ChatOllama(model="mistral", temperature=0)

# =====================================================================
# 2. PERSISTENT PROJECT STATE
# =====================================================================
def load_project_state() -> Dict[str, Any]:
    """Loads existing system architecture, files, and schemas across runs."""
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "project_name": "enterprise_app",
        "created_at": datetime.now().isoformat(),
        "files_built": [],
        "database_schemas": [],
        "file_summaries": {}
    }

def save_project_state(state: Dict[str, Any]):
    """Saves updated system architecture back to project_state.json."""
    state["updated_at"] = datetime.now().isoformat()
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)

# =====================================================================
# 3. CODE EXTRACTION & EXECUTION ENGINE
# =====================================================================
def extract_code_block(raw_text: str, target_lang: str = "python") -> str:
    """Strips conversational text and extracts code block matching target language."""
    pattern = rf"```(?:{target_lang})?\s*(.*?)\s*```"
    match = re.search(pattern, raw_text, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()
    
    # Generic fence fallback
    fallback = re.search(r"```\s*(.*?)\s*```", raw_text, re.DOTALL)
    if fallback:
        return fallback.group(1).strip()

    lines = raw_text.strip().split("\n")
    cleaned = [l for l in lines if not l.lower().startswith(("here is", "here's", "sure", "below is"))]
    return "\n".join(cleaned).strip()

def run_code_script(raw_llm_output: str, filename: str) -> Tuple[bool, str]:
    """Executes file creation code using appropriate runtime based on extension."""
    ext = os.path.splitext(filename)[1].lower()
    
    if ext in [".js", ".jsx", ".ts", ".tsx", ".json", ".html", ".css"]:
        # Write asset directly to sandbox directory
        target_path = os.path.join(BUILD_DIR, filename)
        os.makedirs(os.path.dirname(target_path), exist_ok=True)
        clean_code = extract_code_block(raw_llm_output, "javascript" if "js" in ext else ext.strip("."))
        try:
            with open(target_path, "w", encoding="utf-8") as f:
                f.write(clean_code)
            return True, f"Wrote {filename} successfully."
        except Exception as e:
            return False, str(e)

    # Standard Python script execution path
    clean_code = extract_code_block(raw_llm_output, "python")
    try:
        result = subprocess.run(
            ["python", "-c", clean_code],
            cwd=BUILD_DIR,
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0:
            output = result.stdout.strip() if result.stdout.strip() else "Execution successful."
            return True, output
        return False, result.stderr.strip()
    except Exception as e:
        return False, str(e)

# =====================================================================
# 4. AUDIT & LOGGING
# =====================================================================
def log_event(event_type: str, details: dict):
    """Appends audit events to logs/audit_log.json."""
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "event_type": event_type,
        "details": details
    }
    logs = []
    if os.path.exists(AUDIT_LOG_FILE):
        try:
            with open(AUDIT_LOG_FILE, "r") as f:
                logs = json.load(f)
        except Exception:
            logs = []
    logs.append(log_entry)
    with open(AUDIT_LOG_FILE, "w") as f:
        json.dump(logs, f, indent=2)

# =====================================================================
# 5. PYDANTIC SCHEMAS & NORMALIZATION
# =====================================================================
class FilePlan(BaseModel):
    filename: str = Field(description="Name of the file to create")
    purpose: str = Field(description="Purpose of the file")
    is_database_model: bool = Field(default=False, description="True if this file creates/manages DB tables")

class BuildPlan(BaseModel):
    project_name: str = Field(description="Name of the project")
    files: List[FilePlan] = Field(description="List of files to generate")

def normalize_plan_dict(plan_data: Dict[str, Any]) -> Dict[str, Any]:
    """Repair missing or nested keys before passing to Pydantic validation."""
    if not isinstance(plan_data, dict):
        return {"project_name": "enterprise_app", "files": []}

    # Pull nested plan objects up to root level
    if "files" not in plan_data:
        for k, v in plan_data.items():
            if isinstance(v, dict) and "files" in v:
                plan_data = v
                break

    # Fallback translation if model generates 'tables' instead of 'files'
    if "files" not in plan_data and "tables" in plan_data:
        tables = plan_data.get("tables", [])
        plan_data["files"] = [
            {"filename": "database.py", "purpose": f"ORM models for {', '.join(tables)}", "is_database_model": True},
            {"filename": "app.py", "purpose": "Application logic runner", "is_database_model": False}
        ]

    # Ensure project_name key exists
    if "project_name" not in plan_data:
        plan_data["project_name"] = "enterprise_app"

    return plan_data

planner_prompt = PromptTemplate.from_template(
    "You are an Enterprise System Architect. Create a modular build plan for this task.\n"
    "EXISTING PROJECT CONTEXT:\n{state_context}\n\n"
    "CRITICAL RULE: Return strictly valid raw JSON with EXACTLY two top-level keys: 'project_name' and 'files'.\n"
    "Do NOT output keys like 'tables' at the root level.\n\n"
    "```json\n"
    "{{\n"
    '  "project_name": "lead_engine",\n'
    '  "files": [\n'
    '    {{"filename": "db.py", "purpose": "Database ORM setup", "is_database_model": true}},\n'
    '    {{"filename": "app.py", "purpose": "Main business logic", "is_database_model": false}}\n'
    '  ]\n'
    "}}\n"
    "```\n\n"
    "Task: {task}"
)

coder_prompt = PromptTemplate.from_template(
    "You are a Senior Systems Developer.\n"
    "Task: Write code that creates/writes the file '{filename}'.\n"
    "File Purpose: {purpose}\n\n"
    "EXISTING PROJECT STATE & FILE CONTEXT:\n{state_context}\n\n"
    "REQUIREMENTS:\n"
    "- If referencing existing modules/files in context, use exact matching imports.\n"
    "- Provide code inside a code block tagged with the appropriate language syntax."
)

fixer_prompt = PromptTemplate.from_template(
    "Code for '{filename}' failed during execution or testing.\n\n"
    "PREVIOUS CODE:\n{code}\n\n"
    "ERROR TRACEBACK:\n{error}\n\n"
    "Fix the code and return ONLY corrected code inside an appropriate code block."
)

tester_prompt = PromptTemplate.from_template(
    "Write a lightweight Python verification script checking if '{filename}' exists and functions.\n"
    "If valid, print 'VERIFICATION_PASSED'. If invalid, raise an Exception.\n"
    "Put code inside a ```python ``` block."
)

# =====================================================================
# 6. WORKER ENGINE WITH CONTEXT & TESTING
# =====================================================================
def build_and_verify_file(file_info: FilePlan, state: Dict[str, Any], max_retries: int = 3) -> bool:
    filename = file_info.filename
    purpose = file_info.purpose
    print(f"\n🔨 Building: {filename} ({purpose})")
    
    context_str = json.dumps({
        "built_files": state["files_built"],
        "file_summaries": state["file_summaries"],
        "database_schemas": state["database_schemas"]
    }, indent=2)
    
    raw_response = (coder_prompt | llm).invoke({
        "filename": filename,
        "purpose": purpose,
        "state_context": context_str
    }).content
    
    for attempt in range(1, max_retries + 1):
        print(f"  ⚙️ [Attempt {attempt}/{max_retries}] Writing/Executing script...")
        success, output = run_code_script(raw_response, filename)
        
        if success:
            print(f"  🧪 Verifying {filename}...")
            # For non-python files, check disk existence directly
            if not filename.endswith(".py"):
                file_exists = os.path.exists(os.path.join(BUILD_DIR, filename))
                test_success = file_exists
                test_output = "VERIFICATION_PASSED" if file_exists else "File missing on disk."
            else:
                raw_test = (tester_prompt | llm).invoke({"filename": filename}).content
                test_success, test_output = run_code_script(raw_test, "test_runner.py")
            
            if test_success and "VERIFICATION_PASSED" in test_output:
                print(f"  ✅ {filename} verified successfully!")
                
                if filename not in state["files_built"]:
                    state["files_built"].append(filename)
                state["file_summaries"][filename] = purpose
                if file_info.is_database_model and filename not in state["database_schemas"]:
                    state["database_schemas"].append(filename)
                
                save_project_state(state)
                log_event("FILE_BUILD_SUCCESS", {"file": filename, "attempts": attempt})
                return True
            else:
                failure_reason = test_output if not test_success else "Verification string missing."
                error_msg = f"Test Failure: {failure_reason}"
        else:
            error_msg = f"Execution Error: {output}"
            
        print(f"  ⚠️ Attempt {attempt} failed: {error_msg}")
        log_event("SELF_HEALING_TRIGGERED", {"file": filename, "attempt": attempt, "error": error_msg})
        
        if attempt < max_retries:
            print(f"  🔄 Self-healing loop running for {filename}...")
            raw_response = (fixer_prompt | llm).invoke({
                "filename": filename,
                "code": raw_response,
                "error": error_msg
            }).content

    print(f"  ❌ Failed to build {filename} after {max_retries} attempts.")
    log_event("FILE_BUILD_FAILED", {"file": filename})
    return False

# =====================================================================
# 7. MAIN ORCHESTRATOR
# =====================================================================
def run_autonomous_builder(task: str):
    print("==================================================")
    print("🚀 UNIFIED ENTERPRISE AUTONOMOUS ENGINE ONLINE")
    print("==================================================")
    print(f"📋 Instruction: {task}\n")
    
    state = load_project_state()
    log_event("RUN_STARTED", {"task": task})

    # Phase 1: Context-Aware Planning
    print("🧠 Phase 1: Reading Memory & Generating Multi-Step Plan...")
    context_str = json.dumps(state, indent=2)
    plan_raw = (planner_prompt | llm).invoke({"task": task, "state_context": context_str}).content
    
    try:
        json_match = re.search(r"```json\s*(.*?)\s*```", plan_raw, re.DOTALL | re.IGNORECASE)
        clean_json = json_match.group(1).strip() if json_match else plan_raw.strip()
        
        plan_dict = json.loads(clean_json)
        normalized_dict = normalize_plan_dict(plan_dict)
        build_plan = BuildPlan(**normalized_dict)
        
        print(f"🎯 Plan Approved: Project '{build_plan.project_name}' requiring {len(build_plan.files)} files.")
        log_event("PLAN_CREATED", build_plan.model_dump())
    except Exception as e:
        print(f"❌ Failed to parse plan JSON: {e}")
        log_event("PLAN_PARSING_FAILED", {"error": str(e), "raw": plan_raw})
        return

    # Phase 2: Sequential File Generation
    print("\n🏗️ Phase 2: Building Modules with Database & State Integration...")
    results = []
    for file_info in build_plan.files:
        status = build_and_verify_file(file_info, state)
        results.append((file_info.filename, status))

    # Summary Output
    print("\n==================================================")
    print("📊 BUILD SUMMARY REPORT")
    print("==================================================")
    for fname, status in results:
        icon = "✅" if status else "❌"
        print(f"{icon} {fname}")

    print(f"\n🧠 System Memory Saved To: {STATE_FILE}")
    print(f"📂 Sandboxed Builds Saved To: {BUILD_DIR}")
    print(f"📜 Audit Logs Appended To: {AUDIT_LOG_FILE}")

# =====================================================================
# RUN INSTRUCTION
# =====================================================================
if __name__ == "__main__":
    task_instruction = (
        "Build a lead tracking SQLite database setup using SQLAlchemy, "
        "and a Python script that inserts sample leads and queries them."
    )
    run_autonomous_builder(task_instruction)