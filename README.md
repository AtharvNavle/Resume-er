# resume-er

Tailor your LaTeX resume to any job description using a local LLM (Ollama + qwen2.5:14b). Get a tailored PDF in seconds — your data never leaves your machine.

## Features

- **Local LLM**: Uses Ollama with qwen2.5:14b — completely private, no API costs
- **LaTeX Native**: Parses your `.tex` resume to structured JSON, tailors it, reconstructs LaTeX, compiles to PDF
- **Smart Tailoring**: Reorders skills, rewrites bullets with JD keywords, emphasizes relevant projects
- **Web UI**: Clean Stripe/Vercel-inspired interface at `http://localhost:8765`
- **CLI**: `resume-er tailor jd.txt --company "Acme" --role "Backend Engineer"`
- **History**: Tracks all generations with download links

## Quick Start

### Prerequisites

1. **Ollama** with qwen2.5:14b:
   ```bash
   ollama pull qwen2.5:14b
   ollama serve
   ```

2. **pdflatex** (LaTeX compiler):
   - Windows: Install [MiKTeX](https://miktex.org/)
   - macOS: `brew install --cask mactex`
   - Linux: `sudo apt install texlive-full` or `texlive-latex-extra`

3. **Python 3.10+**

### Installation

```bash
cd resume-er
pip install -r requirements.txt

# Copy your master resume to the template directory
cp /path/to/your/master.tex latex_template/master.tex
```

### Usage

**Web UI:**
```bash
python -m web_app
# Open http://localhost:8765
```

**CLI:**
```bash
# Parse master resume once
python -m cli parse latex_template/master.tex

# Tailor for a job
python -m cli tailor jd.txt --company "Cypherock" --role "Backend Engineer" --focus backend,ai

# Check system status
python -m cli check

# View history
python -m cli history
```

## Project Structure

```
resume-er/
├── cli.py              # CLI entry point
├── web_app.py          # FastAPI web server
├── main.py             # Core tailoring logic
├── config.py           # Configuration
├── models.py           # Pydantic data models
├── latex_parser.py     # LaTeX → JSON parser
├── llm_client.py       # Ollama integration
├── latex_reconstructor.py  # JSON → LaTeX
├── compiler.py         # pdflatex wrapper
├── latex_template/
│   └── master.tex      # Your master resume
├── templates/
│   └── index.html      # Web UI
├── static/
│   ├── css/style.css   # Stripe/Vercel inspired styles
│   └── js/app.js       # Frontend logic
├── data/               # Cached resume JSON, history
└── output/             # Generated PDFs
```

## How It Works

1. **Parse**: Your `master.tex` → structured JSON (sections, bullets, skills)
2. **Tailor**: Local LLM reads JD + resume JSON → returns tailored JSON
   - Reorders skill categories by relevance
   - Adds missing keywords from JD
   - Rewrites experience bullets with JD terminology
   - Reorders projects by relevance
3. **Reconstruct**: Tailored JSON → LaTeX using your original template structure
4. **Compile**: pdflatex → polished PDF

## Customization

Edit `latex_template/master.tex` for your base resume. The parser handles:
- Education
- Technical Skills (categorized)
- Experience (with bullets)
- Projects
- Certifications

The web UI lets you upload a new master resume anytime.

## Requirements

- Python 3.10+
- Ollama running locally
- pdflatex in PATH
- 4GB+ RAM for qwen2.5:14b

## License

MIT