import subprocess
import sys
import time

def run_app():
    print("🚀 Starting FastAPI backend with memory on port 8000...")
    backend_process = subprocess.Popen([
        sys.executable, "-m", "uvicorn", "backend:app", "--port", "8000"
    ])

    time.sleep(3)

    print("🎈 Starting Streamlit frontend...")
    try:
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", "frontend.py"
        ])
    except KeyboardInterrupt:
        print("\n🛑 Stopping applications...")
    finally:
        backend_process.terminate()
        backend_process.wait()
        print("✅ Backend and Frontend stopped successfully.")

if __name__ == "__main__":
    run_app()