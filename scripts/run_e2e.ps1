# scripts/run_e2e.ps1
param([string]$VideoUrl="https://samplelib.com/lib/preview/mp4/sample-10s.mp4")
mkdir -Force data | Out-Null
Invoke-WebRequest $VideoUrl -OutFile .\data\amostra.mp4
pytest -q tests/e2e_rtsp_sla.py -s
