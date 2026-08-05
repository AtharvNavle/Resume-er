import os
from pathlib import Path
from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Ollama settings
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:14b"
    ollama_timeout: int = 120
    
    # Paths
    base_dir: Path = Path(__file__).parent
    data_dir: Path = base_dir / "data"
    output_dir: Path = base_dir / "output"
    template_dir: Path = base_dir / "latex_template"
    templates_dir: Path = base_dir / "templates"
    static_dir: Path = base_dir / "static"
    
    # LaTeX
    pdflatex_path: str = "pdflatex"
    pdflatex_timeout: int = 60
    
    # Master resume
    master_resume_json: Path = base_dir / "data" / "master_resume.json"
    master_resume_tex: Path = base_dir / "latex_template" / "master.tex"
    
    # Web server
    host: str = "127.0.0.1"
    port: int = 8765
    
    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()

# Ensure directories exist
for dir_path in [settings.data_dir, settings.output_dir, settings.template_dir, settings.templates_dir]:
    dir_path.mkdir(parents=True, exist_ok=True)