# AI Disclosure — DocuMind AI v3.0.0

- **Generative AI Models Used at Runtime**: User queries, Research Studio analyses, and Study Studio generations send relevant retrieved document excerpts to the **Groq API** (models: `llama-3.3-70b-versatile`, `llama-3.1-8b-instant`, `mixtral-8x7b-32768`).
- **Preloaded Demo Fixtures**: The `/auth/demo` sample workspace includes two original synthetic PDFs and a clearly labeled `preloaded-sample-intro` message explaining how to click citations. Live follow-up answers use real retrieval and (when `GROQ_API_KEY` is configured) live Groq inference.
- **No Fabricated Metrics or Claims**: All test results, build sizes, and RAG benchmark scores in `docs/QA_REPORT.md` and `docs/EVALUATION_REPORT.md` come directly from executed commands in this repository.
- **Development Assistance**: Parts of the v3.0.0 refactoring, documentation, and test scaffolding were produced with AI coding assistance and verified through automated tests and builds.
