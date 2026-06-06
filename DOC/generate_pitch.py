from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
import os

def set_shape_text_color(shape, text, font_name, font_size, color_rgb, bold=False):
    """Sets text on a shape and applies uniform styling."""
    if not shape.has_text_frame:
        return
    tf = shape.text_frame
    tf.text = text
    for paragraph in tf.paragraphs:
        for run in paragraph.runs:
            run.font.name = font_name
            run.font.size = Pt(font_size)
            run.font.color.rgb = RGBColor(*color_rgb)
            run.font.bold = bold

def add_hyperlink(run, url):
    """Adds a hyperlink to a text run."""
    hlink = run.hyperlink
    hlink.address = url

def apply_dark_background(slide):
    """Applies the #0a0c10 background color."""
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor(10, 12, 16)

def create_presentation(output_path):
    prs = Presentation()
    
    # Palette matching HTML
    # We must use lighter colors so they pop against the black background without looking muddy.
    bg_color = (10, 12, 16)
    text_color = (245, 245, 250)      # Brighter White
    text_muted = (180, 185, 200)      # Lighter Muted Gray to avoid matching the dark bg
    
    # Pillar Colors (Slightly brightened for PPT projection on dark background)
    color_curator = (210, 160, 255) # Bright Purple 
    color_db = (0, 240, 190)        # Bright Teal 
    color_src = (140, 170, 255)     # Bright Blue 
    color_council = (255, 140, 160) # Bright Pink 
    
    font_title = 'Consolas' # Reliable monospace
    font_body = 'Arial'     # Reliable sans-serif

    # Slide layouts
    title_layout = prs.slide_layouts[0]
    content_layout = prs.slide_layouts[1]
    blank_layout = prs.slide_layouts[6]

    # --- Helper: Create Content Slide ---
    def create_content_slide(heading_text, list_items, accent_color, link=None):
        slide = prs.slides.add_slide(content_layout)
        apply_dark_background(slide)
        
        # Style Title
        title = slide.shapes.title
        set_shape_text_color(title, heading_text, font_title, 32, accent_color, bold=True)
        
        # Style Content Body
        content = slide.placeholders[1]
        tf = content.text_frame
        tf.clear()
        
        for i, item in enumerate(list_items):
            text, level, use_muted = item
            color_rgb = text_muted if use_muted else text_color
            f_size = 20 if level == 0 else (16 if level == 1 else 14)
            
            p = tf.add_paragraph()
            p.text = text
            p.level = level
            for run in p.runs:
                run.font.name = font_body
                run.font.size = Pt(f_size)
                run.font.color.rgb = RGBColor(*color_rgb)
        
        # Add interactive link at the bottom if provided
        if link:
            p = tf.add_paragraph()
            p.text = f"\n🔗 View interactive flowchart: {link[0]}"
            p.level = 0
            for run in p.runs:
                run.font.name = font_body
                run.font.size = Pt(14)
                run.font.color.rgb = RGBColor(*accent_color)
                run.font.italic = True
                add_hyperlink(run, link[1])

    # --- Slide 1: Title Slide ---
    slide = prs.slides.add_slide(title_layout)
    apply_dark_background(slide)
    
    title = slide.shapes.title
    set_shape_text_color(title, "AI HR Suite", font_title, 54, color_src, bold=True)
    
    subtitle = slide.placeholders[1]
    set_shape_text_color(subtitle, "End-to-End Recruitment & Document Automation\n\nRevolutionizing HR Data Workflows", font_body, 22, text_color)


    # --- Slide 2: The Problem ---
    create_content_slide("The Recruitment Bottleneck", [
        ("Recruiters spend 80% of their time reading instead of interviewing.", 0, True),
        ("Manual Extraction: Reviewing ad-hoc HR docs takes hours of manual entry.", 1, False),
        ("Broken Search: Standard ATS keyword search misses perfect candidates.", 1, False),
        ("Bias & Fatigue: Human recruiters get tired, leading to inconsistent hiring.", 1, False)
    ], color_src)


    # --- Slide 3: Introduction to the 4 Pillars ---
    create_content_slide("The 4 Pillars of the AI HR Suite", [
        ("An autonomous pipeline from document drop to final hiring verdict:", 0, True),
        ("1. Cognitive Curator: Stand-alone LLM document extraction.", 1, False),
        ("2. JD Manager: Cloud-synced Job Description controller.", 1, False),
        ("3. RAG Resume Search: Semantic vector database matching.", 1, False),
        ("4. AI Council: Multi-agent autonomous evaluation.", 1, False)
    ], color_src, link=("Master System Architecture Flowchart", "file:///c:/Users/vijay/OneDrive/Documents/HITS/DOC/CHARTS/rag-resume-flowchart.html"))


    # --- Slide 4: Pillar 1 (Purple) ---
    create_content_slide("1. Cognitive Curator", [
        ("Replaces manual OCR with LLM-powered intelligence for ad-hoc documents.", 0, True),
        ("Dynamic Intelligence:", 1, False),
        ("  - Upload any image/PDF and select a document template (Invoices, Approvals, Memos).", 2, True),
        ("  - The LLM parses the exact fields dictated by the checklist array.", 2, True),
        ("Quality Control workflows:", 1, False),
        ("  - Assigns Confidence Scores (0-100%) so humans only review edge cases.", 2, True),
        ("  - Generates beautiful HTML/JSON reports detailing exactly what is missing and why.", 2, True)
    ], color_curator)


    # --- Slide 5: Pillar 2 (Teal) ---
    create_content_slide("2. JD Manager & DB Ingestion", [
        ("The control center for open roles and knowledge storage.", 0, True),
        ("Google Sheets Synchronization:", 1, False),
        ("  - Seamlessly pulls 'Active' job descriptions directly into the Streamlit app state.", 2, True),
        ("  - Acts as the single source of truth for the Recruiter's current goals.", 2, True),
        ("Vector DB Ingestion:", 1, False),
        ("  - Resumes are parsed via TextExtractor, metadata (skills/years) is extracted.", 2, True),
        ("  - Chunked text is passed to SentenceTransformers for deep semantic embedding.", 2, True),
        ("  - Stores dense semantic vectors inside the local FAISS database for instant retrieval.", 2, True)
    ], color_db)


    # --- Slide 6: Pillar 3 (Blue) - Deep Dive RAG ---
    create_content_slide("3. Semantic RAG Search Pipeline", [
        ("Why RAG (Retrieval-Augmented Generation)?", 0, True),
        ("  - Contextual Accuracy: Vector Embeddings capture semantic meaning. If a candidate writes 'Led frontend team', it correctly matches a JD asking for 'UI Leadership'. Keyword search fails this.", 1, True),
        ("  - Cost & Speed Efficiency: It is impossible to send 1,000 full resumes to an LLM. RAG pre-filters the top 3 chunks locally using FAISS before making the cheap, fast Groq API call.", 1, True),
        ("  - Hallucination Guardrails: Prevents fabrications by forcing the LLM to strictly cite the provided context chunks.", 1, True),
        ("How it works: Converting Active JD to Vector -> Cosine Similarity -> LLM Output", 0, False)
    ], color_src, link=("RAG Technical Architecture Flowchart", "file:///c:/Users/vijay/OneDrive/Documents/HITS/DOC/CHARTS/rag-technical-architecture.html"))


    # --- Slide 7: Pillar 4 (Pink) ---
    create_content_slide("4. The Autonomous AI Council", [
        ("A candidate isn't judged by one model—they are judged by a panel of experts.", 0, True),
        ("Round 1: Independent Scoring", 1, False),
        ("  - Groq acts as the strict Tech Analyst.", 2, True),
        ("  - Gemini acts as the long-term Strategist.", 2, True),
        ("  - Ollama acts as the cultural Mentor.", 2, True),
        ("Round 2: Peer Debate", 1, False),
        ("  - Agents read each other's initial scores. They agree, challenge, and revise.", 2, True),
        ("Round 3: Chairman Synthesis", 1, False),
        ("  - A Chairman agent reads the entire debate, calculates a Consensus Score, and offers a Final Verdict.", 2, True)
    ], color_council)


    # --- Slide 8: Interactive Diagrams ---
    create_content_slide("Technical Architecture & Control", [
        ("We have automatically generated interactive, web-based flowcharts mapping the exact execution paths of the code.", 0, True),
        ("To view the architecture mapping, click the links below:", 1, False),
        ("1. Master System Flowchart: Maps UI elements to backend processes.", 1, False),
        ("2. RAG Technical Architecture: Maps chunk ingestion to vector math and LLM context building.", 1, False),
        ("(Note: Click the links above to open the files locally in your browser)", 0, True)
    ], color_src, link=("Open the Master Architecture", "file:///c:/Users/vijay/OneDrive/Documents/HITS/DOC/CHARTS/rag-resume-flowchart.html"))


    # --- Slide 9: Conclusion ---
    create_content_slide("The Future of HR Automation", [
        ("Ready to revolutionize Human Resources.", 0, True),
        ("80% Faster time-to-hire by skipping manual review.", 1, False),
        ("Zero Hallucinations backed by local FAISS vector databases.", 1, False),
        ("Unbiased, Multi-Model panel-driven hiring decisions.", 1, False)
    ], color_src)


    # Save
    prs.save(output_path)
    print(f"Presentation saved to {output_path}")

if __name__ == "__main__":
    out_dir = r"c:\Users\vijay\OneDrive\Documents\HITS\DOC"
    # Overwrite the latest version to view the completely refined UI
    out_file = os.path.join(out_dir, "AI_HR_Suite_Pitch_V3.pptx")
    create_presentation(out_file)
