from graph.state import CodebaseState
from utils.llm import get_llm, extract_tokens
from langchain_core.messages import SystemMessage, HumanMessage
from utils.formatter import parse_json_dict
import json
import os

async def run_ui_test_agent(state: CodebaseState):
    """
    Performs a final technical audit and auto-fixes issues before rendering.
    Checks imports, routes, extensions, and CSS safety.
    """
    print("\n=== [UI TEST AGENT STARTING] ===")
    
    llm = get_llm()
    files = state.get("files", {})
    user_intent = state.get("userIntent", "")
    
    if not files:
        return {"current_step": "ui_test_skipped"}

    # Load prompt
    current_dir = os.path.dirname(os.path.abspath(__file__))
    prompt_path = os.path.join(current_dir, "prompt.md")
    
    with open(prompt_path, "r", encoding="utf-8") as f:
        prompt = f.read()

    # Build context
    code_context = "\n".join([f"--- FILE: {path} ---\n{data.get('content', '')}" for path, data in files.items() if isinstance(path, str)])
    
    messages = [
        SystemMessage(content=prompt),
        HumanMessage(content=f"User Intent: {user_intent}\n\nCURRENT CODEBASE:\n{code_context}\n\n[INSTRUCTION]: Audit all imports, routes, and CSS. If any file violates Sandpack/React standards, provide a full-file patch with the fix. Output STRICT JSON.")
    ]
    
    from utils.llm import resilient_call
    response = await resilient_call(llm.ainvoke, messages, agent_name="ui_test_agent")
    tokens = extract_tokens(response)
    content = response.content
    
    patches_applied = 0
    audit_summary = "No issues found."
    
    try:
        data = parse_json_dict(content)
        if data:
            patches = data.get("patches", [])
            audit_summary = data.get("audit_report", audit_summary)
            
            for patch in patches:
                path = patch.get("path")
                new_content = patch.get("new_content")
                if path in files:
                    files[path]["content"] = new_content
                    files[path]["lastEditedBy"] = "ui_test_agent"
                    patches_applied += 1
                    print(f"[UI TEST AGENT] Auto-fixed: {path}")
                elif path:
                    # If it's a new file (like index.js bridge), create it
                    files[path] = {
                        "content": new_content,
                        "language": "javascript" if path.endswith((".js", ".jsx")) else "css",
                        "lastEditedBy": "ui_test_agent"
                    }
                    patches_applied += 1
                    print(f"[UI TEST AGENT] Created missing file: {path}")
    except Exception as e:
        print(f"[FAIL] UI Test Agent failed to parse fixes: {e}")

    return {
        "files": files,
        "current_step": "ui_test_complete",
        "diagnostic_report": f"UI Test Agent: Applied {patches_applied} auto-fixes. {audit_summary}",
        "total_tokens": tokens,
        "token_usage": {"ui_test_agent": tokens},
        "model_calls": 1
    }
