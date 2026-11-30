# Campus Course Guidance Assistant — AI Website

Created by **Nandita Umesh Bhat**.

This is a working Streamlit web application for a focused academic use case: answering student questions using uploaded course documents.

## What it does
- Upload approved syllabus/course files (PDF, DOCX, TXT).
- Ask questions in a chat interface.
- Retrieves relevant passages from the uploaded documents.
- With an OpenAI API key, uses an AI model to explain the retrieved evidence conversationally.
- Shows source passages so the student can verify answers.
- Falls back to document search if no API key is configured or an API request fails.
- Includes fictional demo syllabus content for testing the workflow.

## Run on your computer
Install Python 3.10+ first. In a terminal opened inside this folder, run:

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app opens at the local address printed by Streamlit (normally http://localhost:8501).

## Turn on AI mode
1. Create an OpenAI API key from the official API dashboard.
2. Run the app.
3. Paste your key into **OpenAI API key** in the left sidebar.
4. Ask a question. The app uses the OpenAI Responses API and the selected model to answer using retrieved course passages.

You can also configure Streamlit secrets for local or hosted use. Create `.streamlit/secrets.toml`:

```toml
OPENAI_API_KEY = "paste-your-key-here"
```

Never upload this file to GitHub. The included `.gitignore` excludes it.

API usage may incur charges according to your OpenAI API account and model pricing. ChatGPT subscriptions and API billing are separate.

## Publish as a public website
1. Create/sign in to GitHub and create a new private or public repository.
2. Upload `app.py`, `requirements.txt`, `sample_syllabus.txt`, and `.gitignore` (do not upload your API key).
3. Sign in to Streamlit Community Cloud with GitHub and create a new app from that repository.
4. In the app's **Settings → Secrets**, add:
   `OPENAI_API_KEY = "your-key"`
5. Deploy. Streamlit gives you a shareable website URL.

## Demo without an API key
Choose **Load demo syllabus** in the sidebar. Search/retrieval works without an API key. For full natural-language AI responses, configure an API key.

## Important limitations
- The demo syllabus is fictional and must be replaced with the correct approved syllabus for your subject/college.
- Scanned PDFs may need OCR before their text can be retrieved.
- AI can make mistakes. Check the source passages and ask faculty about ambiguous academic rules.
- When AI mode is enabled, the user's question and retrieved document passages are sent to the OpenAI API.
