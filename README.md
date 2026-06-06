# 🧠 Cognitive Curator: A Privacy-Preserving Multimodal RAG Agent for Autonomous Recruitment Workflows

Welcome to the **Cognitive Curator**! 🚀 This is a next-generation, AI-powered document processing and approval system designed specifically to revolutionize recruitment workflows and HR operations.

By leveraging state-of-the-art **Retrieval-Augmented Generation (RAG)**, **Optical Character Recognition (OCR)**, and powerful **Large Language Models (LLMs)**, Cognitive Curator automates form data extraction, validation, and candidate evaluation while keeping data privacy at the forefront. 🛡️

---

## ✨ Key Features

- **📄 Automated Multimodal Extraction**: Effortlessly pulls text and structured data from PDFs, Word documents, and even images using PaddleOCR and PyMuPDF.
- **🤖 Intelligent LLM Validation**: Harnesses the blazing-fast Llama 3.1 model (via Groq API) to accurately validate extracted fields against your highly customizable rules (e.g., JD vs. Resume scoring, HR Purchase Approvals).
- **🔍 Advanced RAG Capabilities**: Employs vector databases (ChromaDB) for deep semantic search, candidate-to-job matching, and instant document comparison.
- **💻 Interactive & Sleek UI**: Built with Streamlit and Flask, offering a beautiful, highly responsive dashboard for managers to oversee workflows and approvals.
- **🔒 Privacy-Preserving**: Architected to ensure sensitive candidate and employee data remains secure during both extraction and AI generation phases.

---

## 🛠️ Tech Stack

Our powerhouse runs on the best modern technologies:

| Category | Technology |
| :--- | :--- |
| **Backend Framework** | 🐍 Flask, Python 3.9+ |
| **Frontend/Dashboard** | 📊 Streamlit, HTML/CSS |
| **AI / LLMs** | 🦙 Llama-3.1 (via Groq API), Langchain |
| **OCR Engines** | 👁️ PaddleOCR, PyMuPDF, pytesseract |
| **Vector Database** | 🧠 ChromaDB |

---

## 🚀 Getting Started

Follow these steps to get your own instance of Cognitive Curator running locally!

### 1️⃣ Clone the Repository
```bash
git clone https://github.com/sam12fak/multimodal-rag-recruiter.git
cd multimodal-rag-recruiter
```

### 2️⃣ Create a Virtual Environment (Highly Recommended)
Keep your dependencies neatly isolated:
```bash
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### 3️⃣ Install Dependencies
```bash
pip install -r requirements.txt
```

### 4️⃣ Set up Environment Variables
Create a `.env` file in the root directory and securely add your necessary API keys.
```env
GROQ_API_KEY=your_groq_api_key_here
```
*(Note: Never commit your `.env` file or actual API keys to GitHub!)*

---

## 🎮 Usage

You can launch different components of the platform depending on your immediate workflow needs:

### 🌐 Run the API Backend
Fire up the Flask server to handle background OCR and validation tasks:
```bash
flask run
```

### 🖥️ Run the Streamlit Dashboard
Launch the interactive UI to manage rules, search resumes, and track progress:
```bash
streamlit run st_main2.py
```
*(Tip: Feel free to explore other specialized dashboards by running `main_dashboard.py` or `str_main.py` depending on the module you want to focus on!)*

---

## 🏗️ Architecture Flow

Here is how the magic happens under the hood:
1. **📥 Document Ingestion**: Users securely upload candidate resumes (PDFs) or approval forms (Images/Docx).
2. **👁️ Text Extraction (OCR)**: PaddleOCR and PyMuPDF convert the visual layouts into pure, machine-readable text.
3. **🧩 Data Structuring**: The raw text is parsed, cleaned, and categorized into logical chunks.
4. **✅ AI Validation (LLM)**: Our LLM inspects the data, ensuring all required fields are present, valid, and aligned with predefined job descriptions or HR rules.
5. **📈 Dashboard Presentation**: The parsed results, matching scores, consolidated reports, and any missing field alerts are elegantly presented in the Streamlit UI for final human-in-the-loop approval.

---

## 📜 License

This project is licensed under the **MIT License**. Feel free to use, modify, and distribute it! 🤝
