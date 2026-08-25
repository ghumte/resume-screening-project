# import os
# from pathlib import Path
# from typing import List

# from dotenv import load_dotenv

# from langchain_chroma import Chroma
# from langchain_classic.chains.query_constructor.schema import AttributeInfo
# from langchain_classic.retrievers.self_query.base import SelfQueryRetriever
# from langchain_community.document_loaders import (
#     Docx2txtLoader,
#     PyPDFLoader,
#     TextLoader,
# )
# from langchain_core.documents import Document
# from langchain_google_genai import GoogleGenerativeAIEmbeddings
# from langchain_groq import ChatGroq


# # =========================================================
# # Environment configuration
# # =========================================================
# load_dotenv()

# GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
# GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# if not GOOGLE_API_KEY:
#     raise ValueError(
#         "GOOGLE_API_KEY was not found. "
#         "Add GOOGLE_API_KEY=your_key to the .env file."
#     )

# if not GROQ_API_KEY:
#     raise ValueError(
#         "GROQ_API_KEY was not found. "
#         "Add GROQ_API_KEY=your_key to the .env file."
#     )


# # =========================================================
# # Application configuration
# # =========================================================
# CHROMA_DIRECTORY = "chroma_store"
# COLLECTION_NAME = "resume_collection"

# # Google is used only to create vector embeddings.
# EMBEDDING_MODEL = "models/gemini-embedding-001"

# # Groq is used for resume analysis and self-query generation.
# CHAT_MODEL = "llama-3.3-70b-versatile"


# # =========================================================
# # Model initialization
# # =========================================================
# embedding = GoogleGenerativeAIEmbeddings(
#     model=EMBEDDING_MODEL,
#     google_api_key=GOOGLE_API_KEY,
# )

# llm = ChatGroq(
#     model=CHAT_MODEL,
#     temperature=0.3,
#     api_key=GROQ_API_KEY,
# )


# # =========================================================
# # Load resume
# # =========================================================
# def load_resume(file_path: str) -> List[Document]:
#     """
#     Load a resume from PDF, DOCX, or TXT format.

#     Returns:
#         A list of LangChain Document objects.
#     """

#     path = Path(file_path)

#     if not path.exists():
#         raise FileNotFoundError(
#             f"Resume file was not found: {file_path}"
#         )

#     file_extension = path.suffix.lower()

#     if file_extension == ".pdf":
#         loader = PyPDFLoader(str(path))

#     elif file_extension == ".docx":
#         loader = Docx2txtLoader(str(path))

#     elif file_extension == ".txt":
#         loader = TextLoader(
#             str(path),
#             encoding="utf-8",
#             autodetect_encoding=True,
#         )

#     else:
#         raise ValueError(
#             "Unsupported file format. "
#             "Please upload a PDF, DOCX, or TXT file."
#         )

#     documents = loader.load()

#     if not documents:
#         raise ValueError(
#             "No content could be extracted from the resume."
#         )

#     for document in documents:
#         document.metadata["source"] = path.name
#         document.metadata["file_name"] = path.name
#         document.metadata["file_type"] = file_extension

#     return documents


# # =========================================================
# # Analyze resume against job description
# # =========================================================
# def analyze_resume(
#     docs: List[Document],
#     job_description: str,
# ) -> str:
#     """
#     Compare the complete resume with a job description using Groq.
#     """

#     if not docs:
#         raise ValueError(
#             "No resume documents were provided."
#         )

#     if not job_description or not job_description.strip():
#         raise ValueError(
#             "The job description cannot be empty."
#         )

#     resume_text = "\n\n".join(
#         document.page_content.strip()
#         for document in docs
#         if document.page_content.strip()
#     )

#     if not resume_text:
#         raise ValueError(
#             "The resume does not contain readable text."
#         )

#     prompt = f"""
# You are an experienced technical recruiter and resume-screening analyst.

# Compare the candidate's resume against the job description.

# Return one consolidated analysis in Markdown with the following sections:

# ## Overall Suitability Score
# Provide one score from 0 to 100 and briefly explain the score.

# ## Matching Skills
# List the candidate's skills that directly match the job requirements.

# ## Missing or Weak Skills
# List important job requirements that are absent or insufficiently demonstrated.

# ## Relevant Experience
# Summarize the candidate's most relevant professional experience.

# ## Relevant Education and Certifications
# Summarize relevant education, certifications, and training.

# ## Key Strengths
# List the candidate's strongest qualifications.

# ## Potential Concerns
# List gaps, unclear qualifications, or weaknesses.

