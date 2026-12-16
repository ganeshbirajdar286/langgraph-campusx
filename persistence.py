from langgraph.graph import START,END,StateGraph
from typing import TypedDict
from langchain_openai import ChartOpenAI
from dotenv import load_dotenv
from langgraph.checkpoint.memory import InMemorySaver


load_dotenv()

llm=ChartOpenAI()

class JokeState(TypedDict):
    topic: str
    joke: str
    explanation: str


def generate_joke(state: JokeState):
    prompt=f"generate a jooke n the topic {state['topic']}"
    response = llm.invoke(prompt).content 
    return { 'joke':response}

def generte_explanation(state: JokeState):
    prompt = f"generate the explanation of  the joke { state['joke']}"
    response = llm.invoke(prompt).content
    return { 'explanation': response}

graph=StateGraph()

graph.add_node("generate_joke",generate_joke)
graph.add_node("generate_explanation",generte_explanation)

graph.add_edge(START,'generate_joke')
graph.add_edge('generate_joke','generte_explanation')
graph.add_edge('generte_explanation',END)

checkpointer = InMemorySaver()

workflow= graph.compile(checkpointer=checkpointer)

config1 = {"configurable":{"thread_id":"1"}}
workflow.invoke({'topic':'pizza'},config=config1)    # for fault tolerance  we will use None as input it wrk for the part at which it failed


workflow.get_state(config1)  # this return the finnal state of this  thread

list(workflow.get_state_history(config1)) # this show all the checkpoint value 

#### time  tavel :: this is uses for debug 

workflow.get_state({"configurable":{"thread_id":"1","checkpoint_id":"bcgwecyvf3u2f932ff23"}})

workflow.invoke({"configurable":{"thread_id":"1","checkpoint_id":"bcgwecyvf3u2f932ff23"}})


### updating state

workflow.update_state({{"configurable":{"thread_id":"1","checkpoint_id":"bcgwecyvf3u2f932ff23","checkpoint_ns":""}},{'topic':'samosa'}})  