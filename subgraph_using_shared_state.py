## this is second way of implementing subgraph 
## in this the parent state is shared with subgraph


## in this subgraph is  use as node of parent graph 


from typing_extensions import  TypedDict
from langgraph.graph import StateGraph ,START,END
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

load_dotenv()

class ParentState(TypedDict):
    question: str
    answer_eng: str
    answer_hindi: str

parent_llm=ChatOpenAI()
subgraph_llm=ChatOpenAI()

def translate_text(state:ParentState):
    prompt=f"""translate the  foollwing text  to  hindi . keep it nautural and clear. do not add exits content.
    text:{state['answer_eng']}""".strip()

    translate_text=subgraph_llm.invoke(prompt).content
    return {
        'translate_text':translate_text
    }


subgraph_builder = StateGraph(ParentState)

subgraph_builder.add_node("translate_text",translate_text)

subgraph_builder.add_edge(START,"translate_text")
subgraph_builder.add_edge("translate_text",END)

subgraph=subgraph_builder.compile()



def generate_answer(state:ParentState):
    answer= parent_llm.invoke(
        f""" You are a helpful assistant . answer clearly.\n\n Question:{state['question']}"""
    ).content

    return{
        'answer_eng':answer
    }




parent_builder= StateGraph(ParentState)

parent_builder.add_node("answer",generate_answer)
parent_builder.add_node("translate",subgraph)

parent_builder.add_edge(START,"answer")
parent_builder.add_edge("answer","translate")
parent_builder.add_edge("translate",END)


graph=parent_builder.compile()

graph.invoke({
    'question':'what is question physics'
})