Automatic Question Paper Generator
##Live-link : https://automatic-question-paper-generator-one.vercel.app/
A full-stack **React + FastAPI** web application that parses uploaded course material (**text & scanned PDFs**, **Images / page photos** `PNG/JPG/WEBP`, TXT, Markdown, or pasted text), enforces strict exam constraints (`>= 20` questions, exact marks, difficulty mix, question types, and chapter selection), and generates a structured, editable, exportable question paper with **Answer Key**, **Marking Schemes**, **Source Grounding Excerpts**, and **Bloom's Taxonomy Tagging** per question — powered by a **Local LLM (Ollama / LM Studio — no API key required)** with offline **Grounded NLP** fallback.

## Architecture

- **Frontend (`frontend/`)**: Vite + React 18 UI with a 3-step workflow:
  1. **Course Material Upload**: Text & scanned PDF upload, multi-image upload (`PNG`, `JPG`, `WEBP`, `BMP`, `TIFF`), raw text paste, or 1-click built-in sample course (`NLP & LLMs`).
  2. **Constraint Engine Form**: Paper metadata, question-type counts & marks (`>= 20` enforced), Easy/Medium/Hard percentage mix (sum = 100%), chapter filter, and **Local LLM** engine selector (Ollama, LM Studio / OpenAI-compatible, Grounded NLP fallback, or optional Gemini API).
  3. **Paper & Answer Key Workspace**: Compliance & Bloom's Taxonomy analytics, inline question/answer editor, side-by-side Answer Key & Source Grounding view, and one-click export to **PDF** (Paper, Answer Key, Combined), **Markdown**, **JSON**, or **Print**.
- **Backend (`backend/`)**: FastAPI + Pydantic + `pymupdf` + `rapidocr-onnxruntime` + `pypdf` + `reportlab`:
  - `app/pdf_parser.py`: Multi-stage PDF/Image extraction (PyMuPDF text layer + automatic RapidOCR / local Vision LLM fallback for scanned PDFs & images), heading-based chapter segmentation, and key concept extraction.
  - `app/local_llm.py`: Local Ollama (`/api/chat` + Vision OCR) and OpenAI-compatible local server client.
  - `app/constraint_engine.py`: Largest-remainder slot allocation, Bloom's Taxonomy mapping, lexical grounding score, and strict compliance reporting.
  - `app/generator.py`: Local LLM (Ollama / OpenAI-compatible) & optional Gemini generation with automatic grounded-NLP fallback when no LLM server is active.
  - `app/exporter.py`: Publication-ready PDF (`reportlab`) and Markdown exports.

## Quickstart (Windows PowerShell)

1. **Local LLM (Ollama — No API Key Required):**
   ```powershell
   ollama pull qwen2.5vl:3b
   ```
   *(Ollama runs at `http://127.0.0.1:11434` and handles both question generation and Vision OCR for handwritten/complex images. Even if Ollama is stopped, the app still works offline via RapidOCR + Grounded NLP fallback.)*

2. **Start Backend API (port 8000):**
   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```

3. **Start Frontend (port 5173):**
   ```powershell
   cd frontend
   $env:PATH = "C:\Program Files\nodejs;" + $env:PATH
   & "C:\Program Files\nodejs\npm.cmd" run dev
   ```

3. Open `http://localhost:5173` in your browser.

## Sample Deliverables (`samples/`)

- `samples/sample_course_material.pdf` — Sample 4-chapter PDF textbook input
- `samples/sample_question_paper.pdf` — Sample generated 22-question (60-mark) exam paper
- `samples/sample_answer_key.pdf` — Sample answer key with Bloom's rationale, marking schemes & source excerpts
- `samples/sample_paper_and_answer_key.md` — Markdown export
- `samples/sample_paper_data.json` — Structured JSON export

## Running Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
