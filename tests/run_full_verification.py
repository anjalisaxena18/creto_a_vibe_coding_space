import subprocess
import time
import httpx
import sys
import os

def run_test_suite():
    print("Starting Vibe LangGraph Production Server for verification...")
    # Add current dir to python path
    env = os.environ.copy()
    env["PYTHONPATH"] = os.getcwd()
    
    # Start server
    server_proc = subprocess.Popen(
        [sys.executable, "run_server_v3.py"],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )
    
    try:
        # Wait for server to be ready
        print("Waiting for server to start...")
        max_retries = 20
        ready = False
        for i in range(max_retries):
            try:
                with httpx.Client() as client:
                    port = os.getenv("PORT", "9800")
                    resp = client.get(f"http://localhost:{port}/", timeout=1.0)
                    if resp.status_code == 200:
                        ready = True
                        break
            except Exception:
                pass
            time.sleep(2)
            print(f"  Attempt {i+1}/{max_retries}...")
            
        if not ready:
            print("Server failed to start in time.")
            # Print last 20 lines of server output
            return
            
        print("Server is UP! Running routes verification...")
        sys.path.append(os.path.join(os.getcwd(), "tests"))
        from test_agent import verify_routes
        import asyncio
        asyncio.run(verify_routes())
        
        print("\nRunning concurrency test...")
        from test_concurrency import run_concurrency_test
        asyncio.run(run_concurrency_test(3)) # Small number for CI-like check
        
        print("\nAll tests PASSED.")
        
    finally:
        print("Shutting down server...")
        server_proc.terminate()
        try:
            server_proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server_proc.kill()

if __name__ == "__main__":
    run_test_suite()
