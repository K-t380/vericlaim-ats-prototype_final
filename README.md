# VeriClaim AI — revised qualification-processing prototype

A Streamlit research prototype that prepares educational and professional qualification claims for a human recruiter. It does not validate authenticity, check accreditation, score candidates or make employment decisions. The project replaces the previous verification workflow with qualification preparation only. Four entirely fictional English, German and French CV profiles are included.

## 1. Run the student demonstration (no API keys or GPU)

Use Python 3.11 or 3.12. Open a terminal in this folder:

```bash
python -m venv .venv
```

Activate it (Windows PowerShell: `.venv\Scripts\Activate.ps1`; macOS/Linux: `source .venv/bin/activate`). Then:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

In the app, select a fictional applicant, record the simulated permission, review the qualification-only excerpt, confirm it and click **Extract and organise qualifications**. Select manual processing to demonstrate the opt-out. The dashboard shows qualification information, source excerpts, missing fields, review indicators, a privacy tab and JSON export. The default demonstration uses a transparent rule-based parser for the supplied examples, not a live language model. No real CV upload is available in this mode.

For Streamlit Community Cloud: commit this folder's contents to your GitHub repository, including `.streamlit/config.toml`, `app.py`, `core.py` and `requirements.txt`. Select `app.py` as the entry point, and leave `VERICLAIM_MODE` unset. The public demonstration does not require the optional local dependencies. Do not enable local mode on a public cloud demo.

## 2. Local AI research mode (optional, not production-ready)

This mode uses Qwen3-8B for extraction, with non-thinking mode and constrained JSON output. Pydantic checks the structure; source checks reject unsupported fields or excerpts. BGE-M3 proposes glossary categories only when an alias does not match. It preserves original qualification wording. No accuracy claim is made without benchmarking.

The reference services run on the same controlled host using loopback addresses. A GPU-equipped Linux environment is normally needed for vLLM and Qwen3-8B; check memory requirements before installing. Use separate environments for vLLM and the app to avoid dependency conflicts. These commands use Bash syntax; in PowerShell use `$env:VARIABLE = 'value'` for environment variables.

Install application dependencies and local named-entity models:

```bash
python -m pip install -r requirements-local.txt
python -m spacy download en_core_web_sm
python -m spacy download de_core_news_sm
python -m spacy download fr_core_news_sm
```

Pre-download BGE-M3 before processing documents:

```bash
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('BAAI/bge-m3').save('./models/bge-m3')"
export BGE_MODEL_PATH="$PWD/models/bge-m3"
```

In a separate GPU environment, install a compatible current vLLM release following its official installation guide. Start its local API server with a private API key (replace the example with a generated secret):

```bash
vllm serve Qwen/Qwen3-8B --host 127.0.0.1 --port 8001 --api-key local-replace-with-secret
```

Use a vLLM release supporting the `structured_outputs` JSON schema argument and Qwen3 chat-template `enable_thinking` option. The app sends those parameters in an OpenAI-compatible HTTP request. Download the model before processing candidate information. No commercial AI API is used.

For PDF and DOCX support, run Apache Tika Server locally. Use a current, supported release with OCR and appropriate English, German and French Tesseract language packs installed in the controlled environment. The default endpoint is the Tika 4.x text endpoint `http://127.0.0.1:9998/tika/text`. If using a supported Tika release with a different text endpoint, set `TIKA_ENDPOINT` accordingly. TXT files are read directly. Keep Tika patched and isolated from untrusted files; apply appropriate limits to file extraction and OCR. OCR performance and multilingual configuration depend on the server installation.

In the application environment:

```bash
export VERICLAIM_MODE=local
export VLLM_API_KEY=local-replace-with-secret
python -m streamlit run app.py --server.address 127.0.0.1
```

Optional `QWEN_URL` defaults to `http://127.0.0.1:8001/v1`. Optional `QWEN_MODEL` defaults to `Qwen/Qwen3-8B`. The application refuses non-loopback HTTP endpoints, disables environment proxies and does not follow redirects. If any model/service fails, the interface reports a failure rather than silently simulating an AI result. Local mode enables document upload after permission. Review and correct the filtered text manually before model processing. The filter uses headings, contact pattern rules and spaCy person recognition; it is not perfect anonymisation. A heading that cannot be recognised requires manual excerpt preparation.

