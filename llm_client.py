import ollama
import json
import logging
from typing import Dict, List, Optional, Any
from config import settings
from models import ResumeData, TailorRequest

logger = logging.getLogger(__name__)


class LLMClient:
    def __init__(self, host: str = None, model: str = None, timeout: int = None):
        self.client = ollama.Client(host=host or settings.ollama_host)
        self.model = model or settings.ollama_model
        self.timeout = timeout or settings.ollama_timeout
    
    def check_connection(self) -> bool:
        try:
            models = self.client.list()
            available = [m['name'] for m in models.get('models', [])]
            return self.model in available
        except Exception as e:
            logger.error(f"Ollama connection failed: {e}")
            return False
    
    def list_models(self) -> List[str]:
        try:
            models = self.client.list()
            return [m['name'] for m in models.get('models', [])]
        except Exception:
            return []
    
    def tailor_resume(self, resume_data: ResumeData, request: TailorRequest) -> ResumeData:
        prompt = self._build_tailor_prompt(resume_data, request)
        
        try:
            response = self.client.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a resume expert. Return only valid JSON matching the input structure. Be concise."},
                    {"role": "user", "content": prompt}
                ],
                options={
                    "temperature": 0.1,
                    "top_p": 0.9,
                    "num_predict": 1024,
                }
            )
            
            content = response['message']['content']
            return self._parse_llm_response(content, resume_data)
            
        except Exception as e:
            logger.error(f"LLM tailoring failed: {e}")
            return resume_data
    
    def _build_tailor_prompt(self, resume: ResumeData, request: TailorRequest) -> str:
        # Minimal resume - only essential fields to keep prompt small
        resume_dict = {
            "name": resume.name,
            "skills": [{"name": s.name, "items": s.items[:8]} for s in resume.skills],
            "experience": [{"title": e.title, "company": e.company, "bullets": e.bullets[:2], "technologies": e.technologies[:8]} for e in resume.experience],
            "projects": [{"name": p.name, "technologies": p.technologies, "bullets": p.bullets[:2]} for p in resume.projects],
        }
        resume_json = json.dumps(resume_dict, separators=(',', ':'))
        
        jd = request.jd_text[:1000]
        
        return f"""Tailor resume for {request.company_name or 'Company'} - {request.role_title or 'Role'}

JD: {jd}

Resume: {resume_json}

Return JSON with same keys. Reorder skills by relevance, add 2-3 JD keywords per category, rewrite 1-2 bullets per job with JD terms, reorder projects. Keep facts. Only JSON."""
    
    def _parse_llm_response(self, content: str, original: ResumeData) -> ResumeData:
        content = content.strip()
        
        # Handle markdown code blocks
        if '```json' in content:
            content = content.split('```json')[1].split('```')[0]
        elif '```' in content:
            parts = content.split('```')
            if len(parts) >= 3:
                content = parts[1]
        
        try:
            data = json.loads(content)
            merged = original.model_dump()
            for key in ['skills', 'experience', 'projects']:
                if key in data:
                    merged[key] = data[key]
            # Don't merge certifications - keep original static data
            return ResumeData(**merged)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM JSON: {e}")
            return original
    
    def generate_summary(self, resume: ResumeData, jd_text: str) -> str:
        return "Resume tailored with JD keywords and reordered sections for relevance."


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO)
    
    client = LLMClient()
    print("Checking Ollama connection...")
    if client.check_connection():
        print(f"OK Connected to Ollama, model '{client.model}' available")
        print(f"Available models: {client.list_models()}")
    else:
        print(f"FAILED Cannot connect to Ollama or model '{client.model}' not found")
        print(f"Run: ollama pull {client.model}")