# ## Final Recommendation
# Provide a neutral final assessment of the candidate's overall fit.

# Rules:
# - Use only the information contained in the resume.
# - Do not invent qualifications.
# - Distinguish confirmed experience from assumptions.
# - Do not consider protected personal characteristics.
# - Keep the response practical and recruiter-focused.

# JOB DESCRIPTION:

# {job_description.strip()}

# CANDIDATE RESUME:

# {resume_text}
# """

#     result = llm.invoke(prompt)

#     if not result or not result.content:
#         raise ValueError(
#             "Groq did not return a resume analysis."
#         )

#     return str(result.content)


# # =========================================================
# # Store resume chunks in Chroma
# # =========================================================
# def store_to_vectorstore(
#     text_chunks: List[Document],
#     persist_directory: str = CHROMA_DIRECTORY,
# ) -> Chroma:
#     """
#     Store resume chunks in a persistent Chroma vector database.
#     """

#     if not text_chunks:
#         raise ValueError(
#             "No resume chunks were provided for storage."
#         )

#     prepared_documents: List[Document] = []

#     for index, chunk in enumerate(text_chunks):
#         content = chunk.page_content.strip()

#         if not content:
#             continue

#         metadata = dict(chunk.metadata)

#         source = metadata.get(
#             "source",
#             metadata.get("file_name", "Unknown resume"),
#         )

#         metadata["source"] = source
#         metadata["file_name"] = metadata.get(
#             "file_name",
#             source,
#         )
#         metadata["file_type"] = metadata.get(
#             "file_type",
#             "",
#         )
#         metadata["chunk_number"] = index

#         # Optional metadata fields used by SelfQueryRetriever.
#         metadata["skills"] = metadata.get("skills", "")
#         metadata["experience"] = metadata.get(
#             "experience",
#             "",
#         )
#         metadata["education"] = metadata.get(
#             "education",
#             "",
#         )

#         prepared_documents.append(
#             Document(
#                 page_content=content,
#                 metadata=metadata,
#             )
#         )

#     if not prepared_documents:
#         raise ValueError(
#             "The resume chunks did not contain readable text."
#         )

#     vectorstore = Chroma(
#         collection_name=COLLECTION_NAME,
#         persist_directory=persist_directory,
#         embedding_function=embedding,
#     )

#     vectorstore.add_documents(prepared_documents)

#     return vectorstore


# # =========================================================
# # Open existing Chroma store
# # =========================================================
# def get_vectorstore(
#     persist_directory: str = CHROMA_DIRECTORY,
# ) -> Chroma:
#     """
#     Open the existing persistent Chroma collection.
#     """

#     if not os.path.exists(persist_directory):
#         raise FileNotFoundError(
#             f"The '{persist_directory}' folder does not exist yet. "
#             "Upload and store a resume first."
#         )

#     return Chroma(
#         collection_name=COLLECTION_NAME,
#         persist_directory=persist_directory,
#         embedding_function=embedding,
#     )


# # =========================================================
# # Search stored resumes
# # =========================================================
# def run_self_query_retriever(
#     chroma_store: Chroma,
#     search_query: str,
# ) -> List[Document]:
#     """
#     Search stored resumes.

#     SelfQueryRetriever is attempted first. If structured query generation
#     fails, the function falls back to standard Chroma similarity search.
#     """

#     if not search_query or not search_query.strip():
#         raise ValueError(
#             "The search query cannot be empty."
#         )

#     metadata_field_info = [
#         AttributeInfo(
#             name="source",
#             description="Original name of the resume file",
#             type="string",
#         ),
#         AttributeInfo(
#             name="file_name",
#             description="Name of the candidate resume file",
#             type="string",
#         ),
#         AttributeInfo(
#             name="file_type",
#             description="Resume file type such as PDF, DOCX, or TXT",
#             type="string",
#         ),
#         AttributeInfo(
#             name="skills",
#             description="Skills associated with the resume chunk",
#             type="string",
#         ),
#         AttributeInfo(
#             name="experience",
#             description="Professional experience associated with the resume",
#             type="string",
#         ),
#         AttributeInfo(
#             name="education",
#             description="Education associated with the resume",
#             type="string",
#         ),
#         AttributeInfo(
#             name="chunk_number",
#             description="Numeric position of the resume text chunk",
#             type="integer",
#         ),
#     ]

