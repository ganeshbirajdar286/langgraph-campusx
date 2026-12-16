from langgraph.graph import StateGraph ,START ,END
from typing import TypedDict,Annotated
from langchain_core.messages import Basemessage ,HumanMessage 
from langchain_openai import ChatOpenAI
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import InMemorySaver


## basemessage  is a class in langgraph which is inhertied by humanmessage ,aimessages ad type 
## add_message is reducer fuction is  use to add the message in state .. it is built by langgraph 
# it is recommeded to use add_message when we want to add str in list  
class ChatState(TypedDict):
    messages: Annotated[list[Basemessage], add_messages]


llm = ChatOpenAI()


def chat_node(state: ChatState):
    messages= state['messages']
    response=llm.invoke(messages)

    return {'messages':[response]}




graph= StateGraph(ChatState)

graph.add_node("chat_node",chat_node)
graph.add_edge(START,'chat_node')
graph.add_edge('chat_node',END)

checkpointer = InMemorySaver()

chatbot=graph.compile(checkpointer=checkpointer)
