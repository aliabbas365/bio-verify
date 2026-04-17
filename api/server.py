import os
import json
import shutil
import subprocess
import traceback
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"

UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

app = FastAPI(title="Bio-Verify API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"message": "Bio-Verify API running"}


@app.post("/analyze")
async def analyze_video(
    file: UploadFile = File(...),
    mode: str = Form("production"),
):
    try:
        filename = os.path.basename(file.filename)
        input_path = UPLOAD_DIR / filename

        with open(input_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        config_path = BASE_DIR / "config.py"
        text = config_path.read_text()
        lines = text.splitlines()
        new_lines = []
        replaced = False

        for line in lines:
            if line.strip().startswith("MODE ="):
                new_lines.append(f'MODE = "{mode}"')
                replaced = True
            else:
                new_lines.append(line)

        if not replaced:
            new_lines.insert(0, f'MODE = "{mode}"')

        config_path.write_text("\n".join(new_lines) + "\n")

        cmd = [str(BASE_DIR / "venv" / "bin" / "python"), str(BASE_DIR / "main.py"), str(input_path)]
        result = subprocess.run(
            cmd,
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True
        )

        stdout = result.stdout
        stderr = result.stderr

        print("=== PIPELINE STDOUT ===")
        print(stdout)
        print("=== PIPELINE STDERR ===")
        print(stderr)

        summary_path = OUTPUT_DIR / "summary.json"

        if result.returncode != 0:
            return JSONResponse(
                status_code=500,
                content={
                    "status": "error",
                    "message": "Pipeline execution failed",
                    "stdout": stdout,
                    "stderr": stderr,
                    "returncode": result.returncode,
                },
            )

        if not summary_path.exists():
            return JSONResponse(
                status_code=500,
                content={
                    "status": "error",
                    "message": "summary.json not found after processing",
                    "stdout": stdout,
                    "stderr": stderr,
                },
            )

        with open(summary_path, "r") as f:
            summary = json.load(f)

        return {
            "status": "success",
            "summary": summary,
            "logs": stdout,
            "video_url": "/video",
        }

    except Exception as e:
        import traceback
        print("=== API EXCEPTION ===")
        traceback.print_exc()
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": str(e),
                "traceback": traceback.format_exc(),
            },
        )


@app.get("/video")
def get_video():
    video_path = OUTPUT_DIR / "annotated_output.mp4"
    if not video_path.exists():
        return JSONResponse(status_code=404, content={"message": "Video not found"})
    return FileResponse(video_path, media_type="video/mp4", filename="annotated_output.mp4")