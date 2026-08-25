# import os
# import tempfile
# from langchain_chroma import Chroma
# import streamlit as st
# from langchain_text_splitters import RecursiveCharacterTextSplitter

# from resume_processor import (
#     CHROMA_DIRECTORY,
#     COLLECTION_NAME,
#     analyze_resume,
#     get_vectorstore,
#     load_resume,
#     run_self_query_retriever,
#     store_to_vectorstore,
# )
# from resume_processor import CHAT_MODEL, llm

# st.sidebar.write("Runtime model:", CHAT_MODEL)
# st.sidebar.write("Runtime class:", type(llm).__name__)

# # =========================================================
# # Page configuration
# # =========================================================
# st.set_page_config(
#     page_title="AI Resume Screener",
#     page_icon="📄",
#     layout="wide",
# )

# st.title("📄 AI Resume Screener")

# st.markdown(
#     """
#     Upload a resume, compare it with a job description, and save it
#     to a persistent Chroma vector database for future semantic searches.
#     """
# )


# # =========================================================
# # Input section
# # =========================================================
# col1, col2 = st.columns(2)

# with col1:
#     uploaded_file = st.file_uploader(
#         "📂 Upload Resume",
#         type=["pdf", "docx", "txt"],
#         help="Supported formats: PDF, DOCX, and TXT.",
#     )

# with col2:
#     job_description = st.text_area(
#         "📋 Paste Job Description",
#         height=220,
#         placeholder="Paste the complete job description here...",
#     )


# # =========================================================
# # Analyze and store resume
# # =========================================================
# if st.button(
#     "🔍 Analyze & Store",
#     type="primary",
#     use_container_width=True,
# ):
#     if uploaded_file is None:
#         st.warning("Please upload a resume file.")

#     elif not job_description.strip():
#         st.warning("Please paste a job description.")

#     else:
#         temp_path = None

#         try:
#             # Preserve the original extension so the correct loader
#             # can identify the file type.
#             file_extension = os.path.splitext(uploaded_file.name)[1].lower()

#             with tempfile.NamedTemporaryFile(
#                 mode="wb",
#                 delete=False,
#                 suffix=file_extension,
#             ) as temp_file:
#                 temp_file.write(uploaded_file.getbuffer())
#                 temp_path = temp_file.name

#             # -------------------------------------------------
#             # Load resume
#             # -------------------------------------------------
#             with st.spinner("📖 Loading resume..."):
#                 documents = load_resume(temp_path)

#             if not documents:
#                 raise ValueError(
#                     "No text could be extracted from the uploaded resume."
#                 )

#             # Replace the temporary filename in metadata with the
#             # original uploaded filename.
#             for document in documents:
#                 document.metadata["source"] = uploaded_file.name
#                 document.metadata["file_name"] = uploaded_file.name
#                 document.metadata["file_type"] = file_extension

#             # -------------------------------------------------
#             # Analyze using Groq
#             # -------------------------------------------------
#             with st.spinner("🤖 Analyzing resume with Groq..."):
#                 analysis_report = analyze_resume(
#                     documents,
#                     job_description.strip(),
#                 )

#             # -------------------------------------------------
#             # Split and store in Chroma
#             # -------------------------------------------------
#             with st.spinner("💾 Storing resume in Chroma..."):
#                 splitter = RecursiveCharacterTextSplitter(
#                     chunk_size=1000,
#                     chunk_overlap=200,
#                 )

#                 chunks = splitter.split_documents(documents)

#                 if not chunks:
#                     raise ValueError(
#                         "The resume could not be divided into text chunks."
#                     )

#                 vectorstore = store_to_vectorstore(chunks)

#             st.success(
#                 "✅ Resume analyzed and stored successfully."
#             )

#             st.subheader("📊 Analysis Report")
#             st.markdown(analysis_report)

#             with st.expander("Resume processing details"):
#                 st.write(f"**File:** {uploaded_file.name}")
#                 st.write(f"**Documents loaded:** {len(documents)}")
#                 st.write(f"**Chunks stored:** {len(chunks)}")
#                 st.write(f"**Chroma folder:** `{CHROMA_DIRECTORY}`")
#                 st.write(f"**Collection:** `{COLLECTION_NAME}`")

#         except Exception as error:
#             st.error(f"❌ Error: {error}")

#         finally:
#             if temp_path and os.path.exists(temp_path):
#                 try:
#                     os.remove(temp_path)
#                 except OSError:
#                     pass


# # =========================================================
# # Smart search section
# # =========================================================
# st.divider()
# st.subheader("🔎 Smart Search Over Stored Resumes")

