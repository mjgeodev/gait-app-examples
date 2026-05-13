import chainlit as cl
from sentence_transformers import SentenceTransformer
from sentence_transformers.util import dot_score, semantic_search
from unstructured.partition.pdf import partition_pdf

from gait import Agent, Dialog

CHUNK_MAX_CHARACTERS = 1000
CHUNK_OVERLAP = 100

embedding_model = SentenceTransformer(
    model_name_or_path="all-mpnet-base-v2",
)
agent = Agent(model="azure/gpt-4.1", temperature=1.0)
state = {}


@cl.on_chat_start
async def start():
    state["dialog"] = Dialog.instance()

    """Initialize the chat session."""
    await cl.Message(
        content="Welcome to GeoAgent RAG on PDF.",
        author="System"
    ).send()

    # Request file upload
    files = await cl.AskFileMessage(
        content="Please upload PDF files (you can upload multiple files):",
        accept=["application/pdf"],
        max_files=10,
        timeout=300,
    ).send()

    if not files:
        await cl.Message(
            content="No files uploaded. Please restart and upload PDF files.",
            author="System"
        ).send()
        return

    # Process uploaded files
    processing_msg = await cl.Message(
        content="Processing uploaded PDF files... This may take a few moments.",
        author="System"
    ).send()

    chunks = []
    processed = 0
    for file in files:
        try:
            print(file.path, file.name)
            pdf_elements = partition_pdf(
                filename=file.path,
                # strategy="hi_res",  # Use high-res strategy for better accuracy
                infer_table_structure=False,
                extract_images_in_pdf=False,
                chunking_strategy="by_title",
                max_characters=CHUNK_MAX_CHARACTERS,
                combine_text_under_n_chars=CHUNK_OVERLAP,
                overlap=CHUNK_OVERLAP,
            )
            for index, element in enumerate(pdf_elements):
                chunks.append(
                    {
                        "text": element.text,
                        "meta": {
                            "filename": element.metadata.filename,
                            "page_number": element.metadata.page_number,
                        },
                    }
                )
            processed += 1
        except Exception as e:
            await cl.Message(
                content=f"Error processing {file.name}: {str(e)}",
                author="System"
            ).send()

    corpus = [chunk["text"] for chunk in chunks]
    corpus_embeddings = embedding_model.encode(
        corpus,
        device=embedding_model.device,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    state["corpus"] = corpus
    state["corpus_embeddings"] = corpus_embeddings
    # Update processing message
    processing_msg.content = f"Successfully processed {processed} PDF files."
    await processing_msg.update()


@cl.on_message
async def main(
        message: cl.Message,
):
    try:
        # Show thinking indicator
        thinking_msg = await cl.Message(
            content="Searching through documents and generating answer...",
            author="System"
        ).send()
        question = message.content
        queries = [question]
        query_embeddings = embedding_model.encode(
            queries,
            device=embedding_model.device,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        results_dot = semantic_search(
            query_embeddings,
            state["corpus_embeddings"],
            score_function=dot_score,
            top_k=5,
        )
        corpus = state["corpus"]
        context = []
        for i, query in enumerate(queries):
            for hit in results_dot[i]:
                context.append(
                    f"## Similarity Score: {hit['score']:.4f}\n## Text:\n{corpus[hit['corpus_id']]}"
                )
        context = "\n".join(context)
        prompt = f"""Based on the following context:
        {context}
        
        Please answer the following question:
        {question}
        
        Answer:"""
        resp = agent(prompt)
        thinking_msg.content = resp.content
    except Exception as e:
        thinking_msg.content = f"Error processing your question: {str(e)}"
    finally:
        await thinking_msg.update()

# @cl.on_stop
# def on_stop():
#     """Cleanup when chat stops"""
#     print("Chat session ended")


# if __name__ == "__main__":
#     # Run the Chainlit app
#     cl.run(
#         host="localhost",
#         port=8080,
#         debug=True
#     )
