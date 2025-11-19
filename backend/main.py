from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import os
import subprocess
import webbrowser
import threading
import time
from dotenv import load_dotenv
from gemini_service import generate_component

load_dotenv()
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

css_code = '''body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Oxygen',
    'Ubuntu', 'Cantarell', 'Fira Sans', 'Droid Sans', 'Helvetica Neue',
    sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

code {
  font-family: source-code-pro, Menlo, Monaco, Consolas, 'Courier New',
    monospace;
}
'''
def create_react_project(project_name, code_file):
    print("=== DEBUG: Starting React project generator ===",code_file)
    try:
        base_path = os.getcwd()
        result = subprocess.run(
            "npm create vite@latest {} -- --template react".format(project_name),
            shell=True,
            check=True,
            input="n\n",
            text=True,
            capture_output=True
        )

        print("DEBUG: Vite output:", result.stdout)
        try:
            os.chdir(project_name)
        except Exception as e:
            print("ERROR: os.chdir(project_name) failed:", e)
            return
            
        result = subprocess.run(
            "npm install", check=True, capture_output=True, text=True
            )
        print("DEBUG: npm install output:", result.stdout)
      
        app_path = os.path.join("src", "App.jsx")
        css_path = os.path.join("src", "App.css")

        try:
            print("DEBUG: Reading code_file...")
            with open(code_file, "r") as f:
                react_code = f.read()
        except Exception as e:
            print("ERROR: Failed to read code_file:", e)
            return

        try:
            print("DEBUG: Writing App.jsx...")
            with open(app_path, "w") as f:
                f.write(react_code)
        except Exception as e:
            print("ERROR: Failed to write App.jsx:", e)
            return

        try:
            print("DEBUG: Writing App.css...")
            with open(css_path, "w") as f:
                f.write(css_code)
        except Exception as e:
            print("ERROR: Failed to write App.css:", e)
            return

        print("DEBUG: Files updated successfully.")

        # Start dev server
        print("DEBUG: Starting dev server (npm run dev)...")
        try:
            process = subprocess.Popen(
                ["npm", "run", "dev"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
                # cwd is current directory
            )
        except Exception as e:
            print("ERROR: Failed to start dev server:", e)
            return

        print("DEBUG: Dev server started, waiting 3s...")
        time.sleep(3)
        url = "http://localhost:5173/"
        print(f"DEBUG: Opening browser at {url}")
        webbrowser.open(url)

        print("DEBUG: Printing dev server logs...")
        try:
            for line in process.stdout:
                print("DEV_LOG:", line, end="")
        except Exception as e:
            print("ERROR: Error while reading dev server logs:", e)

        print("=== DEBUG: Script reached end successfully ===")

    except Exception as e:
        print("=== FATAL ERROR in React generator ===")
        print("ERROR:", e)

class PromptRequest(BaseModel):
    prompt: str

@app.post("/generate")
def generate_route(data: PromptRequest):
    try:
        result = generate_component(data.prompt)
        print(result)
        return {"status": "success", "code": result}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.post("/react_structure")
def react_structer_route(background_tasks: BackgroundTasks):
    project_name = "my-react-app"
    code_file = "C:\\Users\\mindz\\Downloads\\creto\\backend\\generated\\generated_component.txt"

    if not os.path.exists(code_file):
        return {"status": "error", "message": f"File not found: {code_file}"}

    # Run in background
    background_tasks.add_task(create_react_project, project_name, code_file)
    return {
        "status": "success",
        "message": "React project creation started in background.",
        "project_name": project_name
    }

if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8070))

    uvicorn.run(app, host=host, port=port)
