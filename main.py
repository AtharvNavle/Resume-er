import hashlib
import json
from pathlib import Path
from datetime import datetime
from typing import Optional, List
from models import ResumeData, TailorRequest, TailorResponse, GenerationRecord
from latex_parser import LatexParser
from llm_client import LLMClient
from latex_reconstructor import LatexReconstructorInline
from compiler import PDFCompiler
from config import settings
import logging

logger = logging.getLogger(__name__)


class ResumeTailor:
    def __init__(self):
        self.parser = LatexParser()
        self.llm = LLMClient()
        self.reconstructor = LatexReconstructorInline()
        self.compiler = PDFCompiler()
        self.master_resume: Optional[ResumeData] = None
    
    def load_master_resume(self, tex_path: str = None) -> ResumeData:
        """Load and parse master resume from LaTeX file."""
        tex_path = tex_path or str(settings.master_resume_tex)
        
        if not Path(tex_path).exists():
            # Try JSON cache
            if settings.master_resume_json.exists():
                with open(settings.master_resume_json, 'r') as f:
                    data = json.load(f)
                self.master_resume = ResumeData(**data)
                return self.master_resume
            raise FileNotFoundError(f"Master resume not found at {tex_path}")
        
        self.master_resume = self.parser.parse_file(tex_path)
        
        # Cache as JSON
        with open(settings.master_resume_json, 'w') as f:
            json.dump(self.master_resume.model_dump(), f, indent=2)
        
        return self.master_resume
    
    def tailor(self, request: TailorRequest) -> TailorResponse:
        """Tailor resume to job description."""
        if self.master_resume is None:
            self.load_master_resume()
        
        try:
            # Tailor with LLM
            tailored_resume = self.llm.tailor_resume(self.master_resume, request)
            
            # Generate summary of changes
            changes_summary = self._generate_changes_summary(
                self.master_resume, tailored_resume, request
            )
            
            # Generate LaTeX
            latex_content = self.reconstructor.render(tailored_resume)
            
            # Generate PDF
            output_name = self._generate_output_name(request)
            success, pdf_path, compile_log = self.compiler.compile_from_string(
                latex_content, output_name
            )
            
            if not success:
                return TailorResponse(
                    success=False,
                    error=f"PDF compilation failed: {compile_log}",
                    changes_summary=changes_summary
                )
            
            # Record generation
            record = GenerationRecord(
                id=output_name,
                company_name=request.company_name,
                role_title=request.role_title,
                pdf_path=str(pdf_path),
                jd_hash=hashlib.md5(request.jd_text.encode()).hexdigest()[:16],
                changes_summary=changes_summary
            )
            self._save_record(record)
            
            return TailorResponse(
                success=True,
                resume_data=tailored_resume,
                latex_output=latex_content,
                pdf_path=str(pdf_path),
                changes_summary=changes_summary
            )
            
        except Exception as e:
            logger.error(f"Tailoring failed: {e}")
            return TailorResponse(
                success=False,
                error=str(e)
            )
    
    def _generate_changes_summary(self, original: ResumeData, 
                                  tailored: ResumeData, 
                                  request: TailorRequest) -> List[str]:
        """Generate a summary of what changed."""
        changes = []
        
        # Skills changes
        orig_skills = {s.name: set(s.items) for s in original.skills}
        tailored_skills = {s.name: set(s.items) for s in tailored.skills}
        
        for cat, items in tailored_skills.items():
            if cat in orig_skills:
                added = items - orig_skills[cat]
                if added:
                    changes.append(f"Added to {cat}: {', '.join(sorted(added))}")
            else:
                changes.append(f"New skill category: {cat} ({', '.join(items)})")
        
        # Experience bullet changes (count)
        orig_bullets = sum(len(e.bullets) for e in original.experience)
        tailored_bullets = sum(len(e.bullets) for e in tailored.experience)
        if tailored_bullets != orig_bullets:
            changes.append(f"Experience bullets: {orig_bullets} → {tailored_bullets}")
        
        # Project reorder
        orig_projects = [p.name for p in original.projects]
        tailored_projects = [p.name for p in tailored.projects]
        if orig_projects != tailored_projects:
            changes.append("Projects reordered for relevance")
        
        # Use LLM for detailed summary
        llm_summary = self.llm.generate_summary(tailored, request.jd_text)
        if llm_summary:
            changes.extend([line.strip() for line in llm_summary.split('\n') if line.strip()])
        
        return changes[:10]  # Limit to top 10
    
    def _generate_output_name(self, request: TailorRequest) -> str:
        """Generate output filename."""
        company = request.company_name.replace(' ', '_') if request.company_name else 'Unknown'
        role = request.role_title.replace(' ', '_') if request.role_title else 'Role'
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{company}_{role}_{timestamp}"
    
    def _save_record(self, record: GenerationRecord):
        """Save generation record."""
        records_file = settings.data_dir / "generation_history.json"
        records = []
        if records_file.exists():
            with open(records_file, 'r') as f:
                records = json.load(f)
        
        records.append(record.model_dump(mode='json'))
        
        with open(records_file, 'w') as f:
            json.dump(records, f, indent=2)
    
    def get_history(self) -> List[GenerationRecord]:
        records_file = settings.data_dir / "generation_history.json"
        if not records_file.exists():
            return []
        with open(records_file, 'r') as f:
            data = json.load(f)
        return [GenerationRecord(**r) for r in data]


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO)
    
    tailor = ResumeTailor()
    
    # Test loading master resume
    print("Loading master resume...")
    resume = tailor.load_master_resume()
    print(f"Loaded: {resume.name}")
    print(f"Skills categories: {len(resume.skills)}")
    print(f"Experience entries: {len(resume.experience)}")
    print(f"Projects: {len(resume.projects)}")
    print(f"Education: {len(resume.education)}")
    print(f"Certifications: {len(resume.certifications)}")