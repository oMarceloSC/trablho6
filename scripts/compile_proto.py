from pathlib import Path
from subprocess import run
import sys


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    run([sys.executable, "-B", "-m", "grpc_tools.protoc", "-I.", "--python_out=.",
         "--grpc_python_out=.", "src/interfaces/grpc/catalog.proto"], cwd=root, check=True)
