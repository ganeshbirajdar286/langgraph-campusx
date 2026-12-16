## this is first way of implementing subgraph 
## in this the state are isolate 

## in this subgraph is invoke using parent graph node 


from typing_extensions import  TypedDict
from langgraph.graph import StateGraph ,START,END
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

load_dotenv()


class SubState(TypedDict):
    input_text: str
    translate_text: str

subgraph_llm= ChatOpenAI()

def translate_text(state:SubState):
    prompt=f"""translate the  foollwing text  to  hindi . keep it nautural and clear. do not add exits content.
    text:{state['input_text']}""".strip()

    translate_text=subgraph_llm.invoke(prompt).content
    return {
        'translate_text':translate_text
    }


subgraph_builder = StateGraph(SubState)

subgraph_builder.add_node("translate_text",translate_text)

subgraph_builder.add_edge(START,"translate_text")
subgraph_builder.add_edge("translate_text",END)

subgraph=subgraph_builder.compile()

class ParentState(TypedDict):
    question: str
    answer_eng: str
    answer_hindi: str

parent_llm= ChatOpenAI()


def generate_answer(state:ParentState):
    answer= parent_llm.invoke(
        f""" You are a helpful assistant . answer clearly.\n\n Question:{state['question']}"""
    ).content

    return{
        'answer_eng':answer
    }


def translate_answer(state:ParentState):

    # call the subgraph
    result= subgraph.invoke({'input_text':state['answer_eng']})
    return ({
        'answer_hindi':result
    })


parent_builder= StateGraph(ParentState)

parent_builder.add_node("answer",generate_answer)
parent_builder.add_node("translate",translate_answer)

parent_builder.add_edge(START,"answer")
parent_builder.add_edge("answer","translate")
parent_builder.add_edge("translate",END)


graph=parent_builder.compile()

graph.invoke({
    'question':'what is question physics'
})