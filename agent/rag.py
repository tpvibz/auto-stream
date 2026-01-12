import os
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain.chains import create_retrieval_chain
from dotenv import load_dotenv

load_dotenv()

# Define the knowledge base path
KB_PATH = "data/knowledge_base.md"

def create_rag_chain():
    # 1. Load Documents
    loader = TextLoader(KB_PATH)
    docs = loader.load()

    # 2. Split Documents
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50
    )
    chunks = splitter.split_documents(docs)

    # 3. Embeddings & Vector Store
    # We use a persistent local vector store for simplicity/speed in this demo
    embeddings = GoogleGenerativeAIEmbeddings(model="models/text-embedding-004")
    
    # Initialize Chroma (in-memory for this session or persistent)
    # For this assignment, re-creating it handles updates cleanly.
    vectorstore = Chroma.from_documents(
        documents=chunks, 
        embedding=embeddings,
        collection_name="autostream_kb"
    )
    
    retriever = vectorstore.as_retriever(search_kwargs={"k": 3})

    # 4. LLM
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0
    )

    # 5. Prompt with strict RAG instructions
    system_prompt = (
        "You are a sales assistant for AutoStream. "
        "Use ONLY the following context to answer the question. "
        "If the answer is not in the context, politely say you don't have that information. "
        "Do not make up features or prices.\n\n"
        "Context:\n{context}"
    )

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", system_prompt),
            ("human", "{input}"),
        ]
    )

    # 6. Chain
    question_answer_chain = create_stuff_documents_chain(llm, prompt)
    rag_pipeline = create_retrieval_chain(retriever, question_answer_chain)

    # Wrapper to return just the answer string
    def rag_answer(question: str) -> str:
        response = rag_pipeline.invoke({"input": question})
        return response["answer"]

    return rag_answer
