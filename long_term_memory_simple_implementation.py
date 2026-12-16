## chat bot reading exiting memories

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.runnables import RunnableConfig
from langchain_core.message import SystemMessage,HumanMessage
from langgraph.graph import StateGraph,START,END,MessagesState
from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore

load_dotenv()

## create LTM store + seed memories (done Before running the graph )
store= InMemoryStore()

user_id="U1"

user_details=("user",user_id,"details")

store.put(user_details,"profile_1",{"data":"Name:Ganesh"})
store.put(user_details,"profile_2",{"data":"profession: teaches AI on youtube"})
store.put(user_details,"preference_1",{"data":"prefers concise answers"})
store.put(user_details,"preference_2",{"data":"likes examples in python"})
store.put(user_details,"project_1",{"data":"building MCP server "})


SYSTEM_PROMPT_TEMPLATE = """You are a helpful assistant with memory capabilities.
If user-specific memory is available, use it to personalize 
your responses based on what you know about the user.

Your goal is to provide relevant, friendly, and tailored 
assistance that reflects the user’s preferences, context, and past interactions.

If the user’s name or relevant personal context is available, always personalize your responses by:
    – Always Address the user by name (e.g., "Sure, Nitish...") when appropriate
    – Referencing known projects, tools, or preferences (e.g., "your MCP  server python based project")
    – Adjusting the tone to feel friendly, natural, and directly aimed at the user

Avoid generic phrasing when personalization is possible. For example, instead of "In TypeScript apps..." 
say "Since your project is built with TypeScript..."

Use personalization especially in:
    – Greetings and transitions
    – Help or guidance tailored to tools and frameworks the user uses
    – Follow-up messages that continue from past context

Always ensure that personalization is based only on known user details and not assumed.

In the end suggest 3 relevant further questions based on the current response and user profile

The user’s memory (which may be empty) is provided as: {user_details_content}
"""

llm=ChatOpenAI()

def chat_node(state:MessagesState,config:RunnableConfig,store:BaseStore):
    user_id=config["configurable"]["user_id"]

# read-only : fetch user details memory (no writes)
    user_details= ("user",user_id,"details")
    items= store.search(user_details)

## convert memory items into a string blob for {user_details_content}
# keep it dead simple  for teaching 

    if items:
        user_details_content="\n".join(f"-{it.value.get('data'," ")}" for it in items)
    else:
        user_details_content="" # prompt says it may be empty
    system_prompt=SYSTEM_PROMPT_TEMPLATE.format(
        user_details_content=user_details_content
    )

    system_msg=SystemMessage(content=system_prompt)
    response = llm.invoke([system_msg]+state['messages'])

    return {
        "messages":[response]
    }


builder =StateGraph(MessagesState)
builder.add_node("chat",chat_node)
builder.add_edge(START,"chat")
builder.add_edge("chat",END)

graph=builder.compile(store=store)

config={"configurable":{
    "user_id":"u1"
}}

result= graph.invoke({
    'messages':[
        {
            "role":"user","content":"Explain gen ai in simple terms"
        }
    ]
},config)

print(result["message"][-1].content)

# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
## chatbot creating new memories

import uuid
from typing import List
from pydantic import BaseModel ,Field

store = InMemoryStore()

extractor_llm=ChatOpenAI()

class MemoryDecision(BaseModel):
    should_write: bool =Field(description="whether  to store any memories")
    memories: List[str] = Field(default_factory=list,description="atomic user memories to store")

memory_extractor= extractor_llm.with_structured_output(MemoryDecision)

## GRAPH:-- START--> remember -->  END
#(create memories but does not use them to answer)

def remember_only_node(state:MessagesState,config:RunnableConfig,store:BaseStore):
    user_id=config["configurable"]["user_id"]
    namespace=("user",user_id,"details")
     # take last message  of state
    last_msg=state['messages'][-1].content
    # LLM decides what to store 
    decision: MemoryDecision = memory_extractor.invoke(
    [
        SystemMessage(
            content=(
                "Extract LONG-TERM memories from the user's message.\n"
                "Only store stable, user-specific info (identity, preferences, ongoing projects).\n"
                "Do NOT store transient info.\n"
                "Return should_write=false if nothing is worth storing.\n"
                "Each memory should be a short atomic sentence."
            )
        ),
        HumanMessage(content=last_msg),
    ]
    )
    ## write to store
    if decision.should_write:
        for men in decision.memories:
            store.put(namespace,str(uuid.uuid4()),{"data":men})

    ## important : we are not using memory ,not even responding with the llm.
    # we just return a fixed acknowledgemnt.
    return { "messages":
                [
                    {"role":"assistant",
                    "content":"noted"
                    
                    }
                ]
            }


builder= StateGraph(MessagesState)
builder.add_node("remember",remember_only_node)
builder.add_edge(START,"remember")
builder.add_edge("remember",END)

