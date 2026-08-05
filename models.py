from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum
from datetime import datetime


class SectionType(str, Enum):
    EDUCATION = "education"
    SKILLS = "skills"
    EXPERIENCE = "experience"
    PROJECTS = "projects"
    CERTIFICATIONS = "certifications"


class SkillCategory(BaseModel):
    name: str
    items: List[str]


class Education(BaseModel):
    degree: str = ""
    institution: str = ""
    location: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    gpa: Optional[str] = None
    details: List[str] = []


class Experience(BaseModel):
    title: str = ""
    company: str = ""
    location: Optional[str] = None
    start_date: str = ""
    end_date: str = ""
    bullets: List[str] = []
    technologies: List[str] = []


class Project(BaseModel):
    name: str = ""
    technologies: str = ""
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    bullets: List[str] = []
    links: Dict[str, str] = {}


class Certification(BaseModel):
    name: str = ""
    issuer: str = ""
    date: Optional[str] = None
    url: Optional[str] = None
    details: List[str] = []


class ContactInfo(BaseModel):
    github: Optional[str] = None
    linkedin: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None


class ResumeData(BaseModel):
    name: str
    contact: ContactInfo
    education: List[Education] = []
    skills: List[SkillCategory] = []
    experience: List[Experience] = []
    projects: List[Project] = []
    certifications: List[Certification] = []
    raw_sections: Dict[str, str] = {}  # For sections we can't parse structured


class TailorRequest(BaseModel):
    jd_text: str
    company_name: str = ""
    role_title: str = ""
    focus_areas: List[str] = []  # e.g., ["backend", "ai", "cloud"]


class TailorResponse(BaseModel):
    success: bool
    resume_data: Optional[ResumeData] = None
    latex_output: Optional[str] = None
    pdf_path: Optional[str] = None
    error: Optional[str] = None
    changes_summary: List[str] = []


class GenerationRecord(BaseModel):
    id: str
    company_name: str
    role_title: str
    created_at: datetime = Field(default_factory=datetime.now)
    pdf_path: str
    jd_hash: str
    changes_summary: List[str] = []