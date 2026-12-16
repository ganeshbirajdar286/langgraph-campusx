from langgraph.graph import StateGraph ,START,END
from langgraph.checkpointer.memory import InMemorySaver
from dotenv import load_dotenv
from langchain_openai  import ChatOpenAI
from langchain_cores.messages.utils import trim_messages,count_token_approximately

load_dotenv()
model= ChatOpenAI()

MAX_TOKEN=150

def call_model(state:MessageState):

    # trims conversation history ->> last N message that fit within the token buget
    messages=trim_messages(
        state['messages'],
        strategy='last',
        token_count=count_token_approximately,
        max_token=MAX_TOKEN
    )

    ## in the call model first the state is send to trim_message and then the state is  send to model  . so if the length of token 
    # is greater then 150 the it keeps last message how length is equal to 150 in state   and the that state is send to model .
    # other message for state is ignore 


    print("current token count -->",count_token_approximately(messages=messages))

    for message in messages:
        print(messages.content)

    response =  model.invoke(messages)

    return {
        "messages":[response]
    }


builder = StateGraph(MessagesState)
builder.add_node("call_modal",call_model)
builder.add_edge(START,"call_model")
builder.add_edge("call_model",END)

checkpointer=InMemorySaver()
graph=builder.compile(checkpointer=checkpointer)


config={"configurable":{
    "thread_id":"1"
}}

result= graph.invoke(
    {"message":[{
        "role":"user","content":"hi,my name is ganesh"
    }]}
    ,config
)


result['messages'][-1].content
