import os
import subprocess
import webbrowser
import time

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
    # Step 1: Create React app using Vite without interactive prompts
    print(f"Creating React project: {project_name}...")
    subprocess.run([
        "npm", "create", "vite@latest", project_name, "--", "--template", "react"
    ], check=True, input='', text=True)

    # Step 2: Navigate into the project directory
    os.chdir(project_name)

    # Step 3: Install dependencies without starting dev server
    print("Installing dependencies...")
    subprocess.run(["npm", "install"], check=True)

    # Step 4: Replace App.jsx and App.css content
    app_file_path = os.path.join("src", "App.jsx")
    css_file_path = os.path.join("src", "App.css")

    print(f"Updating {app_file_path} and {css_file_path}...")

    with open(code_file, "r") as f:
        code_content = f.read()

    with open(app_file_path, "w") as f:
        f.write(code_content)

    with open(css_file_path, "w") as f:
        f.write(css_code)

    print("Project files updated.")
    
    # Step 5: Start the React dev server in the background
    print("Starting development server...")
    process = subprocess.Popen(["npm", "run", "dev"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    # Wait briefly for server to start
    time.sleep(3)

    # Step 6: Open the app in a browser
    url = "http://localhost:5173/"
    print(f"Opening browser at {url}...")
    webbrowser.open(url)

    # Print server logs
    try:
        print("Dev server is running. Press Ctrl+C to stop.")
        for line in process.stdout:
            print(line, end="")
    except KeyboardInterrupt:
        print("Shutting down the dev server...")
        process.terminate()

if __name__ == "__main__":
    project_name = "my-react-app"  # Change as needed
    code_file = "/home/mindz/Downloads/pyython/generated_code.txt"  # Ensure this file exists

    if not os.path.exists(code_file):
        print(f"Error: '{code_file}' not found.")
    else:
        create_react_project(project_name, code_file)