# search_query = st.text_input(
#     "Search stored resumes",
#     placeholder=(
#         "Example: Python developer with healthcare and Power BI experience"
#     ),
# )

# if st.button(
#     "🚀 Run Smart Search",
#     use_container_width=True,
# ):
#     if not search_query.strip():
#         st.warning("Please enter a search query.")

#     elif not os.path.exists(CHROMA_DIRECTORY):
#         st.warning(
#             "The Chroma database does not exist yet. "
#             "Upload a resume and click Analyze & Store first."
#         )

#     else:
#         try:
#             with st.spinner("🔍 Searching stored resumes..."):
#                 # Uses the same embedding model, collection name,
#                 # and Chroma folder defined in resume_processor.py.
#                 vectorstore = get_vectorstore()

#                 results = run_self_query_retriever(
#                     vectorstore,
#                     search_query.strip(),
#                 )

#             if results:
#                 st.success(
#                     f"✅ Found {len(results)} relevant result(s)."
#                 )

#                 for index, document in enumerate(
#                     results,
#                     start=1,
#                 ):
#                     source = document.metadata.get(
#                         "source",
#                         document.metadata.get(
#                             "file_name",
#                             "Unknown resume",
#                         ),
#                     )

#                     with st.expander(
#                         f"Result {index} — {source}"
#                     ):
#                         st.write(document.page_content)

#                         chunk_number = document.metadata.get(
#                             "chunk_number"
#                         )

#                         file_type = document.metadata.get(
#                             "file_type"
#                         )

#                         if chunk_number is not None:
#                             st.caption(
#                                 f"Chunk: {chunk_number}"
#                             )

#                         if file_type:
#                             st.caption(
#                                 f"File type: {file_type}"
#                             )

#             else:
#                 st.info("No relevant resumes were found.")

#         except Exception as error:
#             st.error(
#                 f"❌ Error during search: {error}"
#             )


# # =========================================================
# # Sidebar
# # =========================================================
# with st.sidebar:
#     st.header("Application Status")

#     st.write("**Chat model**")
#     # st.code("Groq: llama-3.3-70b-versatile")
#     st.code('Groq: model="openai/gpt-oss-120b"')

#     st.write("**Embedding model**")
#     st.code("Google: gemini-embedding-001")

#     st.write("**Vector database**")
#     st.code("Chroma")

#     st.markdown("---")

#     if os.path.exists(CHROMA_DIRECTORY):
#         st.success("Chroma store exists")
#         st.code(CHROMA_DIRECTORY)
#     else:
#         st.info(
#             "The Chroma store will be created after the first "
#             "resume is successfully stored."
#         )

#     st.markdown("---")
#     st.caption("AI Resume Screener")
    
    
    
#     # uv run python -m streamlit run app.py



import os
import tempfile

import streamlit as st
from langchain_text_splitters import RecursiveCharacterTextSplitter

from resume_processor import (
    CHAT_MODEL,
    CHROMA_DIRECTORY,
    COLLECTION_NAME,
    EMBEDDING_MODEL,
    analyze_resume,
    get_vectorstore,
    load_resume,
    llm,
    run_self_query_retriever,
    store_to_vectorstore,
)


# =========================================================
# Page configuration - must be the first Streamlit command
# =========================================================
st.set_page_config(
    page_title="AI Resume Screener",
    layout="wide",
)

st.title("AI Resume Screener")

st.markdown(
    """
    Upload a resume, compare it with a job description, and save it
    to a persistent Chroma vector database for future semantic searches.
    """
)


# =========================================================
# Input section
# =========================================================
col1, col2 = st.columns(2)

with col1:
    uploaded_file = st.file_uploader(
        "Upload Resume",
        type=["pdf", "docx", "txt"],
        help="Supported formats: PDF, DOCX, and TXT.",
    )

with col2:
    job_description = st.text_area(
        "Paste Job Description",
        height=220,
        placeholder="Paste the complete job description here...",
    )


