"""
Hardware Diagnostic Script for ForensiRoad.
Inspects CPU, RAM, GPU, VRAM, PyTorch, and CUDA environment.
"""

import sys
import os
import platform
import psutil
import torch

def run_diagnostic():
    print("=" * 60)
    print("       FORENSIROAD HARDWARE & RUNTIME DIAGNOSTIC")
    print("=" * 60)
    
    # 1. Platform & CPU
    print(f"OS Platform         : {platform.system()} {platform.release()} (v{platform.version()})")
    print(f"Machine / Arch      : {platform.machine()} ({platform.processor()})")
    print(f"CPU Physical Cores  : {psutil.cpu_count(logical=False)}")
    print(f"CPU Logical Threads : {psutil.cpu_count(logical=True)}")
    
    # 2. System RAM
    vm = psutil.virtual_memory()
    total_ram_gb = vm.total / (1024 ** 3)
    avail_ram_gb = vm.available / (1024 ** 3)
    print(f"Total System RAM    : {total_ram_gb:.2f} GB")
    print(f"Available System RAM: {avail_ram_gb:.2f} GB ({vm.percent}% utilized)")
    
    # 3. Python & PyTorch
    print(f"Python Executable   : {sys.executable}")
    print(f"Python Version      : {sys.version.split()[0]}")
    print(f"PyTorch Version     : {torch.__version__}")
    print(f"PyTorch CUDA Build  : {torch.version.cuda}")
    
    # 4. GPU & CUDA
    cuda_avail = torch.cuda.is_available()
    print(f"CUDA Available      : {cuda_avail}")
    
    if cuda_avail:
        device_count = torch.cuda.device_count()
        print(f"CUDA Device Count   : {device_count}")
        for i in range(device_count):
            name = torch.cuda.get_device_name(i)
            vram_bytes = torch.cuda.get_device_properties(i).total_memory
            vram_gb = vram_bytes / (1024 ** 3)
            alloc_mb = torch.cuda.memory_allocated(i) / (1024 ** 2)
            res_mb = torch.cuda.memory_reserved(i) / (1024 ** 2)
            print(f"  • GPU [{i}]         : {name} ({vram_gb:.2f} GB VRAM)")
            print(f"    Allocated / Reserv: {alloc_mb:.1f} MB / {res_mb:.1f} MB")
    else:
        # Check if nvidia-smi reports a physical GPU
        try:
            import subprocess
            smi = subprocess.check_output(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"], text=True)
            print(f"Physical GPU (NVIDIA): {smi.strip()}")
            print("Notice: PyTorch is currently CPU build (torch 2.14.1+cpu). Physical GPU is present and accessible via driver.")
        except Exception:
            print("Physical GPU        : No NVIDIA GPU detected or nvidia-smi unavailable.")
            
    print("=" * 60)

if __name__ == "__main__":
    run_diagnostic()
