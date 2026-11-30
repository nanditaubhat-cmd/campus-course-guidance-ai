import io
import re
from collections import Counter

import streamlit as st

st.set_page_config(
    page_title="Campus Course Guidance AI",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -------------------- Visual design --------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');
html, body, [class*="css"] {font-family: 'DM Sans', sans-serif;}
.stApp {background: #f4f7fb;}
.block-container {padding-top: 1.7rem; max-width: 1180px;}
.hero {
  background: linear-gradient(120deg, #13233f 0%, #214d78 62%, #187f83 100%);
  padding: 28px 32px; border-radius: 20px; color: white; margin-bottom: 20px;
  box-shadow: 0 12px 30px rgba(22,45,75,.13);
}
.hero h1 {font-family: 'Manrope', sans-serif; color: white; font-size: 2.15rem; margin: 0 0 7px 0;}
.hero p {color: #e3edf8; font-size: 1rem; margin: 0;}
.pill {display:inline-block; padding:5px 10px; border:1px solid #ffffff55; border-radius:20px;
       color:#e6f4f5; font-size:.75rem; margin-bottom:12px;}
.info-card {background:white; border:1px solid #e1e8f1; border-radius:15px; padding:16px 18px; height:100%;}
.info-card h3 {margin:0 0 6px 0; color:#1c3555; font-size:1.03rem;}
.info-card p {color:#5e6d80; margin:0; font-size:.9rem;}
.source-card {background:#fff; border:1px solid #dfe8f1; border-left:4px solid #218c87;
              border-radius:10px; padding:12px 14px; margin:8px 0;}
.muted {color:#68788c; font-size:.84rem;}
div[data-testid="stChatMessage"] {background:white; border:1px solid #e5ebf2; border-radius:14px; padding:10px;}
.stButton>button[kind="primary"] {background:#187f83; border-color:#187f83;}
footer {visibility:hidden;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <div class="pill">STUDENT LEARNING SUPPORT · AI + DOCUMENT SEARCH</div>
  <h1>🎓 Campus Course Guidance Assistant</h1>
  <p>Your course documents, explained clearly. Ask about topics, modules, definitions, and study concepts.</p>
</div>
""", unsafe_allow_html=True)

# -------------------- Document utilities --------------------
def extract_text(uploaded_file):
    name = uploaded_file.name.lower()
    data = uploaded_file.getvalue()
    if name.endswith(".txt"):
        return data.decode("utf-8", errors="ignore")
    if name.endswith(".pdf"):
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if name.endswith(".docx"):
        from docx import Document
        doc = Document(io.BytesIO(data))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                paragraphs.append(" | ".join(cell.text for cell in row.cells))
        return "\n".join(paragraphs)
    return ""

def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())

STOP = {
    "what","where","when","which","does","do","is","are","the","a","an","in","on",
    "of","for","to","and","it","this","that","explain","tell","me","about","please",
    "can","you","how","i","my","from","with","be","included","cover","part"
}

def make_chunks(text, source, size=1000):
    paragraphs = [p.strip() for p in re.split(r"\n+", text) if p.strip()]
    chunks, current = [], ""
    for para in paragraphs:
        if len(current) + len(para) > size and current:
            chunks.append({"source": source, "text": current})
            current = para
        else:
            current = (current + "\n" + para).strip()
    if current:
        chunks.append({"source": source, "text": current})
    return chunks

def retrieve(question, chunks, limit=5):
    q = set(words(question)) - STOP
    ranked = []
    for chunk in chunks:
        terms = words(chunk["text"])
        counts = Counter(terms)
        score = sum(min(counts[t], 3) for t in q)
        # Boost exact topic phrase if present in a passage.
        if question.lower().strip() in chunk["text"].lower():
            score += 4
        if score:
            ranked.append((score, chunk))
    ranked.sort(key=lambda item: item[0], reverse=True)
    return ranked[:limit]

def offline_answer(question, matches):
    if not matches:
        return ("I couldn't find supporting information in the uploaded documents. "
                "Try the exact topic name or module number. If the syllabus is unclear or silent, "
                "please confirm with your course faculty.")
    passages = "\n\n".join(f"**{i}. {m['source']}**\n{m['text']}" for i, (_, m) in enumerate(matches[:3], 1))
    return ("I found these relevant passages in your course documents:\n\n" + passages +
            "\n\nThis is a source-based preview, not an official academic decision. "
            "Ask your faculty if the wording is ambiguous or the document may be outdated.")

def ai_answer(question, matches, history, api_key, model):
    from openai import OpenAI
    client = OpenAI(api_key=api_key)
    evidence = "\n\n".join(
        f"[Source {i}: {m['source']}]\n{m['text']}"
        for i, (_, m) in enumerate(matches, 1)
    )
    if not evidence:
        evidence = "No relevant passage was found in the uploaded documents."
    recent = history[-8:]
    conversation = "\n".join(
        f"{'Student' if x['role']=='user' else 'Assistant'}: {x['content']}"
        for x in recent
    )
    instructions = """
You are Campus Course Guidance Assistant, a careful academic support assistant.
Answer questions about the student's course using the supplied document evidence.
Rules:
- Prioritize the evidence. Never invent syllabus rules, module numbers, dates, or exam scope.
- If evidence is missing, say you cannot confirm from the uploaded documents.
- Distinguish a direct syllabus statement from your own general explanation.
- You may explain technical concepts in simple language, but label general knowledge as an explanation,
  not as a claim that it appears in the syllabus.
- If the user asks whether a topic is included/excluded and evidence is ambiguous, recommend faculty confirmation.
- Keep answers clear, structured, and student-friendly.
- Mention the source filename(s) used at the end.
"""
    prompt = f"""DOCUMENT EVIDENCE:
{evidence}

RECENT CHAT:
{conversation}

STUDENT'S NEW QUESTION:
{question}

Write the answer now. If the documents do not support a definite answer, be transparent."""
    response = client.responses.create(
        model=model,
        instructions=instructions,
        input=prompt,
    )
    return response.output_text

# -------------------- Sidebar setup --------------------
with st.sidebar:
    st.markdown("## ⚙️ Assistant setup")
    st.markdown("### 1. Add course material")
    uploads = st.file_uploader(
        "Upload approved syllabus / notes",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True,
        help="PDFs with selectable text work best. Scanned PDFs may need OCR first."
    )
    if st.button("Load demo syllabus", use_container_width=True):
        st.session_state["demo_loaded"] = True

    st.divider()
    st.markdown("### 2. AI connection")
    secret_key = ""
    try:
        secret_key = st.secrets.get("OPENAI_API_KEY", "")
    except Exception:
        pass
    api_key = st.text_input(
        "OpenAI API key (optional)",
        value="",
        type="password",
        help="Enter your own API key for AI-generated conversational answers. It is used only for this app session."
    )
    if not api_key:
        api_key = secret_key
    model = "gpt-5.5"
    st.caption("Model: GPT-5.5")
    if api_key:
        st.success("AI mode is ready")
    else:
        st.info("Demo mode: document search works; add an API key for AI-generated answers.")

    st.divider()
    if st.button("🧹 Clear chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
    st.caption("Created by Nandita Umesh Bhat")

# -------------------- Build knowledge base --------------------
documents = []
if uploads:
    for f in uploads:
        try:
            content = extract_text(f)
            if content.strip():
                documents.append((f.name, content))
            else:
                st.sidebar.warning(f"No selectable text found in {f.name}.")
        except Exception as e:
            st.sidebar.error(f"Could not read {f.name}: {e}")

if st.session_state.get("demo_loaded"):
    demo = """DEMO ENGINEERING SYLLABUS — DIGITAL LOGIC DESIGN
Module 1: Number systems, Boolean algebra, logic gates, and Boolean expression simplification.
Module 2: Registers, shift registers, ripple counters, and synchronous counters.
A register is a group of flip-flops used to store binary information.
A shift register stores binary data and shifts it one position left or right on each clock pulse.
A ripple counter is an asynchronous counter in which the output of one flip-flop triggers the next flip-flop.
A synchronous counter uses a common clock signal for all flip-flops.
This is fictional demonstration content. Replace it with your institution's approved syllabus.
"""
    documents.append(("Demo_Digital_Logic_Syllabus.txt", demo))

chunks = []
for name, content in documents:
    chunks.extend(make_chunks(content, name))

# -------------------- Main layout --------------------
left, right = st.columns([1.65, 1])
with left:
    st.markdown("### 💬 Ask your course question")
    st.markdown('<p class="muted">Try: “Is synchronous counter in Module 2?” or “Explain a shift register simply.”</p>', unsafe_allow_html=True)
with right:
    if documents:
        st.markdown(f'<div class="info-card"><h3>📚 Knowledge base ready</h3><p>{len(documents)} document(s) · {len(chunks)} searchable passage(s)</p></div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="info-card"><h3>📂 No course files yet</h3><p>Upload a syllabus or load the demo syllabus from the sidebar.</p></div>', unsafe_allow_html=True)

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Type your question here…", disabled=not bool(chunks)):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Checking your course material…"):
            matches = retrieve(prompt, chunks)
            try:
                if api_key:
                    answer = ai_answer(prompt, matches, st.session_state.messages[:-1], api_key, model)
                    mode_note = "\n\n---\n*AI-generated using retrieved course evidence. Please verify important academic decisions with faculty.*"
                else:
                    answer = offline_answer(prompt, matches)
                    mode_note = "\n\n---\n*Demo retrieval mode. Add an OpenAI API key in the sidebar for conversational AI answers.*"
            except Exception as e:
                answer = offline_answer(prompt, matches)
                mode_note = f"\n\n---\n*AI request failed; showing document-retrieval fallback. Details: {str(e)[:220]}*"
            full_answer = answer + mode_note
            st.markdown(full_answer)
            if matches:
                with st.expander("🔎 View source passages used"):
                    for rank, (score, item) in enumerate(matches, 1):
                        st.markdown(f'<div class="source-card"><b>Source {rank}: {item["source"]}</b> · relevance {score}<br><br>{item["text"].replace(chr(10), "<br>")}</div>', unsafe_allow_html=True)
    st.session_state.messages.append({"role": "assistant", "content": full_answer})

if not chunks:
    st.info("To begin, upload a PDF, DOCX, or TXT course document, or select **Load demo syllabus** in the sidebar.")

with st.expander("ℹ️ About this assistant and its limitations"):
    st.write(
        "This prototype searches uploaded course documents, retrieves relevant passages, and can use an AI model "
        "to explain them in natural language. It cannot verify whether a document is the latest official version, "
        "read every scanned PDF, or replace faculty decisions. For ambiguous syllabus markings, exam scope, or "
        "conflicting documents, consult the course faculty."
    )
    st.write("Privacy: uploaded documents are processed in the app session. When AI mode is enabled, the question and retrieved passages are sent to the OpenAI API using the API key supplied by the app user.")
st.markdown('<p class="muted" style="text-align:center;margin-top:25px;">Campus Course Guidance Assistant · Built by Nandita Umesh Bhat · Student support, not an official academic authority</p>', unsafe_allow_html=True)