# =========================================================
# Analyze and store resume
# =========================================================
if st.button(
    "Analyze & Store",
    type="primary",
    use_container_width=True,
):
    if uploaded_file is None:
        st.warning("Please upload a resume file.")

    elif not job_description.strip():
        st.warning("Please paste a job description.")

    else:
        temp_path = None

        try:
            # Preserve the original file extension so the correct
            # document loader can identify the uploaded file.
            file_extension = os.path.splitext(
                uploaded_file.name
            )[1].lower()

            with tempfile.NamedTemporaryFile(
                mode="wb",
                delete=False,
                suffix=file_extension,
            ) as temp_file:
                temp_file.write(uploaded_file.getbuffer())
                temp_path = temp_file.name

            # Load the resume.
            with st.spinner("Loading resume..."):
                documents = load_resume(temp_path)

            if not documents:
                raise ValueError(
                    "No text could be extracted from the uploaded resume."
                )

            # Replace the temporary filename in the metadata with
            # the original uploaded filename.
            for document in documents:
                document.metadata["source"] = uploaded_file.name
                document.metadata["file_name"] = uploaded_file.name
                document.metadata["file_type"] = file_extension

            # Analyze the resume against the job description.
            with st.spinner(
                f"Analyzing resume with {CHAT_MODEL}..."
            ):
                analysis_report = analyze_resume(
                    documents,
                    job_description.strip(),
                )

            # Split and store the resume in Chroma.
            with st.spinner("Storing resume in Chroma..."):
                splitter = RecursiveCharacterTextSplitter(
                    chunk_size=1000,
                    chunk_overlap=200,
                )

                chunks = splitter.split_documents(documents)

                if not chunks:
                    raise ValueError(
                        "The resume could not be divided into text chunks."
                    )

                store_to_vectorstore(chunks)

            st.success(
                "Resume analyzed and stored successfully."
            )

            st.subheader("Analysis Report")
            st.markdown(analysis_report)

            with st.expander("Resume processing details"):
                st.write(f"**File:** {uploaded_file.name}")
                st.write(
                    f"**Documents loaded:** {len(documents)}"
                )
                st.write(f"**Chunks stored:** {len(chunks)}")
                st.write(
                    f"**Chroma folder:** `{CHROMA_DIRECTORY}`"
                )
                st.write(
                    f"**Collection:** `{COLLECTION_NAME}`"
                )

        except Exception as error:
            st.error(f"Error: {error}")

        finally:
            # Remove the temporary uploaded file.
            if temp_path and os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except OSError:
                    pass


# =========================================================
# Smart search section
# =========================================================
st.divider()
st.subheader("Smart Search Over Stored Resumes")

search_query = st.text_input(
    "Search stored resumes",
    placeholder=(
        "Example: Python developer with healthcare "
        "and Power BI experience"
    ),
)

if st.button(
    "Run Smart Search",
    use_container_width=True,
):
    if not search_query.strip():
        st.warning("Please enter a search query.")

    elif not os.path.exists(CHROMA_DIRECTORY):
        st.warning(
            "The Chroma database does not exist yet. "
            "Upload a resume and click Analyze & Store first."
        )

    else:
        try:
            with st.spinner("Searching stored resumes..."):
                vectorstore = get_vectorstore()

                results = run_self_query_retriever(
                    vectorstore,
                    search_query.strip(),
                )

            if results:
                st.success(
                    f"Found {len(results)} relevant result(s)."
                )

                for index, document in enumerate(
                    results,
                    start=1,
                ):
                    source = document.metadata.get(
                        "source",
                        document.metadata.get(
                            "file_name",
                            "Unknown resume",
                        ),
                    )

                    with st.expander(
                        f"Result {index} - {source}"
                    ):
                        st.write(document.page_content)

                        chunk_number = document.metadata.get(
                            "chunk_number"
                        )
                        file_type = document.metadata.get(
                            "file_type"
                        )

                        if chunk_number is not None:
                            st.caption(
                                f"Chunk: {chunk_number}"
                            )

                        if file_type:
                            st.caption(
                                f"File type: {file_type}"
                            )

            else:
                st.info("No relevant resumes were found.")

        except Exception as error:
            st.error(
                f"Error during search: {error}"
            )


# =========================================================
# Sidebar
# =========================================================
with st.sidebar:
    st.header("Application Status")

    st.write("**Chat model**")
    st.code(f"Groq: {CHAT_MODEL}")

    st.write("**Runtime class**")
    st.code(type(llm).__name__)

    st.write("**Embedding model**")
    st.code(f"Google: {EMBEDDING_MODEL}")

    st.write("**Vector database**")
    st.code("Chroma")

    st.markdown("---")

    if os.path.exists(CHROMA_DIRECTORY):
        st.success("Chroma store exists")
        st.code(CHROMA_DIRECTORY)
    else:
        st.info(
            "The Chroma store will be created after the first "
            "resume is successfully stored."
        )

    st.markdown("---")
    st.caption("AI Resume Screener")
    
    
    
#     streamlit cache clear
# uv run python -m streamlit run app.py