#     try:
#         retriever = SelfQueryRetriever.from_llm(
#             llm=llm,
#             vectorstore=chroma_store,
#             document_contents=(
#                 "Text extracted from candidate resumes, including skills, "
#                 "education, certifications, professional experience, and "
#                 "technical qualifications."
#             ),
#             metadata_field_info=metadata_field_info,
#             search_kwargs={"k": 5},
#             enable_limit=True,
#             verbose=False,
#         )

#         return retriever.invoke(
#             search_query.strip()
#         )

#     except Exception:
#         return chroma_store.similarity_search(
#             search_query.strip(),
#             k=5,
#         )

import os
from pathlib import Path
from typing import List

from dotenv import load_dotenv

from langchain_chroma import Chroma
from langchain_classic.chains.query_constructor.schema import AttributeInfo
from langchain_classic.retrievers.self_query.base import SelfQueryRetriever
from langchain_community.document_loaders import (
    Docx2txtLoader,
    PyPDFLoader,
    TextLoader,
)
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_groq import ChatGroq


# =========================================================
# Environment and model configuration
# =========================================================
load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-120b",
).strip()

if not GOOGLE_API_KEY:
    raise ValueError(
        "GOOGLE_API_KEY was not found. "
        "Add GOOGLE_API_KEY=your_key to the .env file."
    )

if not GROQ_API_KEY:
    raise ValueError(
        "GROQ_API_KEY was not found. "
        "Add GROQ_API_KEY=your_key to the .env file."
    )

if not GROQ_MODEL:
    raise ValueError(
        "GROQ_MODEL cannot be empty. "
        "Add GROQ_MODEL=openai/gpt-oss-120b to the .env file."
    )


# =========================================================
# Application configuration
# =========================================================
CHROMA_DIRECTORY = "chroma_store"
COLLECTION_NAME = "resume_collection"

# Google is used only to create vector embeddings.
EMBEDDING_MODEL = "models/gemini-embedding-001"

# Groq is used for resume analysis and self-query generation.
# The environment variable makes future model changes possible without
# modifying the application code.
CHAT_MODEL = GROQ_MODEL


# =========================================================
# Model initialization
# =========================================================
embedding = GoogleGenerativeAIEmbeddings(
    model=EMBEDDING_MODEL,
    google_api_key=GOOGLE_API_KEY,
)

llm = ChatGroq(
    model=CHAT_MODEL,
    temperature=0.3,
    api_key=GROQ_API_KEY,
)


# =========================================================
# Load resume
# =========================================================
def load_resume(file_path: str) -> List[Document]:
    """
    Load a resume from PDF, DOCX, or TXT format.

    Returns:
        A list of LangChain Document objects.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Resume file was not found: {file_path}"
        )

    file_extension = path.suffix.lower()

    if file_extension == ".pdf":
        loader = PyPDFLoader(str(path))

    elif file_extension == ".docx":
        loader = Docx2txtLoader(str(path))

    elif file_extension == ".txt":
        loader = TextLoader(
            str(path),
            encoding="utf-8",
            autodetect_encoding=True,
        )

    else:
        raise ValueError(
            "Unsupported file format. "
            "Please upload a PDF, DOCX, or TXT file."
        )

    documents = loader.load()

    if not documents:
        raise ValueError(
            "No content could be extracted from the resume."
        )

    for document in documents:
        document.metadata["source"] = path.name
        document.metadata["file_name"] = path.name
        document.metadata["file_type"] = file_extension

    return documents


# =========================================================
# Analyze resume against job description
# =========================================================
def analyze_resume(
    docs: List[Document],
    job_description: str,
) -> str:
    """
    Compare the complete resume with a job description using Groq.
    """

    if not docs:
        raise ValueError(
            "No resume documents were provided."
        )

    if not job_description or not job_description.strip():
        raise ValueError(
            "The job description cannot be empty."
        )

    resume_text = "\n\n".join(
        document.page_content.strip()
        for document in docs
        if document.page_content.strip()
    )

    if not resume_text:
        raise ValueError(
            "The resume does not contain readable text."
        )

    prompt = f"""
You are an experienced technical recruiter and resume-screening analyst.

Compare the candidate's resume against the job description.

Return one consolidated analysis in Markdown with the following sections:

## Overall Suitability Score
Provide one score from 0 to 100 and briefly explain the score.

## Matching Skills
List the candidate's skills that directly match the job requirements.

## Missing or Weak Skills
List important job requirements that are absent or insufficiently demonstrated.

## Relevant Experience
Summarize the candidate's most relevant professional experience.

## Relevant Education and Certifications
Summarize relevant education, certifications, and training.

## Key Strengths
List the candidate's strongest qualifications.

## Potential Concerns
List gaps, unclear qualifications, or weaknesses.

