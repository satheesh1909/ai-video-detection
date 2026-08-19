# Backend setup script. Installs CUDA torch/torchvision LAST since
# ultralytics/other deps can silently pull in CPU-only builds and override
# them. Versions must stay paired (torch 2.11.0 <-> torchvision 0.26.0).
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install torch==2.11.0 --index-url https://download.pytorch.org/whl/cu128 --force-reinstall
.\.venv\Scripts\python.exe -m pip install torchvision==0.26.0 --index-url https://download.pytorch.org/whl/cu128 --force-reinstall
