# Automatic Question Paper Generator (ExamCraft)

**Live App:** https://automatic-question-paper-generator-one.vercel.app/

A full-stack **React + FastAPI** web application with an **iOS-inspired Liquid Glass interface** that parses uploaded course material (**text & scanned PDFs**, **Images / page photos** `PNG/JPG/WEBP`, TXT, Markdown, or pasted text), sorts and organizes topics, enforces strict exam constraints (`>= 20` questions, exact marks, difficulty mix, question types, and topic selection), and generates a structured, editable, exportable question paper with **Answer Key**, **Marking Schemes**, **Source Grounding Excerpts**, and **Bloom's Taxonomy Tagging** per question — powered by **Groq** with deterministic **Grounded NLP** fallback and offline **RapidOCR**.

## Architecture

- **Frontend (`frontend/`)**: Vite + React 18 UI with a 4-view studio workflow:
  1. **Upload**: Text & scanned PDF upload, multi-image upload (`PNG`, `JPG`, `WEBP`, `BMP`, `TIFF`), raw text paste, starter course templates, and sorted topic/concept inspector.
  2. **Blueprint**: Quick exam presets, paper metadata, question-type counts & marks (`>= 20` enforced), Easy/Medium/Hard percentage mix (sum = 100%), and topic checklist.
  3. **Paper Studio**: Compliance & Bloom's Taxonomy analytics, keyword/difficulty/Bloom filters, inline question/answer editor, side-by-side Answer Key & Source Grounding view, and one-click export to **PDF** (Paper, Answer Key, Combined), **Markdown**, **JSON**, or **Print**.
  4. **History**: Persistent browser task history to reopen, reconfigure, or re-export past papers and parsed materials.
- **Backend (`backend/`)**: FastAPI + Pydantic + `pymupdf` + `rapidocr-onnxruntime` + `pypdf` + `reportlab`:
  - `app/groq_client.py`: Groq Chat Completions client with automatic model fallback (`openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3.8-27b`).
  - `app/pdf_parser.py`: Multi-stage PDF/Image extraction (PyMuPDF text layer + automatic offline RapidOCR for scanned PDFs & images), lossless Groq topic sorting, and key concept extraction.
  - `app/constraint_engine.py`: Largest-remainder slot allocation, Bloom's Taxonomy mapping, lexical grounding score, and strict compliance reporting.
  - `app/generator.py`: Groq-powered question/answer generation with automatic per-slot deterministic Grounded NLP repair and fallback.
  - `app/exporter.py`: Publication-ready PDF (`reportlab`) and Markdown exports.

## Quickstart (Windows PowerShell)

1. **Configure Groq Key (optional — automatic Grounded NLP fallback works without it):**
   Create `backend/.env`:
   ```env
   GROQ_API_KEY=your_groq_key_here
   ```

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

4. Open `http://localhost:5173` in your browser.

## Deployment (Vercel + Render)

- **Backend (Render):** Blueprint configured in `render.yaml` (`rootDir: backend`, `buildCommand: pip install -r requirements.txt`, `startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT`, `healthCheckPath: /api/health`). Set `GROQ_API_KEY` in Render Environment Variables.
- **Frontend (Vercel):** Production builds in `frontend/src/api.js` route `/api/*` requests to the deployed Render URL (overrideable with `VITE_API_BASE_URL`).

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
