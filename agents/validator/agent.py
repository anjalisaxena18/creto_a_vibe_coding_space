from graph.state import CodebaseState
from utils.llm import get_llm, extract_tokens
from langchain_core.messages import SystemMessage, HumanMessage
from utils.formatter import parse_json_dict
import json
import re
import os

def check_import_integrity(files: dict) -> list[str]:
    errors = []
    paths = set(files.keys())
    
    for path, data in files.items():
        if not path.endswith((".jsx", ".js", ".tsx", ".ts")):
            continue
            
        content = data.get("content", "")
        # Find all imports: import ... from './Something' or import ... from '../Something'
        # Handles: ./Layout, ../components/Layout, ./styles.css
        import_matches = re.findall(r"from\s+['\"](\.[^'\"]+)['\"]", content)
        
        # Also handle dynamic imports and requires if needed, but relative paths are most common for local files
        current_dir = os.path.dirname(path)
        
        for imp in import_matches:
            imp = imp.strip()
            # Resolve relative path
            if imp.startswith("./"):
                target = os.path.join(current_dir, imp[2:])
            elif imp.startswith("../"):
                target = os.path.join(os.path.dirname(current_dir), imp[3:])
            else:
                continue
                
            target = target.replace("\\", "/").strip("/")
            
            # Check for possible extensions if not provided
            possible_targets = [target]
            if "." not in os.path.basename(target):
                possible_targets.extend([f"{target}.jsx", f"{target}.js", f"{target}.tsx", f"{target}.ts"])
            
            if not any(t in paths for t in possible_targets):
                errors.append(f"MISSING_FILE: Import Failure in {path}. Could not find '{imp}'. Referenced as '{target}' in project state.")
                
    return errors

