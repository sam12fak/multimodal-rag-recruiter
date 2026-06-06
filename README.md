# Cognitive Curator: Multimodal RAG Agent for Autonomous Recruitment Workflows

**Cognitive Curator** is a privacy-preserving, AI-powered document processing and approval system. It leverages OCR, Retrieval-Augmented Generation (RAG), and Large Language Models (LLMs) to automate form data extraction, validation, and recruitment workflows.

## Features

- **Automated Data Extraction**: Extracts text from PDFs and Images using PaddleOCR and PyMuPDF.
- **Intelligent Validation**: Uses LLMs (Llama 3.1 via Groq) to validate extracted fields against customizable rules (e.g., HR Purchase Approvals or Recruitment forms).
- **RAG Capabilities**: Employs vector databases for semantic search and document comparison.
- **Interactive UI**: Built with Streamlit and Flask for a responsive dashboard and approval workflow.
- **Privacy-Preserving**: Ensures sensitive candidate/employee data is handled securely during the extraction and generation process.

## Tech Stack

- **Backend**: Flask, Python
- **Frontend**: Streamlit, HTML/CSS
- **OCR Engine**: PaddleOCR, PyMuPDF, pytesseract (optional)
- **AI/LLM**: Groq (Llama 3.1), Langchain
- **Vector DB**: ChromaDB

## Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/sam12fak/multimodal-rag-recruiter.git
   cd multimodal-rag-recruiter
   ```

2. **Create a virtual environment (Optional but recommended)**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up Environment Variables**
   Create a `.env` file in the root directory and add the necessary API keys (e.g., Groq API key).
   ```env
   GROQ_API_KEY=your_groq_api_key_here
   ```

## Usage

You can run the different components of the application depending on your needs.

### 1. Run the Flask API Backend
```bash
flask run
```

### 2. Run the Streamlit Dashboard
```bash
streamlit run st_main.py
```
*(Alternatively, you can run `st_main2.py` or `str_main.py` based on the specific module you want to launch.)*

## Architecture

1. **Document Ingestion**: Users upload PDF resumes or images.
2. **Text Extraction (OCR)**: PaddleOCR converts visual documents into text.
3. **Data Structuring**: The text is parsed and categorized.
4. **Validation (LLM)**: An LLM checks if all required fields are present and valid based on predefined rules.
5. **Dashboard Presentation**: Results, consolidated reports, and validation errors are shown in the web interface for final approval.

## License

This project is licensed under the MIT License.
