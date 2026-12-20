# C-RAG (corrective RAG)

1) what was the issues in RAG so we made C-RAG ?<br>
   the  rag belives on the docs retrieved  by the retriver bindly and if the user uploaded docs and query has huge diff then the rag will use it parametric knowledge to and that  query by chnage the llm ans the  wrong result for the query . to  overcome this problem we use C-RAG .


# C-RAG working 
![alt text](images/image.png)


in C-RAG the docs retrieved for retriever are first send to a model that model decided the retrived docs are usefull or not.
## the model use decision on the three parameters
![alt text](images/image-2.png)
1) correct  
2) incorrect
3) ambiguous

## Correct phase 
in the the docs retrived for retriver are send for knowledge refinement process 
![alt text](images/image-3.png)
1) consider the  x is as  question 
2) d as document retrieved form the  retriver 

 ## This is decomposes  process 
![alt text](images/image-4.png)

1)  the each sentence is divded into a single strip .
2) each strip is send to filter (model(google-t5/t5-large) ) 
  ## Filter process
 ![alt text](images/image-5.png)
  in this phases the query and each strip is compared the correct strip are only sended 

 ## Recompose process
![alt text](images/image-7.png)
   in this the both strip are combined together and send to rag model
  
  ## the graph for correct phase 
  ![alt text](images/image-11.png)
 
# -----------------------------------------------------------------------------------------------------------------------------------------------------

##  Incorrect phase
 if the retrived doc are not match with qureies  then model uses the web search for the answe the qurey 

 see there is not neccessary that data comming for the web serach the data is complete right . so we convert the data in docs and send to refine stage same as the coorect phase 

  1) docs are convert into strip and send to filter   and same process as correct phase 

  2) another important things the user can enter a vague query and if model on understand properly the query then the  result can be wrong 

  3) so can  do additional stage. we will use a annthoer  modle to reframe the sentence and then send to another moodel for analyses . this step is called as "Query rewrite"
  ![alt text](images/image-12.png)
![alt text](images/image-13.png)

# -----------------------------------------------------------------------------------------------------------------------------------------------------


## Ambiguous phase
 if some docs are relevant and some are not relevant then the not relevant docs data are taken for web search and the relevant docs and websearch result both are send as the context to model for purporming the rag application

 1) as the doc return for the modle after score then the score are not below the lower thresod and above then the upper thresod . so the docs return are used + the web searching  is take place and combining the the doc data and web search and send this cotext to model for ans 
 ![alt text](images/image-15.png)

 ![alt text](images/image-16.png)

# -----------------------------------------------------------------------------------------------------------------------------------------------------

![alt text](images/image-8.png)

consider two value 
1) lower thresod
2) high thresod

1) for correct phase 
 one of the atleast 1 doc should be > then upper thresod
![alt text](images/image-9.png)
  this eg :- d1  has 0.8 which is greater then upper thresod . but for generation is use the doc how value are > lower thresod. in this doc 1 and 2 will be use 

2) for incorrect phase
 if all of the doc source <  lower threasod 

3) for ambiguous phase
  all the doc score should be betweeen upper and lower thresod 
 

