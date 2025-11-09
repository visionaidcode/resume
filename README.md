VisionAid Resume Search — Quick Start Guide (Version 1)
Step 1 — Project purpose
This project provides an AI-powered resume search: it reads PDF resumes, creates vector embeddings, stores them in MongoDB Atlas, and answers natural-language queries by searching the stored embeddings and using an LLM to produce concise answers.
Step 2 — Project layout (recommended)
1. 
app.py — Flask web application (frontend + routes).
2. 
resume_project.py — core logic: PDF reading, chunking, embeddings, vector search, LLM call.
3. 
templates/index.html — accessible UI.
4. 
resumes/ — folder containing PDF resumes.
5. 
.env — environment variables.
6. 
requirements.txt — list of needed Python packages.
Step 3 — Dependencies to install
Install required Python packages for Flask, pymongo, OpenAI client, pdfplumber, and dotenv.
Use a Python virtual environment for safe dependency management.
Step 4 — Environment variables (.env)
Set the following items:
• OPENAI_API_KEY — your OpenAI API key
• MONGO_URI — MongoDB Atlas connection URI
• DATABASE_NAME — e.g., visionaid
• COLLECTION_NAME — e.g., resume_embeddings
• VECTOR_INDEX_NAME — e.g., vector_index
• EMBEDDING_MODEL — text-embedding-3-large
• LLM_MODEL — gpt-4o
• EMBEDDING_DIM — 3072 (for text-embedding-3-large)
Step 5 — Prepare resumes
Place all PDF resumes inside the resumes/ folder.
Ensure they contain selectable text (not scanned images).
If scanned, run OCR first.
Step 6 — Create Atlas vector index
In MongoDB Atlas:
• Create a vectorSearch index on the field “embedding”.
• Match numDimensions with your embedding model.
• Use cosine similarity for OpenAI embeddings.
Step 7 — Process resumes
Run resume_project.py to:
• Extract text from PDFs.
• Chunk large text into smaller sections.
• Generate embeddings using OpenAI.
• Insert documents into MongoDB with filename, chunk text, and embedding.
• Skip duplicates using file hash comparison.
Step 8 — Start the web app
Run app.py to launch the Flask interface.
It will:
• Embed the query.
• Search vectors in MongoDB.
• Use top chunks as context.
• Ask the LLM to produce an answer based only on that context.
Step 9 — Using the web UI
Type a question like:
What is Pradeep’s email?
The system returns a short, direct answer if found in any resume.
If no data matches, you will see:
No relevant information found in the resumes.
Step 10 — Accuracy improvements
• Use consistent models for indexing and querying.
• Chunk text between 1500–2500 characters for accuracy.
• Label fields clearly (Email:, Phone:) in the resume text.
• Reprocess embeddings if model or dimensions change.
Step 11 — Troubleshooting checklist
• Ensure environment variables load correctly.
• Verify the Atlas vector index name matches the environment variable.
• Confirm embedding arrays are numeric and have correct length.
• Check for empty text extraction or OCR issues if PDF is image-based.
• Print debug logs if vectorSearch returns nothing.
Step 12 — Accessibility
• The UI uses ARIA roles, proper labels, and aria-live for screen readers.
• The page is designed for clear navigation and keyboard accessibility.
Step 13 — Updating data
When new resumes are added:
Run resume_project.py again.
Duplicate files will be skipped automatically using stored file hashes.
Step 14 — Deployment
• Keep API keys and credentials secure.
• Allow network access in Atlas for your host IP.
• Monitor token and usage limits for OpenAI APIs.
• For large batches, schedule background processing instead of on-request embedding.
Step 15 — Future enhancements
• Add structured metadata (name, email, phone) for quick lookups.
• Add upload features in the UI.
• Improve LLM prompts for specific field extraction.
• Add alternative search options (keyword + vector).
• Deploy as a hosted cloud app for organization-wide use.
Step 16 — Version and collaboration note
This is Version 1 and created mainly for testing.
If it works well for everyone and meets all requirements, we will take it to the next level with more features and automation.
If you have any suggestions or improvements, please share them through our WhatsApp group so we can discuss and enhance this project together.
Thank you everyone for your support and contribution.