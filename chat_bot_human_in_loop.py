# backend.py

from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage,AnyMessage,AIMessage 
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph.message import add_messages
from langchain_core.tools import tool
from dotenv import load_dotenv
from langgraph.types import interrupt ,Command 

load_dotenv()

llm= ChatOpenAI()

class ChatState(TypedDict):
    messages:Annotated[list[BaseMessage],add_messages]

def chat_node(state: ChatState):

    decision =  interrupt({
        "type":"approval",
        "reason":"Model is about  to answer a user question",
        "question": state['messages'][-1].content,
        "instruction":" Approve this question? yes/no"
    })

    if decision["approved"] == "no":
        return { "messages": [AIMessage(content="Not approved.")]}
    else :
        response= llm.invoke(state["messages"])
        return { "messages": [response]}


builder = StateGraph(ChatState)
builder.add_node("chat",chat_node)
builder.add_edge(START,"chat")
builder.add_edge("chat",END)


checkpointer= MemorySaver()

app= builder.compile(checkpointer=checkpointer)

config={"configurable":{"thread_id":"8282"}}

initial_state={
        "messages":[
            ('user',"explain geadient descent in very simple terms")
        ]
    }

result= app.invoke(initial_state,config=config)

message=result['__interrupt__'][0].value

user_input =input(f"\n backend message -{message}\n approve this question ? (y/n)")

final_result =app.invoke(
    Command(resume={'approved':user_input}),
    config=config
)

print(final_result)