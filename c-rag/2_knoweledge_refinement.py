from typing import List, TypedDict
import time
import re
from pydantic import BaseModel
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate

from langgraph.graph import StateGraph, START, END
from dotenv import load_dotenv

load_dotenv()

docs = (
    PyPDFLoader("./documents/book1.pdf").load() +
    PyPDFLoader("./documents/book2.pdf").load() +
    PyPDFLoader("./documents/book3.pdf").load()
)

# 2) Chunk
chunks = RecursiveCharacterTextSplitter(chunk_size=900, chunk_overlap=150).split_documents(docs)

# 3) Clean text to avoid UnicodeEncodeError (surrogates from PDF extraction)
for d in chunks:
    d.page_content = d.page_content.encode("utf-8", "ignore").decode("utf-8", "ignore")

# 3) Index (fresh collection each run)
embeddings = OpenAIEmbeddings(model='text-embedding-3-large')
vector_store = FAISS.from_documents(chunks, embeddings)
retriever = vector_store.as_retriever(search_type='similarity', search_kwargs={'k':4})


# 4) LLM + prompt
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

class State(TypedDict):
    question: str
    docs: List[Document]
    answer: str
    strips: List[str]  # output of decomposition
    kept_strip: list[str] # after filtering 
    refined_context: str 

def retrieve(state):
    q = state["question"]
    return {"docs": retriever.invoke(q)}


#---------------------------
# Sentence-level DECOMPOSER
#---------------------------

def decompose_to_sentences(text:str)->list[str]:
    text= re.sub(r"\s+"," ",text).strip()
    sentences=re.split(r"(?<=[.!?])\s+",text)
    return [s.strip() for  s in sentences if len(s.strip())>20]

#---------------------------------------
# FILTER (LLM judge)
#---------------------------------------

class keepORDrop(BaseModel):
    keep: bool

filter_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a strict relevance filter. \n"
"Return keep=true only if the sentence directly helps answer the question. \n"
"Use ONLY the sentence. Output JSON only.",
        ),
        (
            "human",
            "Question: {question}\n\nSentence:\n{sentence}"
        )
    ]
)

filter_chain = filter_prompt| llm.with_structure_output(keepORDrop)

#-------------------------------
# refining 
#-----------------------------------

def refine( state:State)-> State:
    q= state["question"]

    # combine retrieved docs into one context string
    context= "\n\n".join(d.page_content for d in  state["docs"]).strip()

    # 1) Decomposition: context -> sentence strips
    strips=decompose_to_sentences(context)

    # 2) filter: keep only relevent strips
    kept: List[str]=[]

    for s in strips:
        if filter_chain.invoke({'question':q,"sentence":s}).keep:
            kept.append(s)

    # 3) recompose : glue kept strips back together 
    refeined_context="\n".join(kept).strip()

    return{
        "strips":strips,
        "kept_strip":kept,
        "refined_context":refeined_context
    }

answer_prompt = ChatPromptTemplate.from_messages([

            ("system",
            "You are a helpful ML tutor. Answer ONLY using the provided refined bullets.\n"
            "If the bullets are empty or insufficient, say: 'I don't know based on the provided books.'"),

            ("human", "Question: {question}\n\nRefined context:\n{refined_context}"),

            ]

)

def generate(state: State) -> State:
    out = (answer_prompt | llm).invoke({"question": state["question"], "refined_context": state['refined_context']})
    return {"answer": out.content}


g = StateGraph(State)
g.add_node("retrieve", retrieve)
g.add_node("refine", refine)
g.add_node("generate", generate)

g.add_edge(START, "retrieve")
g.add_edge("retrieve", "refine")
g.add_edge("refine", "generate")
g.add_edge("generate", END)

app = g.compile()

res = app.invoke({
"question": "Explain the bias variance tradeoff",
"docs": [],
"strips": [],
"kept_strips": [],
"refined_context": "",
"answer": ""


})