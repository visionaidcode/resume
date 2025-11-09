from flask import Flask, render_template, request
from resume_project import process_pdfs, create_query_embedding, vector_search, build_context, call_llm

app = Flask(__name__)

@app.route("/", methods=["GET", "POST"])
def index():
    answer = None
    query = None
    context = None  # Initialize here to avoid NameError

    if request.method == "POST":
        query = request.form.get("query", "").strip()

        if not query:
            answer = "Please enter a question to search."
        else:
            # Step 1: Embed the query
            query_emb = create_query_embedding(query)

            # Step 2: Perform vector search
            results = vector_search(query_emb, k=3)

            if not results:
                answer = "No relevant information found in the resumes."
            else:
                # Step 3: Build context from search results
                context = build_context(results)

                # Step 4: Ask LLM to generate the final answer
                answer = call_llm(query, context)

    return render_template("index.html", answer=answer, query=query, context=context)

if __name__ == '__main__':
    app.run(debug=True, use_reloader=False)