def check_structural_integrity(files: dict, framework: str = "react") -> list[str]:
    errors = []
    paths = list(files.keys())
    
    # 1. Critical Files (Senior Engineering Tier)
    p = "frontend/" if framework == "fullstack" else ""
    # REMOVED .env as mandatory to avoid blocking loops. Sandpack rarely needs it.
    required = ["package.json", f"{p}index.html", f"{p}src/index.jsx", f"{p}src/App.jsx", f"{p}src/index.css"]
    
    if framework == "fullstack":
        required.extend(["backend/server.js", "backend/api.js", "backend/supabase.js"])
        
    for req in required:
        if req not in paths:
            errors.append(f"Missing mandatory file: {req}")
    
    # 2. Path Hygiene Check
    html_path = f"{p}index.html"
    if html_path in paths:
        html_content = files[html_path].get("content", "")
        # Be more flexible with script tag check
        if 'src="/src/index.jsx"' not in html_content and 'src="./src/index.jsx"' not in html_content:
            errors.append(f"Invalid script tag in {html_path}. Must use src='./src/index.jsx'")
    
    # 3. Architectural Stratification Check (Presence of folders)
    prefix = "frontend/" if framework == "fullstack" else ""
    has_src = any(fp.startswith(f"{prefix}src/") for fp in paths)
    has_components = any(fp.startswith(f"{prefix}src/components/") for fp in paths)
    has_pages = any(fp.startswith(f"{prefix}src/pages/") for fp in paths)
    
    if not has_src:
        errors.append(f"CRITICAL: {prefix}src/ directory is missing or empty.")
    elif not has_components and not has_pages:
        # Only warn if both are missing, and don't make it a blocking error for now
        print("[WARN] Architecturally thin project detected (no components or pages folders).")

    # 4. Import Integrity (Deep Link Scan)
    import_errors = check_import_integrity(files)
    errors.extend(import_errors)
    
    # 5. DUPLICATE IMPORT CHECK (The "SkeletonLoader" Fix)
    for path, data in files.items():
        if not path or not isinstance(path, str): continue
        if path.endswith(".jsx") or path.endswith(".js"):
            content = data.get("content", "")
            # Find all imports: import X from ...
            imports = re.findall(r'import\s+(\w+)\s+from', content)
            # Find all declarations: const X =, function X, class X
            declarations = re.findall(r'(?:const|function|class)\s+(\w+)', content)
            
            for decl in declarations:
                if decl in imports:
                    errors.append(f"Duplicate Declaration in {path}: '{decl}' is both imported and declared inline. Remove the import or the inline declaration.")
    
    # 6. JSX TAG MATCHING (Basic Check)
    for path, data in files.items():
        if path.endswith(".jsx"):
            content = data.get("content", "")
            # Count common tags: <header and </header, <div and </div
            common_tags = ["header", "footer", "main", "section", "article", "aside", "nav"]
            for tag in common_tags:
                opened = len(re.findall(rf'<{tag}\b', content))
                closed = len(re.findall(rf'</{tag}>', content))
                if opened != closed:
                    errors.append(f"JSX Syntax Error in {path}: Unclosed <{tag}> tag. (Opened: {opened}, Closed: {closed})")

    # 7. TAILWIND DIRECTIVE CHECK (Sandpack CRA Compatibility)
    for path, data in files.items():
        if isinstance(path, str) and path.endswith(".css"):
            content = data.get("content", "")
            if any(directive in content for directive in ["@tailwind", "@apply", "@layer"]):
                # Leniency: If vite.config.js AND postcss.config.js exist, assume Tailwind pipeline handles directives
                if "vite.config.js" not in paths or "postcss.config.js" not in paths:
                    errors.append(f"Invalid CSS in {path}: Found forbidden Tailwind directive (@tailwind, @apply, or @layer). Your current template (CRA) does not support these. Use inline Tailwind classes in JSX instead, or ensure both vite.config.js AND postcss.config.js are generated.")

    # 8. BRIDGE FILE ENFORCEMENT (src/index.js → src/index.jsx)
    index_jsx_key = f"{p}src/index.jsx" if framework == "fullstack" else "src/index.jsx"
    index_js_key = f"{p}src/index.js" if framework == "fullstack" else "src/index.js"
    main_jsx_key = f"{p}src/main.jsx" if framework == "fullstack" else "src/main.jsx"
    if index_jsx_key in paths and index_js_key not in paths and main_jsx_key not in paths:
        errors.append(f"MISSING_FILE: Sandpack bridge file '{index_js_key}' is missing. It MUST exist with content: import \"./index.jsx\";")

    # 9. HASHROUTER ENFORCEMENT
    app_jsx_key = f"{p}src/App.jsx" if framework == "fullstack" else "src/App.jsx"
    if app_jsx_key in paths:
        app_content = files[app_jsx_key].get("content", "")
        if "BrowserRouter" in app_content and "HashRouter" not in app_content:
            errors.append(f"Router Error in {app_jsx_key}: BrowserRouter is BANNED for preview compatibility. MUST use HashRouter from react-router-dom.")

    # 10. NAMED vs DEFAULT EXPORT MISMATCH DETECTION
    export_map = {}  # path -> 'default' | 'named'
    for fpath, fdata in files.items():
        if not isinstance(fpath, str) or not fpath.endswith((".jsx", ".js", ".tsx", ".ts")):
            continue
        fcontent = fdata.get("content", "")
        if "export default" in fcontent:
            export_map[fpath] = "default"
        elif re.search(r'export\s+(const|function|class|let|var)\s+', fcontent) or re.search(r'export\s+{', fcontent):
            export_map[fpath] = "named"

    for fpath, fdata in files.items():
        if not isinstance(fpath, str) or not fpath.endswith((".jsx", ".js", ".tsx", ".ts")):
            continue
        fcontent = fdata.get("content", "")
        # Find named imports: import { X } from './Something'
        named_imports = re.findall(r'import\s+{[^}]+}\s+from\s+["\'](\.\./[^"\']+|\./[^"\']+)["\']', fcontent)
        for imp_path in named_imports:
            imp_path = imp_path.strip()
            current_dir = os.path.dirname(fpath)
            if imp_path.startswith("./"):
                resolved = os.path.join(current_dir, imp_path[2:]).replace("\\", "/").strip("/")
            elif imp_path.startswith("../"):
                resolved = os.path.join(os.path.dirname(current_dir), imp_path[3:]).replace("\\", "/").strip("/")
            else:
                continue
            # Check possible extensions
            candidates = [resolved]
            if "." not in os.path.basename(resolved):
                candidates.extend([f"{resolved}.jsx", f"{resolved}.js", f"{resolved}.tsx", f"{resolved}.ts"])
            for candidate in candidates:
                if candidate in export_map:
                    if export_map[candidate] == "default":
                        errors.append(f"Import Mismatch in {fpath}: Uses named import '{{...}}' from '{imp_path}', but '{candidate}' uses 'export default'. Use default import instead.")
                        break

        # Find default imports: import X from './Something'
        default_imports = re.findall(r'import\s+(\w+)\s+from\s+["\'](\.\./[^"\']+|\./[^"\']+)["\']', fcontent)
        for imp_name, imp_path in default_imports:
            imp_path = imp_path.strip()
            current_dir = os.path.dirname(fpath)
            if imp_path.startswith("./"):
                resolved = os.path.join(current_dir, imp_path[2:]).replace("\\", "/").strip("/")
            elif imp_path.startswith("../"):
                resolved = os.path.join(os.path.dirname(current_dir), imp_path[3:]).replace("\\", "/").strip("/")
            else:
                continue
            candidates = [resolved]
            if "." not in os.path.basename(resolved):
                candidates.extend([f"{resolved}.jsx", f"{resolved}.js", f"{resolved}.tsx", f"{resolved}.ts"])
            for candidate in candidates:
                if candidate in export_map and export_map[candidate] == "named":
                    errors.append(f"Import Mismatch in {fpath}: Uses default import '{imp_name}' from '{imp_path}', but '{candidate}' only has named exports. Use named import '{{...}}' instead.")
                    break

    # 11. NODE.JS MODULE BAN IN FRONTEND FILES
    banned_modules = ["fs", "path", "child_process", "crypto", "os", "net", "http", "https", "cluster"]
    for fpath, fdata in files.items():
        if not isinstance(fpath, str):
            continue
        # Only check frontend files (skip backend/)
        if fpath.startswith("backend/") or fpath.startswith("server/"):
            continue
        if fpath.endswith((".jsx", ".js", ".tsx", ".ts")):
            fcontent = fdata.get("content", "")
            for mod in banned_modules:
                # Match: require('fs'), from 'fs', from "fs"
                if re.search(rf"(?:require\s*\(\s*['\"]|from\s+['\"]){mod}['\"]\s*\)", fcontent) or re.search(rf"from\s+['\"]{mod}['\"]", fcontent):
                    errors.append(f"Prohibited Module in {fpath}: Node.js module '{mod}' cannot be used in frontend code. It will crash the browser preview.")

    # 12. ESM/CJS CONFLICT DETECTION
    is_esm = False
    pkg_json_path = f"{p}package.json" if framework == "fullstack" else "package.json"
    if pkg_json_path in paths:
        try:
            pkg_data = json.loads(files[pkg_json_path].get("content", "{}"))
            if pkg_data.get("type") == "module":
                is_esm = True
        except:
            pass
            
    if is_esm:
        for fpath, fdata in files.items():
            if not isinstance(fpath, str) or not fpath.endswith((".js", ".jsx")):
                continue
            # Skip backend files if we're only focused on frontend/sandpack preview
            if fpath.startswith(("backend/", "server/")):
                continue
            
            fcontent = fdata.get("content", "")
            if "module.exports" in fcontent or "require(" in fcontent or re.search(r"\bmodule\.\w+", fcontent):
                # CommonJS in ESM project is a crash-level error
                errors.append(f"ESM/CJS Conflict in {fpath}: Project is 'type: module', but this file uses CommonJS syntax (module.exports, require, or module.*). Convert to 'export default' and 'import'.")

    # 13. PLACEHOLDER / TRUNCATION DETECTION (The "Babel Syntax Error" Fix)
    placeholder_patterns = [
        r"\[LARGE FILE:",
        r"content truncated for indexing",
        r"truncate matched",
        r"\.\.\.existing code\.\.\.",
        r"\.\.\.rest of the code\.\.\.",
        r"\.\.\.same as before\.\.\."
    ]
    for fpath, fdata in files.items():
        if not isinstance(fpath, str): continue
        fcontent = fdata.get("content", "")
        for pattern in placeholder_patterns:
            if re.search(pattern, fcontent, re.IGNORECASE):
                errors.append(f"CRITICAL ERROR in {fpath}: Found truncation placeholder or indexing string ('{pattern}'). ABSOLUTELY FORBIDDEN. Every file must contain 100% complete, runnable code.")
                break

    return errors

