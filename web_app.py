from fastapi import FastAPI, Request, Form, File, UploadFile, HTTPException
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from typing import Optional, List
from pathlib import Path
import json
import shutil

from main import ResumeTailor
from models import TailorRequest, GenerationRecord
from config import settings

app = FastAPI(title="resume-er", description="Tailor your resume to job descriptions")

# Mount static files
app.mount("/static", StaticFiles(directory=str(settings.static_dir)), name="static")
templates = Jinja2Templates(directory=str(settings.templates_dir))

# Global tailor instance
tailor = ResumeTailor()


class TailorRequestModel(BaseModel):
    jd_text: str
    company_name: str = ""
    role_title: str = ""
    focus_areas: List[str] = []


@app.on_event("startup")
async def startup():
    """Load master resume on startup."""
    try:
        tailor.load_master_resume()
        print(f"Loaded master resume: {tailor.master_resume.name}")
    except Exception as e:
        print(f"Warning: Could not load master resume: {e}")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/api/tailor")
async def tailor_resume(request: TailorRequestModel):
    """Tailor resume to job description."""
    tailor_req = TailorRequest(
        jd_text=request.jd_text,
        company_name=request.company_name,
        role_title=request.role_title,
        focus_areas=request.focus_areas
    )
    
    response = tailor.tailor(tailor_req)
    
    if not response.success:
        raise HTTPException(status_code=500, detail=response.error or "Tailoring failed")
    
    return {
        "success": True,
        "pdf_path": response.pdf_path,
        "changes_summary": response.changes_summary,
        "resume_data": response.resume_data.model_dump() if response.resume_data else None
    }


@app.get("/api/download/{filename}")
async def download_pdf(filename: str):
    """Download generated PDF."""
    pdf_path = settings.output_dir / filename
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="PDF not found")
    return FileResponse(pdf_path, media_type="application/pdf", filename=filename)


@app.get("/api/history")
async def get_history():
    """Get generation history."""
    records = tailor.get_history()
    return {"history": [r.model_dump() for r in records]}


@app.get("/api/status")
async def get_status():
    """Get system status."""
    from llm_client import LLMClient
    from compiler import PDFCompiler
    
    llm = LLMClient()
    compiler = PDFCompiler()
    
    return {
        "master_resume_loaded": tailor.master_resume is not None,
        "master_resume_name": tailor.master_resume.name if tailor.master_resume else None,
        "ollama_connected": llm.check_connection(),
        "ollama_model": llm.model,
        "pdflatex_available": compiler._check_pdflatex(),
    }


@app.post("/api/upload-jd")
async def upload_jd(file: UploadFile = File(...)):
    """Upload JD as text file."""
    content = await file.read()
    return {"jd_text": content.decode('utf-8')}


@app.post("/api/upload-master-resume")
async def upload_master_resume(file: UploadFile = File(...)):
    """Upload and parse master resume LaTeX file."""
    content = await file.read()
    tex_content = content.decode('utf-8')
    
    # Save to template dir
    master_tex_path = settings.template_dir / "master.tex"
    master_tex_path.write_text(tex_content, encoding='utf-8')
    
    # Parse and cache
    try:
        tailor.load_master_resume(str(master_tex_path))
        return {"success": True, "message": "Master resume uploaded and parsed"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.host, port=settings.port)