## Final Recommendation
Provide a neutral final assessment of the candidate's overall fit.

Rules:
- Use only the information contained in the resume.
- Do not invent qualifications.
- Distinguish confirmed experience from assumptions.
- Do not consider protected personal characteristics.
- Keep the response practical and recruiter-focused.

JOB DESCRIPTION:

{job_description.strip()}

CANDIDATE RESUME:

{resume_text}
"""

    result = llm.invoke(prompt)

    if not result or not result.content:
        raise ValueError(
            "Groq did not return a resume analysis."
        )

    return str(result.content)


# =========================================================
# Store resume chunks in Chroma
# =========================================================
def store_to_vectorstore(
    text_chunks: List[Document],
    persist_directory: str = CHROMA_DIRECTORY,
) -> Chroma:
    """
    Store resume chunks in a persistent Chroma vector database.
    """

    if not text_chunks:
        raise ValueError(
            "No resume chunks were provided for storage."
        )

    prepared_documents: List[Document] = []

    for index, chunk in enumerate(text_chunks):
        content = chunk.page_content.strip()

        if not content:
            continue

        metadata = dict(chunk.metadata)

        source = metadata.get(
            "source",
            metadata.get("file_name", "Unknown resume"),
        )

        metadata["source"] = source
        metadata["file_name"] = metadata.get(
            "file_name",
            source,
        )
        metadata["file_type"] = metadata.get(
            "file_type",
            "",
        )
        metadata["chunk_number"] = index

        # Optional metadata fields used by SelfQueryRetriever.
        metadata["skills"] = metadata.get("skills", "")
        metadata["experience"] = metadata.get(
            "experience",
            "",
        )
        metadata["education"] = metadata.get(
            "education",
            "",
        )

        prepared_documents.append(
            Document(
                page_content=content,
                metadata=metadata,
            )
        )

    if not prepared_documents:
        raise ValueError(
            "The resume chunks did not contain readable text."
        )

    vectorstore = Chroma(
        collection_name=COLLECTION_NAME,
        persist_directory=persist_directory,
        embedding_function=embedding,
    )

    vectorstore.add_documents(prepared_documents)

    return vectorstore


# =========================================================
# Open existing Chroma store
# =========================================================
def get_vectorstore(
    persist_directory: str = CHROMA_DIRECTORY,
) -> Chroma:
    """
    Open the existing persistent Chroma collection.
    """

    if not os.path.exists(persist_directory):
        raise FileNotFoundError(
            f"The '{persist_directory}' folder does not exist yet. "
            "Upload and store a resume first."
        )

    return Chroma(
        collection_name=COLLECTION_NAME,
        persist_directory=persist_directory,
        embedding_function=embedding,
    )


# =========================================================
# Search stored resumes
# =========================================================
def run_self_query_retriever(
    chroma_store: Chroma,
    search_query: str,
) -> List[Document]:
    """
    Search stored resumes.

    SelfQueryRetriever is attempted first. If structured query generation
    fails, the function falls back to standard Chroma similarity search.
    """

    if not search_query or not search_query.strip():
        raise ValueError(
            "The search query cannot be empty."
        )

    metadata_field_info = [
        AttributeInfo(
            name="source",
            description="Original name of the resume file",
            type="string",
        ),
        AttributeInfo(
            name="file_name",
            description="Name of the candidate resume file",
            type="string",
        ),
        AttributeInfo(
            name="file_type",
            description="Resume file type such as PDF, DOCX, or TXT",
            type="string",
        ),
        AttributeInfo(
            name="skills",
            description="Skills associated with the resume chunk",
            type="string",
        ),
        AttributeInfo(
            name="experience",
            description="Professional experience associated with the resume",
            type="string",
        ),
        AttributeInfo(
            name="education",
            description="Education associated with the resume",
            type="string",
        ),
        AttributeInfo(
            name="chunk_number",
            description="Numeric position of the resume text chunk",
            type="integer",
        ),
    ]

    try:
        retriever = SelfQueryRetriever.from_llm(
            llm=llm,
            vectorstore=chroma_store,
            document_contents=(
                "Text extracted from candidate resumes, including skills, "
                "education, certifications, professional experience, and "
                "technical qualifications."
            ),
            metadata_field_info=metadata_field_info,
            search_kwargs={"k": 5},
            enable_limit=True,
            verbose=False,
        )

        return retriever.invoke(
            search_query.strip()
        )

    except Exception:
        return chroma_store.similarity_search(
            search_query.strip(),
            k=5,
        )