### Optional PostgreSQL/pgvector

The small project-authored glossary works in memory by default. To demonstrate semantic retrieval in PostgreSQL, set `GLOSSARY_DSN` to a private PostgreSQL database connection with the pgvector extension available, then run `python seed_glossary.py` with the local embedding model installed. The script populates reference terminology and vectors only. No applicant records are stored in the database by this implementation. Restrict database access and avoid logging query parameters. The retrieval design is controlled glossary lookup, not generative RAG. The glossary is inspired by ELM terminology; it is not an imported or officially validated ELM dataset.

### Optional FastAPI interface

The Streamlit app calls the processing functions directly. For integration experiments a separate FastAPI interface exposes `/health` and `/prepare`. With local services running, set a strong `VERICLAIM_API_KEY`, then:

```bash
python -m uvicorn api:app --host 127.0.0.1 --port 8000 --no-access-log
```

Open `http://127.0.0.1:8000/docs` for the interactive API documentation. POST `/prepare` requires the `X-API-Key` header, a pseudonymous reference, language, permission, a reviewed qualification-only excerpt and `excerpt_reviewed: true`. No processing happens if permission is false. This is an API contract for a trusted research integration, not a live integration with any commercial ATS. The API does not authenticate candidates or independently verify their choices.

## 3. Scope and privacy limitations

- Public demonstration: fictional data only, no file uploads or model services.
- Local mode: the selected document reaches the local Streamlit server and, for PDF/DOCX, local Tika before privacy filtering. Only the reviewed, filtered qualification excerpt is sent to the local extraction model. The model does not receive the application reference as part of its prompt.
- The permission feature represents the candidate's choice in the interface; in local research mode an operator records permission already obtained from the candidate. It is not an authenticated candidate-facing consent system. A commercial ATS must implement that feature, a durable notice/permission record, revocation handling and a manual route with no disadvantage.
- The application holds results and parsed text in Streamlit session memory; it does not implement durable applicant storage or audit logs. Clear the session after use. Downloads create copies outside the application's control. Raw uploads may remain in server/browser memory during the session; clearing state is not a secure-erasure guarantee.
- Redaction is limited and must be tested; educational information can remain personal data. Restrict access to the entire controlled environment. Before real deployment, implement authentication, role-based access, tenant separation, encryption at rest/in transit, documented retention/deletion, monitoring without sensitive logs, legal basis and processor agreements as appropriate. Do not rely on an agreement checkbox alone for legal compliance.
- Ready for Human Review means the extracted fields are present and no implemented check requires clarification. It does not mean the degree is genuine or the candidate is suitable. Dates and terms are checked only for basic consistency. No external institutional directory is queried.

## 4. Research data and testing

The built-in profiles are original synthetic test examples. Careerflow ResumeBench is a separate proposed external benchmark for future evaluation, not bundled or downloaded by this code. Review the benchmark's licence and privacy conditions before using any samples. The small glossary is authored for the project. For a research evaluation, add a held-out multilingual dataset with human-labelled qualifications, measure field-level precision/recall and document coverage, check redaction effectiveness and compare preparation time with manual review. The default parser does not measure real LLM performance.

Run the included tests:

```bash
python -m pip install pytest
python -m pytest -q
```

Tests cover the four synthetic examples, the permission gate, missing and future years, unsupported evidence, contact filtering, loopback-only services, TXT reading and a mocked structured model request. Real model, OCR, database and browser integration testing remains necessary.

## 5. Source files

- `app.py`: recruiter-facing Streamlit demonstration and optional local research interface
- `core.py`: sample CVs, privacy preparation, extraction, schema validation and glossary retrieval
- `api.py`: optional local FastAPI interface
- `seed_glossary.py`: optional PostgreSQL/pgvector reference glossary setup
- `requirements.txt`: lightweight public demo dependencies
- `requirements-local.txt`: additional research dependencies
- `tests/test_core.py`: unit tests

Technical documentation: https://docs.vllm.ai/en/stable/features/structured_outputs/ ; https://qwen.readthedocs.io/en/v3.0/deployment/vllm.html ; https://huggingface.co/BAAI/bge-m3 ; https://tika.apache.org/ ; https://europass.europa.eu/en/qdr-european-learning-model .