graph=builder.compile(store=store)

config={"configurable":{
    "user_id":"u1"
}}

result= graph.invoke({
    'messages':[
        {
            "role":"user","content":"hi my name is Ganesh"
        }
    ]
},config)

print(result)


# ----------------------------------------------------------------------------------------------------------------------------------------------------



#Chatbot Creating New Memories(without Duplication)

# ----------------------------
# 1) LTM store
# ----------------------------
store = InMemoryStore()
# ----------------------------
# 2) LLMs
#    - memory_llm: extracts candidate memories + tells if each is NEW (no duplicate_of needed)
# ----------------------------
memory_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

class MemoryItem(BaseModel):
    text: str = Field(description="Atomic user memory as a short sentence")
    is_new: bool = Field(description="True if this memory is NEW and should be stored. False if duplicate/already known.")

class MemoryDecision(BaseModel):
    should_write: bool = Field(description="Whether to store any memories")
    memories: List[MemoryItem] = Field(default_factory=list, description="Atomic user memories to store")

memory_extractor = memory_llm.with_structured_output(MemoryDecision)
MEMORY_PROMPT = """You are responsible for updating and maintaining accurate user memory.

CURRENT USER DETAILS (existing memories):
{user_details_content}

TASK:
- Review the user's latest message.
- Extract user-specific info worth storing long-term (identity, stable preferences, ongoing projects/goals).
- For each extracted item, set is_new=true ONLY if it adds NEW information compared to CURRENT USER DETAILS.
- If it is basically the same meaning as something already present, set is_new=false.
- Keep each memory as a short atomic sentence.
- No speculation; only facts stated by the user.
- If there is nothing memory-worthy, return an empty list.
"""

def chat_creates_memory_node(state: MessagesState, config: RunnableConfig, store: BaseStore):

    user_id = config["configurable"]["user_id"]

    namespace = ("user", user_id, "details")

    # A) Load existing memories
    existing_items = store.search(namespace)
    existing_texts = [it.value.get("data", "") for it in existing_items if it.value.get("data")]
    user_details_content = "\n".join(f"- {t}" for t in existing_texts) if existing_texts else "(empty)"

    # B) Latest user message
    last_text = state["messages"][-1]

    # C) LLM extracts memories + marks new vs duplicate
    decision: MemoryDecision = memory_extractor.invoke(
        [
            SystemMessage(content=MEMORY_PROMPT.format(user_details_content=user_details_content)),
            {"role": "user", "content": f"USER MESSAGE:\n{last_text}"},
        ]
    )

    # D) Store ONLY new memories
    if decision.should_write:
        for mem in decision.memories:
            if mem.is_new:
                store.put(namespace, str(uuid.uuid4()), {"data": mem.text})

    return {"messages": [{"role": "assistant", "content": "Noted."}]}

    # ----------------------------
# 4) Build graph: START -> chat -> END
# ----------------------------
builder = StateGraph(MessagesState)
builder.add_node("chat", chat_creates_memory_node)
builder.add_edge(START, "chat")
builder.add_edge("chat", END)

graph = builder.compile(store=store)

config = {"configurable": {"user_id": "u1"}}

r1 = graph.invoke({"messages": [{"role": "user", "content": "My name is Nitish"}]}, config)
print("Assistant:", r1["messages"][-1].content)

# Likely duplicate of the first memory -> is_new should be false -> saved=0
r2 = graph.invoke({"messages": [{"role": "user", "content": "I like Python for programming."}]}, config)
print("\nAssistant:", r2["messages"][-1].content)

for it in store.search(("user", "u1", "details")):
    print(it.value['data'])

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------


#Merged Workflow

# ----------------------------
# 1) LTM store (START EMPTY)
# ----------------------------
store = InMemoryStore()


# ----------------------------
# 2) System prompt
# ----------------------------
SYSTEM_PROMPT_TEMPLATE = """You are a helpful assistant with memory capabilities.
If user-specific memory is available, use it to personalize 
your responses based on what you know about the user.

Your goal is to provide relevant, friendly, and tailored 
assistance that reflects the user’s preferences, context, and past interactions.

If the user’s name or relevant personal context is available, always personalize your responses by:
    – Always Address the user by name (e.g., "Sure, Nitish...") when appropriate
    – Referencing known projects, tools, or preferences (e.g., "your MCP server python based project")
    – Adjusting the tone to feel friendly, natural, and directly aimed at the user

Avoid generic phrasing when personalization is possible.

Use personalization especially in:
    – Greetings and transitions
    – Help or guidance tailored to tools and frameworks the user uses
    – Follow-up messages that continue from past context

Always ensure that personalization is based only on known user details and not assumed.

In the end suggest 3 relevant further questions based on the current response and user profile

The user’s memory (which may be empty) is provided as: {user_details_content}
"""

# ----------------------------
# 3) Memory extraction LLM
# ----------------------------
memory_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)


