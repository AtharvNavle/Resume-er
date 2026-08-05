from jinja2 import Environment, FileSystemLoader, select_autoescape
from pathlib import Path
from typing import Dict, Any
from models import ResumeData
from config import settings


class LatexReconstructor:
    def __init__(self, template_dir: Path = None):
        self.template_dir = template_dir or settings.template_dir
        self.env = Environment(
            loader=FileSystemLoader(str(self.template_dir)),
            autoescape=select_autoescape(),
            trim_blocks=True,
            lstrip_blocks=True,
        )
        # Add custom filters
        self.env.filters['escape_latex'] = self._escape_latex
        self.env.filters['bold'] = lambda x: f'\\textbf{{{x}}}'
        self.env.filters['italic'] = lambda x: f'\\textit{{{x}}}'
    
    @staticmethod
    def _escape_latex(text: str) -> str:
        """Escape special LaTeX characters."""
        if not text:
            return ""
        replacements = {
            '&': r'\&',
            '%': r'\%',
            '$': r'\$',
            '#': r'\#',
            '_': r'\_',
            '{': r'\{',
            '}': r'\}',
            '~': r'\textasciitilde{}',
            '^': r'\textasciicircum{}',
            '\\': r'\textbackslash{}',
        }
        for char, escaped in replacements.items():
            text = text.replace(char, escaped)
        return text
    
    def render(self, resume: ResumeData) -> str:
        template = self.env.get_template('master.tex.j2')
        return template.render(resume=resume)
    
    def render_to_file(self, resume: ResumeData, output_path: Path) -> Path:
        latex_content = self.render(resume)
        output_path.write_text(latex_content, encoding='utf-8')
        return output_path


