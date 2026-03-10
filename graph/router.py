from typing import Literal
from .state import CodebaseState

def route_validator(state: CodebaseState) -> Literal["editor", "debugger", "compiler", "ui_test"]:
    """
    Handle self-diagnosis loop with escalation strategy.
    """
    current_step = state.get("current_step", "")
    retry_count = state.get("retry_count", 0)
    
    if current_step == "needs_fix":
        if retry_count > 8:
            print("[STOP] Max retries (8) reached. Routing to UI Test Agent for final cleanup.")
            return "ui_test"
            
        if retry_count > 2:
            print(f"[ESCALATE] Validation failed (Attempt {retry_count + 1}). Escalating to Editor.")
            return "editor"

        print(f"[RETRY] Validation failed (Attempt {retry_count + 1}). Routing to Debugger.")
        return "debugger"

    print("[SUCCESS] Validation passed. Routing to Compiler.")
    return "compiler"

def route_compiler(state: CodebaseState) -> Literal["debugger", "editor", "compiler", "ui_test"]:
    """
    Handle runtime compilation results with escalation.
    """
    current_step = state.get("current_step", "")
    retry_count = state.get("retry_count", 0)
    compile_phase = state.get("compile_phase", "install")
    
    if current_step == "build_error":
        if retry_count > 15:
            print("[STOP] Compilation failed max retries (15). Final cleanup via UI Test Agent.")
            return "ui_test"
            
        if retry_count > 3:
            print(f"[ESCALATE] Compilation failed (Attempt {retry_count + 1}). Escalating to Editor.")
            return "editor"
            
        print("[FAIL] Runtime compilation failed. Routing to Debugger.")
        return "debugger"
        
    # If phase is not complete, loop back to compiler for next phase
    if compile_phase != "complete":
        print(f"[LOOP] Phase '{compile_phase}' passed. looping to Compiler for next phase.")
        return "compiler"

    print("[SUCCESS] Runtime compilation passed. Finishing workflow.")
    return "ui_test"

def route_ui_test(state: CodebaseState) -> Literal["deployer", "end"]:
    """
    Final node before completion. Routes to deployer if MCP tools are configured.
    """
    mcp_config = state.get("mcp_config")
    
    if mcp_config:
        print("[ROUTE] MCP Configuration found. Routing to Deployer.")
        return "deployer"
        
    print("[FINAL] UI Test Agent complete. Project ready.")
    return "end"

def route_request(state: CodebaseState) -> Literal["planner", "editor", "chatter"]:
    """
    Determine the next node based on the Router agent's decision.
    """
    route = state.get("current_step", "planner")
    
    if route not in ["planner", "editor", "chatter"]:
        return "planner"
        
    return route

def route_safety(state: CodebaseState) -> Literal["router", "chatter"]:
    """
    Route based on guardrail check.
    """
    safety = state.get("safety_report", {})
    if state.get("current_step") == "unsafe_request" or safety.get("category") == "irrelevant":
        return "chatter"
    return "router"

def route_assignments(state: CodebaseState) -> Literal["credentials_agent", "react_specialist", "seeker"]:
    """
    Decide which specialized agent to trigger based on assignments.
    Excludes backend_architect.
    """
    assignments = state.get("plan", {}).get("assignments", [])
    files = state.get("files", {})
    
    # Check for Credentials
    credentials_assigned = any("credentials" in a.get("agent", "").lower() for a in assignments)
    credentials_done = any(f.get("lastEditedBy") == "credentials_agent" for f in files.values())
    
    if credentials_assigned and not credentials_done:
        return "credentials_agent"
        
    react_assigned = any("react" in a.get("agent", "").lower() or "component" in a.get("agent", "").lower() for a in assignments)
    react_done = any(f.get("lastEditedBy") == "react_specialist" for f in files.values())
    
    if react_assigned and not react_done:
        return "react_specialist"
        
    return "seeker"

def route_editor(state: CodebaseState) -> Literal["linker", "ui_test"]:
    """
    After editor completes, decide next step:
    - If editor was invoked by validator/compiler (self-healing loop): go to linker for re-audit
    - If editor was invoked directly by user (edit request): go to final UI test
    """
    diagnostic = state.get("diagnostic_report", "")
    retry_count = state.get("retry_count", 0)

    if diagnostic and retry_count > 0:
        print("[ROUTE] Editor invoked by self-healing loop. Routing to Linker for re-audit.")
        return "linker"

    print("[ROUTE] Direct user edit completed. Final UI Quality Audit.")
    return "ui_test"


def route_debugger(state: CodebaseState) -> Literal["linker", "compiler"]:
    """
    Decide where to go after a fix is applied.
    If we were fixing a build error, go back to compiler.
    Otherwise (validation error), go to linker.
    """
    diag = state.get("diagnostic_report", "").lower()
    
    if "build" in diag or "npm" in diag or "installation" in diag or "compilation" in diag:
        print("[ROUTE] Build fix applied. Routing back to Compiler for next phase/retry.")
        return "compiler"
    
    print("[ROUTE] General fix applied. Routing to Linker for audit.")
    return "linker"
