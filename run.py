import uvicorn
import os
from dotenv import load_dotenv

# Load configurations from .env
load_dotenv()

if __name__ == "__main__":
    # Explicitly force host='127.0.0.1' and port=8000
    host = "127.0.0.1"
    port = 8000
    
    print(f"--------------------------------------------------")
    print(f" Launching Saudi Stock Scanner Application")
    print(f" URL: http://{host}:{port}")
    print(f" Database Path: {os.getenv('DATABASE_URL', 'sqlite:///./scanner.db')}")
    print(f" Scan Trigger: Everyday Sun-Thu at {os.getenv('SCAN_TIME_AST', '15:30')} AST")
    print(f"--------------------------------------------------\n")
    
    uvicorn.run("app.main:app", host=host, port=port, reload=True)