# Also create a standalone version that doesn't need template file
class LatexReconstructorInline:
    """Inline template version for when template file isn't available."""
    
    HEADER = r"""%-------------------------
% One-Page Resume in Latex (Updated Version)
%-------------------------
\documentclass[letterpaper,9.7pt]{{article}}
\usepackage{{latexsym}}
\usepackage[empty]{{fullpage}}
\usepackage{{titlesec}}
\usepackage[usenames,dvipsnames]{{color}}
\usepackage[hidelinks]{{hyperref}}
\usepackage{{enumitem}}
\usepackage{{tabularx}}
\usepackage{{fontawesome5}}
\usepackage{{graphicx}}
\usepackage{{setspace}}
\input{{glyphtounicode}}
% ---------- LINE SPACING ----------
\setstretch{{0.95}}
% ---------- MARGINS ----------
\addtolength{{\oddsidemargin}}{{-0.6in}}
\addtolength{{\evensidemargin}}{{-0.6in}}
\addtolength{{\textwidth}}{{1.3in}}
\addtolength{{\topmargin}}{{-0.85in}}
\addtolength{{\textheight}}{{1.9in}}
\urlstyle{{same}}
\raggedbottom
\raggedright
\setlength{{\tabcolsep}}{{0in}}
% ---------- SECTION FORMATTING ----------
\titleformat{{\section}}{{
\vspace{{-6pt}}\scshape\raggedright\normalsize\bfseries
}}{{}}{{0em}}{{}}[\color{{black}}\titlerule \vspace{{-4pt}}]
% ---------- ITEM SPACING ----------
\setlist[itemize]{{
topsep=2pt,
partopsep=0pt,
parsep=0pt,
itemsep=2pt
}}
\pdfgentounicode=1
\begin{{document}}
%----------HEADING----------
\begin{{center}}
{{\Huge \scshape {{name}}}} \\ \vspace{{4pt}}
\small
\faGithub\ \href{{https://github.com/{{github}}}}{{{{github}}}} \;|\;
\faLinkedin\ \href{{https://www.linkedin.com/in/{{linkedin}}}}{{{{linkedin}}}} \;|\;
\faEnvelope\ \href{{mailto:{{email}}}}{{{{email}}}} \;|\;
\faPhone\ {{phone}}
\end{{center}}
"""
    
    FOOTER = r"\end{document}"
    
    @staticmethod
    def _escape(text: str) -> str:
        """Escape special LaTeX characters."""
        if not text:
            return ""
        replacements = {
            '&': r'\&',
            '%': r'\%',
            '$': r'\$',
            '#': r'\#',
            '_': r'\_',
            '{': r'\{',
            '}': r'\}',
            '~': r'\textasciitilde{}',
            '^': r'\textasciicircum{}',
            # Don't escape backslash - it's used in LaTeX commands
        }
        for char, escaped in replacements.items():
            text = text.replace(char, escaped)
        return text
    
    @classmethod
    def render_section(cls, title: str, content: str) -> str:
        return f"""
% {title.upper()}
\\section*{{{cls._escape(title)}}}
\\vspace{{2pt}}
{content}
"""
    
    @staticmethod
    def _to_dict(obj) -> dict:
        """Convert Pydantic model or dict to dict."""
        if hasattr(obj, 'model_dump'):
            return obj.model_dump()
        return obj
    
    @classmethod
    def render_education(cls, edu_list) -> str:
        parts = []
        for i, edu in enumerate(edu_list):
            if i > 0:
                parts.append("\\vspace{0.4em}")
            
            edu = cls._to_dict(edu)
            degree = cls._escape(edu.get('degree', ''))
            institution = cls._escape(edu.get('institution', ''))
            location = cls._escape(edu.get('location', ''))
            start = cls._escape(edu.get('start_date', ''))
            end = cls._escape(edu.get('end_date', ''))
            gpa = cls._escape(edu.get('gpa', ''))
            details = edu.get('details', [])
            
            date_str = ""
            if start or end:
                date_parts = [p for p in [start, end] if p]
                if date_parts:
                    date_str = f" \\hfill \\textit{{{' – '.join(date_parts)}}}"
            
            lines = [
                f"\\textbf{{{degree}}}{date_str} \\\\",
                f"{institution}" + (f", {location}" if location else "") + " \\\\",
            ]
            
            if gpa:
                lines.append(f"{'Current GPA' if 'GPA' in gpa or '.' in gpa else 'Percentage'}: \\textbf{{{gpa}}}")
            
            for detail in details:
                lines.append(f"{cls._escape(detail)}")
            
            parts.append("\n".join(lines))
        
        return "\n".join(parts)
    
    @classmethod
    def render_skills(cls, skills_list) -> str:
        items = []
        for skill_cat in skills_list:
            skill_cat = cls._to_dict(skill_cat)
            name = cls._escape(skill_cat.get('name', ''))
            items_list = [cls._escape(item) for item in skill_cat.get('items', [])]
            items.append(f"\\item \\textbf{{{name}:}} {', '.join(items_list)}")
        
        return f"""
\\begin{{itemize}}
{chr(10).join(items)}
\\end{{itemize}}
"""
    
    @classmethod
    def render_experience(cls, exp_list) -> str:
        parts = []
        for i, exp in enumerate(exp_list):
            if i > 0:
                parts.append("\\vspace{2pt}")
            
            exp = cls._to_dict(exp)
            title = cls._escape(exp.get('title', ''))
            company = cls._escape(exp.get('company', ''))
            location = cls._escape(exp.get('location', ''))
            start = cls._escape(exp.get('start_date', ''))
            end = cls._escape(exp.get('end_date', ''))
            bullets = exp.get('bullets', [])
            
            date_str = ""
            if start or end:
                date_parts = [p for p in [start, end] if p]
                if date_parts:
                    date_str = f" \\hfill \\textit{{{' – '.join(date_parts)}}}"
            
            header = f"\\textbf{{{title}}} $\\vert$ \\textbf{{{company}}}{date_str}\\\\"
            
            bullet_items = []
            for bullet in bullets:
                bullet_items.append(f"\\item {cls._escape(bullet)}")
            
            bullets_str = f"""
\\begin{{itemize}}
{chr(10).join(bullet_items)}
\\end{{itemize}}"""
            
            parts.append(header + "\n" + bullets_str)
        
        return "\n".join(parts)
    
    @classmethod
    def render_projects(cls, proj_list) -> str:
        parts = []
        for i, proj in enumerate(proj_list):
            if i > 0:
                parts.append("\\vspace{0.5em}")
            
            proj = cls._to_dict(proj)
            name = cls._escape(proj.get('name', ''))
            tech = cls._escape(proj.get('technologies', ''))
            start = cls._escape(proj.get('start_date', ''))
            end = cls._escape(proj.get('end_date', ''))
            bullets = proj.get('bullets', [])
            
            date_str = ""
            if start or end:
                date_parts = [p for p in [start, end] if p]
                if date_parts:
                    date_str = f" \\hfill \\textit{{{' – '.join(date_parts)}}}"
            
            header = f"\\textbf{{{name}}} $\\vert$ {tech}{date_str}\\\\"
            
            bullet_items = []
            for bullet in bullets:
                bullet_items.append(f"\\item {cls._escape(bullet)}")
            
            bullets_str = f"""
\\begin{{itemize}}
{chr(10).join(bullet_items)}
\\end{{itemize}}"""
            
            parts.append(header + "\n" + bullets_str)
        
        return "\n".join(parts)
    
    @classmethod
    def render_certifications(cls, cert_list) -> str:
        items = []
        for cert in cert_list:
            cert = cls._to_dict(cert)
            name = cls._escape(cert.get('name', ''))
            issuer = cls._escape(cert.get('issuer', ''))
            date = cls._escape(cert.get('date', ''))
            url = cert.get('url', '')
            details = cert.get('details', [])
            
            if url:
                name_part = f"\\href{{{url}}}{{{name}}}"
            else:
                name_part = f"\\textbf{{{name}}}"
            
            date_str = f" \\hfill \\textit{{{date}}}" if date else ""
            
            lines = [f"\\item {name_part} --- {issuer}{date_str} \\\\"]
            
            for detail in details:
                lines.append(f"{cls._escape(detail)}")
            
            items.append("\n".join(lines))
        
        return f"""
\\begin{{itemize}}
{chr(10).join(items)}
\\end{{itemize}}
"""
    
    @classmethod
    def render(cls, resume: ResumeData) -> str:
        # Prepare data for rendering
        contact = resume.contact
        
        header = cls.HEADER.format(
            name=cls._escape(resume.name),
            github=cls._escape(contact.github or ''),
            linkedin=cls._escape(contact.linkedin or ''),
            email=cls._escape(contact.email or ''),
            phone=cls._escape(contact.phone or ''),
        )
        
        sections = []
        
        if resume.education:
            sections.append(cls.render_section("EDUCATION", cls.render_education(resume.education)))
        
        if resume.skills:
            sections.append(cls.render_section("TECHNICAL SKILLS", cls.render_skills(resume.skills)))
        
        if resume.experience:
            sections.append(cls.render_section("EXPERIENCE", cls.render_experience(resume.experience)))
        
        if resume.projects:
            sections.append(cls.render_section("PROJECTS", cls.render_projects(resume.projects)))
        
        if resume.certifications:
            sections.append(cls.render_section("CERTIFICATIONS & VIRTUAL EXPERIENCE", cls.render_certifications(resume.certifications)))
        
        body = "\n".join(sections)
        
        return header + body + "\n" + cls.FOOTER
    
    @classmethod
    def render_to_file(cls, resume: ResumeData, output_path: Path) -> Path:
        latex_content = cls.render(resume)
        output_path.write_text(latex_content, encoding='utf-8')
        return output_path