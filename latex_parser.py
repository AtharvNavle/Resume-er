import re
from typing import Dict, List, Optional, Any
from models import (
    ResumeData, ContactInfo, Education, SkillCategory, 
    Experience, Project, Certification, SectionType
)


class LatexParser:
    def __init__(self):
        self.section_pattern = re.compile(r'\\section\*?\{([^}]+)\}')
        self.item_pattern = re.compile(r'\\item\s+(.+?)(?=\\item|\\end\{itemize\})', re.DOTALL)
        self.bold_pattern = re.compile(r'\\textbf\{([^}]+)\}')
        self.italic_pattern = re.compile(r'\\textit\{([^}]+)\}')
        self.href_pattern = re.compile(r'\\href\{([^}]+)\}\{([^}]+)\}')
        self.fa_icon_pattern = re.compile(r'\\fa[A-Za-z]+\s*')
        self.date_pattern = re.compile(r'\\hfill\s*\\textit\{([^}]+)\}')
        
    def clean_text(self, text: str) -> str:
        """Clean LaTeX commands from text."""
        text = self.fa_icon_pattern.sub('', text)
        text = self.bold_pattern.sub(r'\1', text)
        text = self.italic_pattern.sub(r'\1', text)
        text = self.href_pattern.sub(r'\2 (\1)', text)
        text = text.replace('\\&', '&')
        text = text.replace('\\%', '%')
        text = text.replace('\\#', '#')
        text = text.replace('\\_', '_')
        text = text.replace('---', '—')
        text = text.replace('--', '–')
        text = text.replace('~', ' ')
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    
    def extract_contact_info(self, heading_text: str) -> ContactInfo:
        contact = ContactInfo()
        
        github_match = re.search(r'github\.com/([^\s\\]+)', heading_text)
        if github_match:
            contact.github = github_match.group(1)
            
        linkedin_match = re.search(r'linkedin\.com/in/([^\s\\]+)', heading_text)
        if linkedin_match:
            contact.linkedin = linkedin_match.group(1)
            
        email_match = re.search(r'mailto:([^\s\\]+)', heading_text)
        if not email_match:
            email_match = re.search(r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})', heading_text)
        if email_match:
            contact.email = email_match.group(1)
            
        phone_match = re.search(r'\+91\s?[\d\s]{10}', heading_text)
        if phone_match:
            contact.phone = phone_match.group(0).strip()
            
        return contact
    
    def extract_name(self, text: str) -> str:
        match = re.search(r'\\Huge\s+\\scshape\s+([^\\}]+)', text)
        if match:
            return match.group(1).strip().rstrip('}')
        return "Atharv Navle"
    
    def parse_education(self, content: str) -> List[Education]:
        educations = []
        
        # Split by degree entries (look for \textbf{...} followed by \hfill)
        entries = re.split(r'\\vspace\{[^}]+\}', content)
        
        for entry in entries:
            entry = entry.strip()
            if not entry or len(entry) < 20:
                continue
                
            edu = Education()
            
            # Extract degree (first \textbf{})
            degree_match = re.search(r'\\textbf\{([^}]+)\}', entry)
            if degree_match:
                edu.degree = self.clean_text(degree_match.group(1))
            
            # Extract institution (text after degree, before \\)
            lines = entry.split('\\\\')
            if len(lines) > 1:
                inst_line = lines[1].strip()
                edu.institution = self.clean_text(inst_line)
            
            # Extract dates from \hfill \textit{}
            date_matches = re.findall(r'\\hfill\s*\\textit\{([^}]+)\}', entry)
            if date_matches:
                edu.end_date = self.clean_text(date_matches[0])
                if len(date_matches) > 1:
                    edu.start_date = self.clean_text(date_matches[1])
            
            # Extract GPA/Percentage
            gpa_match = re.search(r'(GPA|Percentage):\s*\\textbf\{([^}]+)\}', entry)
            if gpa_match:
                edu.gpa = self.clean_text(gpa_match.group(2))
            
            if edu.degree or edu.institution:
                educations.append(edu)
        
        return educations
    
    def parse_skills(self, content: str) -> List[SkillCategory]:
        skills = []
        
        # Find all \item entries
        items = self.item_pattern.findall(content)
        
        for item in items:
            item = item.strip()
            if not item:
                continue
                
            # Format: \textbf{Category:} items
            cat_match = re.match(r'\\textbf\{([^:]+):\}\s*(.+)', item)
            if cat_match:
                category = self.clean_text(cat_match.group(1))
                items_text = self.clean_text(cat_match.group(2))
                # Split by comma
                skill_items = [s.strip() for s in items_text.split(',')]
                skills.append(SkillCategory(name=category, items=skill_items))
        
        return skills
    
    def parse_experience(self, content: str) -> List[Experience]:
        experiences = []
        
        # Split by job entries (look for \textbf{Title} $|$ Company)
        job_blocks = re.split(r'\\vspace\{[^}]+\}', content)
        
        for block in job_blocks:
            block = block.strip()
            if not block or len(block) < 30:
                continue
            
            exp = Experience(title="", company="", start_date="", end_date="")
            
            # Extract title and company from first line
            first_line = block.split('\\\\')[0] if '\\\\' in block else block.split('\n')[0]
            # Format: \textbf{Title $|$ Company}
            title_company_match = re.search(r'\\textbf\{([^}]+)\s*\$\|\$\s*([^}]+)\}', first_line)
            if not title_company_match:
                # Format: \textbf{Title} $|$ \textbf{Company}
                title_company_match = re.search(r'\\textbf\{([^}]+)\}\s*\$\|\$\s*\\textbf\{([^}]+)\}', first_line)
            if not title_company_match:
                # Format: \textbf{Title} $|$ Company
                title_company_match = re.search(r'\\textbf\{([^}]+)\}\s*\$\|\$\s*([^\\]+)', first_line)
            if title_company_match:
                exp.title = self.clean_text(title_company_match.group(1))
                exp.company = self.clean_text(title_company_match.group(2))
            
            # Extract dates
            date_match = re.search(r'\\hfill\s*\\textit\{([^}]+)\}', block)
            if date_match:
                dates = self.clean_text(date_match.group(1))
                if '–' in dates or '--' in dates:
                    parts = re.split(r'[–-]', dates)
                    exp.start_date = parts[0].strip()
                    exp.end_date = parts[1].strip() if len(parts) > 1 else ""
                else:
                    exp.end_date = dates
            
            # Extract bullets
            bullets = self.item_pattern.findall(block)
            for bullet in bullets:
                clean_bullet = self.clean_text(bullet)
                if clean_bullet:
                    exp.bullets.append(clean_bullet)
            
            # Extract technologies from bullets (bolded terms)
            tech_set = set()
            for bullet in exp.bullets:
                tech_matches = re.findall(r'\*\*([^*]+)\*\*', bullet)
                for tech in tech_matches:
                    tech_set.add(tech.strip())
            exp.technologies = list(tech_set)
            
            if exp.title or exp.company:
                experiences.append(exp)
        
        return experiences
    
    def parse_projects(self, content: str) -> List[Project]:
        projects = []
        
        # Split by project entries
        proj_blocks = re.split(r'\\vspace\{[^}]+\}', content)
        
        for block in proj_blocks:
            block = block.strip()
            if not block or len(block) < 30:
                continue
            
            proj = Project(name="", technologies="")
            
            # Extract name and technologies from first line
            first_line = block.split('\\\\')[0] if '\\\\' in block else block.split('\n')[0]
            # Format: \textbf{Name} $|$ Technologies
            name_tech_match = re.search(r'\\textbf\{([^}]+)\}\s*\$\|\$\s*([^\\]+)', first_line)
            if not name_tech_match:
                # Format: \textbf{Name $|$ Technologies}
                name_tech_match = re.search(r'\\textbf\{([^}]+)\s*\$\|\$\s*([^}]+)\}', first_line)
            if name_tech_match:
                proj.name = self.clean_text(name_tech_match.group(1))
                proj.technologies = self.clean_text(name_tech_match.group(2))
            
            # Extract dates
            date_match = re.search(r'\\hfill\s*\\textit\{([^}]+)\}', block)
            if date_match:
                dates = self.clean_text(date_match.group(1))
                if '–' in dates or '--' in dates:
                    parts = re.split(r'[–-]', dates)
                    proj.start_date = parts[0].strip()
                    proj.end_date = parts[1].strip() if len(parts) > 1 else ""
                else:
                    proj.end_date = dates
            
            # Extract bullets
            bullets = self.item_pattern.findall(block)
            for bullet in bullets:
                clean_bullet = self.clean_text(bullet)
                if clean_bullet:
                    proj.bullets.append(clean_bullet)
            
            if proj.name:
                projects.append(proj)
        
        return projects
    
    def parse_certifications(self, content: str) -> List[Certification]:
        certs = []
        
        items = self.item_pattern.findall(content)
        
        for item in items:
            item = item.strip()
            if not item:
                continue
            
            cert = Certification(name="", issuer="")
            
            # Extract name from \href or \textbf
            href_match = re.search(r'\\href\{([^}]+)\}\{([^}]+)\}', item)
            if href_match:
                cert.url = href_match.group(1)
                cert.name = self.clean_text(href_match.group(2))
            else:
                bold_match = re.search(r'\\textbf\{([^}]+)\}', item)
                if bold_match:
                    cert.name = self.clean_text(bold_match.group(1))
            
            # Extract issuer (text after ---)
            issuer_match = re.search(r'---\s*([^\\{}]+)', item)
            if issuer_match:
                cert.issuer = self.clean_text(issuer_match.group(1))
            
            # Extract date
            date_match = re.search(r'\\hfill\s*\\textit\{([^}]+)\}', item)
            if date_match:
                cert.date = self.clean_text(date_match.group(1))
            
            # Extract details
            detail_lines = item.split('\n')
            for line in detail_lines[1:]:
                line = self.clean_text(line)
                if line and len(line) > 10:
                    cert.details.append(line)
            
            if cert.name:
                certs.append(cert)
        
        return certs
    
    def parse(self, latex_content: str) -> ResumeData:
        # Extract name
        name = self.extract_name(latex_content)
        
        # Extract contact from heading
        heading_match = re.search(r'\\begin\{center\}(.+?)\\end\{center\}', latex_content, re.DOTALL)
        contact = ContactInfo()
        if heading_match:
            contact = self.extract_contact_info(heading_match.group(1))
        
        # Find all sections
        sections = {}
        section_matches = list(self.section_pattern.finditer(latex_content))
        
        for i, match in enumerate(section_matches):
            section_name = match.group(1).upper().replace('&', '').replace(' ', '_')
            start = match.end()
            end = section_matches[i + 1].start() if i + 1 < len(section_matches) else len(latex_content)
            sections[section_name] = latex_content[start:end]
        
        # Parse each section
        education = self.parse_education(sections.get('EDUCATION', ''))
        skills = self.parse_skills(sections.get('TECHNICAL_SKILLS', ''))
        experience = self.parse_experience(sections.get('EXPERIENCE', ''))
        projects = self.parse_projects(sections.get('PROJECTS', ''))
        # Section name: "CERTIFICATIONS \& VIRTUAL EXPERIENCE" -> "CERTIFICATIONS_\_VIRTUAL_EXPERIENCE" after replace
        certifications = self.parse_certifications(sections.get(r'CERTIFICATIONS_\_VIRTUAL_EXPERIENCE', ''))
        
        return ResumeData(
            name=name,
            contact=contact,
            education=education,
            skills=skills,
            experience=experience,
            projects=projects,
            certifications=certifications,
            raw_sections={k: v for k, v in sections.items()}
        )
    
    def parse_file(self, file_path: str) -> ResumeData:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return self.parse(content)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        parser = LatexParser()
        resume = parser.parse_file(sys.argv[1])
        print(resume.model_dump_json(indent=2))