async def run_validator(state: CodebaseState):
    print("\n=== [VALIDATOR STARTING] ===")
    """
    Run diagnostic scan on the generated code.
    Detects syntax errors, missing assets, or design flaws.
    """
    llm = get_llm()
    files = state.get("files", {})
    user_intent = state.get("userIntent", "")
    
    if not files and not state.get("proposed_patches"):
        return {"current_step": "validation_skipped"}

    # --- PROCESS PATCHES IF ANY ---
    proposed_patches = state.get("proposed_patches", [])
    files_to_validate = files.copy()
    
    # Simulate patch application for validation context
    for patch in proposed_patches:
        path = patch.get("path")
        content = patch.get("content")
        # If file exists in 'files' and is newer (e.g. from UI specialist), prefer that
        if path in files and files[path].get("lastEditedBy") in ["ui_specialist", "backend_architect", "react_specialist"]:
             print(f"[VALIDATOR] Validating evolved version of {path} (edited by {files[path].get('lastEditedBy')})")
        else:
             files_to_validate[path] = {
                "content": content,
                "language": patch.get("language", "javascript"),
                "lastEditedBy": "generator_proposal"
            }

    # Build context for diagnostic from simulated state
    code_context = "\n".join([f"--- FILE: {path} ---\n{data['content']}" for path, data in files_to_validate.items() if isinstance(path, str) and path])

    # --- STRUCTURAL VALIDATION ---
    structural_errors = check_structural_integrity(files_to_validate, framework=state.get("framework", "react"))
    if structural_errors:
        # PRIORITIZE THE FIRST STRUCTURAL ERROR FOR ONE-BY-ONE DEBUGGING
        primary_error = structural_errors[0]
        error_msg = f"CRITICAL STRUCTURAL FAILURE: {primary_error}"
        if len(structural_errors) > 1:
            error_msg += f"\n(and {len(structural_errors)-1} other structural issues)"
            
        print(f"[VALIDATOR] {error_msg}")
        
        # ============================================================
        # OLD CODE (Pre-VFS): Persist to server disk even on failure
        # VFS: No server disk write needed - files sent to client via SSE.
        # ============================================================
        # project_id = state.get("project_id")
        # if not project_id:
        #     import uuid
        #     project_id = str(uuid.uuid4())
        #
        # for path, data in files_to_validate.items():
        #     try:
        #         local_full_path = os.path.join("frontend", "p", project_id, path)
        #         os.makedirs(os.path.dirname(local_full_path), exist_ok=True)
        #         with open(local_full_path, "w", encoding="utf-8") as f:
        #             f.write(data["content"])
        #         print(f"[COMMIT-FAILSAFE] {path}")
        #     except Exception as e:
        #         print(f"[ERROR] Committing {path} during fail: {e}")
        # ============================================================

        # VFS: Still need project_id for state tracking
        project_id = state.get("project_id")
        if not project_id:
            import uuid
            project_id = str(uuid.uuid4())
        print(f"[VALIDATOR] VFS mode - failsafe files stored in state only")

        return {
            "files": files_to_validate, # PRESERVE THE PROGRESS even on structural failure
            "current_step": "needs_fix",
            "diagnostic_report": error_msg,
            "fix_instructions": f"Fix the following structural error first: {primary_error}. Ensure the 3-tier architecture (src/components, src/hooks, src/pages) is correctly implemented.",
            "errors": structural_errors,
            "retry_count": state.get("retry_count", 0) + 1,
            "proposed_patches": [], # Clear applied proposals as we've merged them into 'files'
            "project_id": project_id
        }
    
    # Load prompt from file
    prompt_path = os.path.join(os.path.dirname(__file__), "prompt.md")
    with open(prompt_path, "r", encoding="utf-8") as f:
        system_prompt = f.read()
    
    images_info = json.dumps(state.get("images_to_generate", []), indent=2)
    
    # Include Logs if available in state
    runtime_logs = state.get("logs", [])
    logs_context = ""
    if runtime_logs:
        logs_context = "\n\nRUNTIME LOGS (WEB-CONTAINER):\n" + "\n".join([f"[{l.get('source', 'info')}] {l.get('content', '')}" for l in runtime_logs])

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"User Intent: {user_intent}\n\nASSETS BEING GENERATED:\n{images_info}\n\nGenerated Code:\n{code_context}{logs_context}")
    ]
    try:
        from utils.llm import resilient_call
        response = await resilient_call(llm.ainvoke, messages, agent_name="validator")
        tokens = extract_tokens(response)
    except Exception as e:
        print(f"[ERROR] LLM call failed during validation: {e}")
        return {
            "current_step": "validation_failed",
            "diagnostic_report": f"LLM call failed during validation: {e}",
            "fix_instructions": "Review the LLM call for potential issues or retry.",
            "errors": [str(e)],
            "retry_count": state.get("retry_count", 0) + 1,
            "proposed_patches": []
        }
    
    content = response.content
        
    current_tokens = state.get("total_tokens", 0)
    usage = state.get("token_usage", {})
    usage["validator"] = usage.get("validator", 0) + tokens

    report = parse_json_dict(content)
    
    if not report:
        print("[ERROR] Validator failed to generate a valid diagnostic report.")
        return {
            "current_step": "validation_complete", # Skip on failure to avoid loops
            "diagnostic_report": "Validator skipped: LLM response could not be parsed. Proceeding to compilation.",
            "total_tokens": tokens,
            "token_usage": {"validator": tokens},
            "model_calls": 1
        }

    if report.get("status") == "fail":
        diag = report.get("diagnostic_report", {})
        diag_text = f"Audit Failed: {diag.get('summary', 'Issues detected.')}\n- Technical: {', '.join(diag.get('technical_issues', []))}\n- Design: {', '.join(diag.get('design_flaws', []))}"
        fix_instr = report.get("fix_instructions", "Review the diagnostic report and apply surgical patches.")
        
        print(f"DEBUG: Diagnosis FAILED: {diag_text}")
        # REJECT PATCHES - Do not commit to disk
        return {
            "current_step": "needs_fix",
            "diagnostic_report": diag_text,
            "fix_instructions": fix_instr,
            "errors": [diag_text],
            "retry_count": state.get("retry_count", 0) + 1,
            "total_tokens": tokens,
            "token_usage": {"validator": tokens},
            "model_calls": 1,
            "proposed_patches": [] # Clear invalid patches
        }
    
    # --- COMMIT PHASE: ALL CHECKS PASSED ---
    print(f"[VALIDATOR] Validation Passed. Committing changes to disk.")
    
    project_id = state.get("project_id")
    if not project_id:
        import uuid
        project_id = str(uuid.uuid4())
        
    committed_files = files.copy()
    
    # Merge proposals into committed files (PREFERRING EXISTING IF NEWER)
    for patch in proposed_patches:
        path = patch.get("path")
        content = patch.get("content")
        
        # If the file already exists in 'files' and has been edited by a specialist,
        # we trust the 'files' version more than the 'proposed_patches' (Raw Generator) version.
        if path in files and files[path].get("lastEditedBy") in ["ui_specialist", "backend_architect", "react_specialist"]:
            content = files[path]["content"]
            print(f"[COMMIT] Preserving evolved file: {path}")
        else:
             print(f"[COMMIT] Committing patch: {path}")
        
        committed_files[path] = {
            "content": content,
            "language": patch.get("language", "javascript"),
            "lastEditedBy": "validator_commit"
        }
        
        # ============================================================
        # OLD CODE (Pre-VFS): Persist committed files to server disk
        # VFS: No server disk write needed - files sent to client via SSE.
        # ============================================================
        # try:
        #     local_full_path = os.path.join("frontend", "p", project_id, path)
        #     os.makedirs(os.path.dirname(local_full_path), exist_ok=True)
        #     with open(local_full_path, "w", encoding="utf-8") as f:
        #         f.write(content)
        # except Exception as e:
        #     print(f"[ERROR] Committing {path}: {e}")
        # ============================================================

    return {
        "files": committed_files,
        "current_step": "validation_complete", 
        "diagnostic_report": "All quality and design audits passed. Patches committed.",
        "total_tokens": tokens,
        "token_usage": {"validator": tokens},
        "model_calls": 1,
        "proposed_patches": [], # Clear applied patches
        "project_id": project_id, # Ensure ID is passed back if created
        "compile_phase": "install" # Reset build phase for fresh compilation
    }
