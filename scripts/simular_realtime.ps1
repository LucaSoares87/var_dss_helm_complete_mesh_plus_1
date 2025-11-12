# scripts/simular_realtime.ps1
param(
    [string]$VideoUrl = "https://samplelib.com/lib/preview/mp4/sample-10s.mp4",
    [string]$VideoPath = ".\data\amostra.mp4",
    [int]$Port = 8000,
    [bool]$SkipFFmpeg = $false
)
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
mkdir -Force data | Out-Null
if (-not (Test-Path $VideoPath)) {
    try { Invoke-WebRequest -Uri $VideoUrl -OutFile $VideoPath -TimeoutSec 60 } catch {}
}
if (-not (Test-Path ".\.venv")) { python -m venv .venv }
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\pip install --upgrade pip -q
.\.venv\Scripts\pip install -r requirements_updated.txt -q

Start-Process -NoNewWindow -PassThru -FilePath ".\.venv\Scripts\uvicorn.exe" -ArgumentList "app.main:app --host 0.0.0.0 --port $Port --reload" | Out-Null
Start-Sleep -Seconds 3

function Encode-Frame($video, $timeSec, $out){
    $ffmpeg = Get-Command ffmpeg -ErrorAction SilentlyContinue
    if ($ffmpeg) {
        ffmpeg -y -ss $timeSec -i $video -frames:v 1 $out 2>$null | Out-Null
    } else {
        python - << 'PY'
import cv2, sys
v,p,t = sys.argv[1], sys.argv[2], float(sys.argv[3])
cap = cv2.VideoCapture(v)
fps = cap.get(cv2.CAP_PROP_FPS) or 25
cap.set(cv2.CAP_PROP_POS_FRAMES, int(t*fps))
ok, frame = cap.read()
if ok: cv2.imwrite(p, frame)
cap.release()
PY
    }
}

Encode-Frame $VideoPath 1 ".\data\penalti.jpg"
Encode-Frame $VideoPath 5 ".\data\falta.jpg"

$img1 = [Convert]::ToBase64String([IO.File]::ReadAllBytes(".\data\penalti.jpg"))
$img2 = [Convert]::ToBase64String([IO.File]::ReadAllBytes(".\data\falta.jpg"))

Invoke-RestMethod -Method Post -Uri "http://localhost:$Port/reference/add" -ContentType "application/json" -Body (@{label="penalti"; image_b64=$img1} | ConvertTo-Json) | Out-Null
Invoke-RestMethod -Method Post -Uri "http://localhost:$Port/reference/add" -ContentType "application/json" -Body (@{label="falta"; image_b64=$img2} | ConvertTo-Json) | Out-Null

Invoke-RestMethod -Method Post -Uri "http://localhost:$Port/ingest/start" -ContentType "application/json" -Body (@{source=$VideoPath} | ConvertTo-Json) | Out-Null
Start-Process powershell "-NoExit", "-Command", "Invoke-WebRequest http://localhost:$Port/events/stream"
