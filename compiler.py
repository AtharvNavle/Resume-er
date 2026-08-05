import subprocess
import tempfile
import shutil
import hashlib
from pathlib import Path
from typing import Optional, Tuple
from config import settings
import logging

logger = logging.getLogger(__name__)


class PDFCompiler:
    def __init__(self, pdflatex_path: str = None, timeout: int = None):
        self.pdflatex_path = pdflatex_path or settings.pdflatex_path
        self.timeout = timeout or settings.pdflatex_timeout
        self._check_pdflatex()
    
    def _check_pdflatex(self) -> bool:
        """Verify pdflatex is available."""
        try:
            result = subprocess.run(
                [self.pdflatex_path, "--version"],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                logger.info(f"pdflatex found: {result.stdout.split(chr(10))[0]}")
                return True
        except Exception as e:
            logger.warning(f"pdflatex check failed: {e}")
        return False
    
    def compile(self, tex_path: Path, output_dir: Path = None, 
                job_name: str = None) -> Tuple[bool, Optional[Path], str]:
        """
        Compile LaTeX to PDF.
        
        Returns: (success, pdf_path, log_output)
        """
        output_dir = output_dir or settings.output_dir
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Run pdflatex twice for proper references
        for pass_num in range(2):
            try:
                result = subprocess.run(
                    [
                        self.pdflatex_path,
                        "-interaction=nonstopmode",
                        "-halt-on-error",
                        f"-output-directory={output_dir}",
                        str(tex_path)
                    ],
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
                    cwd=tex_path.parent
                )
                
                log_output = result.stdout + "\n" + result.stderr
                
                if result.returncode != 0:
                    logger.error(f"pdflatex pass {pass_num + 1} failed")
                    return False, None, log_output
                    
            except subprocess.TimeoutExpired:
                return False, None, f"pdflatex timed out after {self.timeout}s"
            except Exception as e:
                return False, None, str(e)
        
        # Find output PDF
        pdf_name = f"{tex_path.stem}.pdf"
        pdf_path = output_dir / pdf_name
        
        if pdf_path.exists():
            logger.info(f"PDF generated: {pdf_path}")
            return True, pdf_path, "Success"
        else:
            # Try with job_name if provided
            if job_name:
                alt_path = output_dir / f"{job_name}.pdf"
                if alt_path.exists():
                    return True, alt_path, "Success"
            return False, None, f"PDF not found at {pdf_path}"
    
    def compile_from_string(self, latex_content: str, output_name: str = None,
                            output_dir: Path = None) -> Tuple[bool, Optional[Path], str]:
        """Compile LaTeX from string content."""
        output_dir = output_dir or settings.output_dir
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate deterministic filename from content hash
        if output_name is None:
            content_hash = hashlib.md5(latex_content.encode()).hexdigest()[:8]
            output_name = f"resume_{content_hash}"
        
        tex_path = output_dir / f"{output_name}.tex"
        tex_path.write_text(latex_content, encoding='utf-8')
        
        success, pdf_path, log = self.compile(tex_path, output_dir, output_name)
        
        # Clean up aux files
        self._cleanup_aux_files(output_dir, output_name)
        
        return success, pdf_path, log
    
    def _cleanup_aux_files(self, output_dir: Path, base_name: str):
        """Remove auxiliary LaTeX files."""
        extensions = ['.aux', '.log', '.out', '.toc', '.fls', '.fdb_latexmk', '.synctex.gz']
        for ext in extensions:
            aux_file = output_dir / f"{base_name}{ext}"
            try:
                if aux_file.exists():
                    aux_file.unlink()
            except Exception:
                pass
    
    def compile_resume(self, resume_data, output_name: str = None,
                       output_dir: Path = None) -> Tuple[bool, Optional[Path], str]:
        """Compile resume using inline reconstructor."""
        from latex_reconstructor import LatexReconstructorInline
        
        latex_content = LatexReconstructorInline.render(resume_data)
        return self.compile_from_string(latex_content, output_name, output_dir)


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO)
    
    compiler = PDFCompiler()
    
    if len(sys.argv) > 1:
        tex_file = Path(sys.argv[1])
        success, pdf, log = compiler.compile(tex_file)
        if success:
            print(f"✓ PDF created: {pdf}")
        else:
            print(f"✗ Compilation failed:")
            print(log)
    else:
        print("pdflatex available:", compiler._check_pdflatex())