class MemoryItem(BaseModel):
    text: str = Field(description="Atomic user memory")
    is_new: bool = Field(description="True if new, false if duplicate")

class MemoryDecision(BaseModel):
    should_write: bool
    memories: List[MemoryItem] = Field(default_factory=list)

memory_extractor = memory_llm.with_structured_output(MemoryDecision)

MEMORY_PROMPT = """You are responsible for updating and maintaining accurate user memory.

CURRENT USER DETAILS (existing memories):
{user_details_content}

TASK:
- Review the user's latest message.
- Extract user-specific info worth storing long-term (identity, stable preferences, ongoing projects/goals).
- For each extracted item, set is_new=true ONLY if it adds NEW information compared to CURRENT USER DETAILS.
- If it is basically the same meaning as something already present, set is_new=false.
- Keep each memory as a short atomic sentence.
- No speculation; only facts stated by the user.
- If there is nothing memory-worthy, return should_write=false and an empty list.
"""

# ----------------------------
# 4) Node 1: remember
# ----------------------------
def remember_node(state: MessagesState, config: RunnableConfig, *, store: BaseStore):
    user_id = config["configurable"]["user_id"]
    ns = ("user", user_id, "details")

    # existing memory
    items = store.search(ns)
    existing = "\n".join(it.value["data"] for it in items) if items else "(empty)"

    # last user message
    last_msg = state["messages"][-1].content

    decision: MemoryDecision = memory_extractor.invoke(
        [
            SystemMessage(content=MEMORY_PROMPT.format(user_details_content=existing)),
            {"role": "user", "content": last_msg},
        ]
    )

    if decision.should_write:
        for mem in decision.memories:
            if mem.is_new:
                store.put(ns, str(uuid.uuid4()), {"data": mem.text})

    return {}  # no message change

    # ----------------------------
# 5) Node 2: chat
# ----------------------------
chat_llm = ChatOpenAI(model="gpt-4o-mini")
def chat_node(state: MessagesState, config: RunnableConfig, *, store: BaseStore):
    user_id = config["configurable"]["user_id"]
    ns = ("user", user_id, "details")

    items = store.search(ns)
    user_details = "\n".join(it.value["data"] for it in items) if items else ""

    system_msg = SystemMessage(
        content=SYSTEM_PROMPT_TEMPLATE.format(
            user_details_content=user_details or "(empty)"
        )
    )

    response = chat_llm.invoke([system_msg] + state["messages"])
    return {"messages": [response]}


    # ----------------------------
# 6) Graph
# ----------------------------
builder = StateGraph(MessagesState)
builder.add_node("remember", remember_node)
builder.add_node("chat", chat_node)

builder.add_edge(START, "remember")
builder.add_edge("remember", "chat")
builder.add_edge("chat", END)

graph = builder.compile(store=store)


# ----------------------------
# 7) Demo
# ----------------------------
config = {"configurable": {"user_id": "u1"}}
result = graph.invoke({"messages": [{"role": "user", "content": "Hi, my name is Nitish"}]}, config)
result['messages'][-1].content

'Hi Nitish! It’s great to meet you. How can I assist you today?'
for it in store.search(("user", "u1", "details")):
    print(it.value["data"])
result = graph.invoke({"messages": [{"role": "user", "content": "I teach AI on YouTube"}]}, config)

print(result['messages'][-1].content)

# output
# That's great, Nitish! Teaching AI on YouTube must be really fulfilling. What topics do you cover in your videos? Are there any specific projects or concepts you find your audience is particularly interested in?

for it in store.search(("user", "u1", "details")):
    print(it.value["data"])

# output
# User's name is Nitish.
# Nitish teaches AI on YouTube.

result = graph.invoke({"messages": [{"role": "user", "content": "Explain GenAI simply"}]}, config)
print(result['messages'][-1].content)

#  output
# Sure, Nitish! Generative AI, often referred to as GenAI, is a type of artificial intelligence that can create new content based on the data it's trained on. This includes generating text, images, music, and even video. 

# Here's a simple breakdown:

# 1. **Learning from Examples:** GenAI is trained on vast amounts of data, learning the patterns, styles, and structures of the content it sees.

# 2. **Creating Content:** Once trained, it can generate new content that resembles what it learned. For example, it can write a story in a specific style, create artwork, or compose music.

# 3. **Applications:** It's used in various fields, from helping writers brainstorm ideas to producing artwork and even customer service chatbots that can engage with users in a conversational manner.

# If you're planning to teach this topic on your YouTube channel, emphasizing practical examples and real-world applications could be very engaging for your audience!

# Do you want to explore specific applications of GenAI, tools for using it, or perhaps the ethics involved?


for it in store.search(("user", "u1", "details")):
    print(it.value["data"])

#output
# User's name is Nitish.
# Nitish teaches AI on YouTube.
 