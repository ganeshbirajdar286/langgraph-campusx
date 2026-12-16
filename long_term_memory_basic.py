from langgraph.store.memory import InMemoryStore


# creating a store
store= InMemoryStore()
# creating  a namespace 
namespace=("user","u1")  # this can be understand  as namespcae is like folder hows name is user and then there is folder inside the user folder i.e. u1

# creating memories

store.put(namespace,"1",{"data":"User like pizzza"})
store.put(namespace,"2",{"data":"user prefers dark mode"})

# createing another  namespace

namespace2=("user","u2")

# add memories
store.put(namespace2,"1",{"data":"User likes pasta"})
store.put(namespace2,"2",{"data":"user prefers grid style navigation"})


# retrieving memories
store.get(namespace,"1")


# retrieving all memories

items= store.search(namespace)
for item in items:
    print(item.value)


# semantic searching

from langchain_openai import OpenAIEmbeddings
from dotenv import load_dotenv

load_dotenv()

embedding_model=OpenAIEmbeddings(model="text-embedding-3-small")

store= InMemoryStore(index={'embed':embedding_model,'dims':1536})

namespace=('users','u1')

store.put(namespace,"1",{"data":"User prefers concise answers over long explanations"})
store.put(namespace,"2",{"data":"User like plaing free fire "})
store.put(namespace,"3",{"data":"User likes vada pav "})
store.put(namespace,"4",{"data":"User is devops+ai engg+full  stack  developer"})
store.put(namespace,"5",{"data":"User is free lananser"})
store.put(namespace,"6",{"data":"User work at ofs"})
store.put(namespace,"7",{"data":"User  name is Ganesh Birajdar"})

items = store.search(namespace,query="what is the user currently learning",limit=1)  # because of this limit is 1 it return 1 memories

for item in items:
    print(items.value)

 