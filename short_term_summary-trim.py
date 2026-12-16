from langgraph.graph import StateGraph ,START,END , MessageState
from langgraph.checkpointer.memory import InMemorySaver
from dotenv import load_dotenv
from langchain_openai  import ChatOpenAI
from langchain.message import RemoveMessage ,HumanMessage

load_dotenv()

model=ChatOpenAI()

class ChatState(MessageState):
    summary:str


def chat_node(state:ChatState):
    messages=[]

    if state['summary']:
        messages.append({
            "role":"system",
            "content":f"coversation summary :\n\n{state['summary']}"
        })

    messages.extend(state['summary'])
    print(messages)

    response=model.invoke(messages)
    return {
        "messages":[response]
    }



def summarize_converssation(state:ChatState):
    exisiting_summary=state['summary']

    # build summarizationn present 
    if exisiting_summary:
        prompt={
            f""" Existing summary:{exisiting_summary}\n\n
extend the summarization using the new connversation above
"""
        }
    else: 
        prompt="summarize the converstation above"

    message_for_summary=state["messages"]+[HumanMessage(content=prompt)]

    response = model.invoke(message_for_summary)

    messade_to_delete=state["messages"][:-2]
    return{
        "summary":response.content,
        "messages":[RemoveMessage(id=m.id) for m in messade_to_delete],# this helps to deleet the starting 6 message fo the state 
    }


def should_summarize(state:ChatState):
    return len(state['messages']) >6

builder= StateGraph(ChatState)

builder.add_node("chat",chat_node)
builder.add_node("summarize",summarize_converssation)

builder.add_edge(START,"chat")
builder.add_conditional_edges(
    "chat",
    should_summarize,
    {
        True:"summarize",
        False:"__end__"
    }
)
builder.add_edge("summarize",END)

checkpointer=InMemorySaver()
graph=builder.compile(checkpointer=checkpointer)

config={"configurable":{
    "thread_id":"1"
}}

def run_turn(text:str):
    out=graph.invoke({"messages":[HumanMessage(content=text)],"summary":""})