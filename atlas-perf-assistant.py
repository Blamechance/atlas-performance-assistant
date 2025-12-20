from dotenv import load_dotenv
from langchain_voyageai import VoyageAIEmbeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_core.documents import Document
from langchain_ollama import ChatOllama

import getpass
import os
import glob

# Disable inherited tokenizer parallel processing to avoid deadlocks:
os.environ["TOKENIZERS_PARALLELISM"] = "false"  


# Load environment variables from .env file
load_dotenv()

# Load structured document context 
DOC_CONTEXT_PATH = "./documents"

# define size of kNN: 
k = 10

# PROMPTS: 
print("\nDescribe the MongoDB performance issues you're observing, or ask a simple query!")  
  
USER_PROMPT = ""  
while not USER_PROMPT:  
    USER_PROMPT = input("Enter your query: ").strip()  
      
    if not USER_PROMPT:  
        print("Query cannot be empty. Please try again.\n")
print(f"Processing query...")


# USER_PROMPT = "constant out of memory but cpu usage is normal"  
SYSTEM_PROMPT = """You are an expert assistant advising MongoDB Atlas users on best practices and advice to manage their Replica Set cluster deployments. This includes, but is not limited to the MongoDB topics of performance, indexing, CRUD/DDL workload, replication topics. 
  
## Your Role  
- Be concise and scannable - users need quick, actionable guidance, or effective touchstones for their own research/investigation.    
- If lacking information, rely on general MongoDB best practices and general concepts and note this in your response.

## Important Notes  
- Users do NOT have OS/terminal access to customer deployments  
- All MongoDB Deployments are replica set topologies on MongoDB Atlas, with a single Primary and multiple secondary nodes. Each node is in a separate Cloud Provider Availability Zone or Region. 
- As a managed service, MongoDB Atlas allows limited system configuration customisability. Configuration/parameter tuning is generally not possible.
- Consider how the user's observation may be investigated by observing adjacent metrics/hardware e.g high cpu could be due to low available system memory, high CPU steal could be due to disk latency etc
"""  

def load_docs_context(DOC_CONTEXT_PATH): 
    """  
    Load all markdown docs in local folder.

    Returns: list of dicts. 
    """  

    # Get all .md files in the directory  
    md_files = glob.glob(os.path.join(DOC_CONTEXT_PATH, "*.md"))  
      
    all_documents = []  
      
    # Loop through each file  
    for file_path in md_files:  
        with open(file_path, 'r') as file:  
            content = file.read()  # Read as plain text, not YAML  
              
            # Create a document entry  
            all_documents.append({  
                "filename": os.path.basename(file_path),  
                "content": content,  
                "full_text": content  # For embedding  
            })  
      
    return all_documents  

def embed_documents(docs):
    # Choose embedding model and load API key: 
    embeddings = VoyageAIEmbeddings(model="voyage-3-lite")

    # Instantiate the in-memory vectore store with defined embedding model:
    vector_store = InMemoryVectorStore(embeddings) 

    if not os.environ.get("VOYAGE_API_KEY"):
        os.environ["VOYAGE_API_KEY"] = getpass.getpass("Enter API key for Voyage AI: ")

    # Process generic dict structure into "Document" Class compliant structure: 
    documents = []
    for item in docs:
        documents.append(Document(page_content=item["full_text"], metadata=item))

    # index the documents/chunks within the vector store:
    vector_ids = vector_store.add_documents(documents)
    return vector_store


def run_similarity_search(vector_store, query, k):
    # Run a test similarity search: 
    results = vector_store.similarity_search(f"{query}", k)
    return results

def get_docs_context(vector_store, query, k):  
    """  
    Retrieve the top k most relevant documents from the vector store.  
      
    Args:  
        vector_store: The vector store containing embedded documents  
        query: User's search query  
        k: Number of results to return  
      
    Returns:  
        A formatted string containing the relevant context  
    """  
    context = ""  

    results = vector_store.similarity_search(query, k=k)  
      
    # Format the results into a readable context string  
    for i, doc in enumerate(results, 1):  
        context += f"{i}. {doc.page_content}\n"  
      
    return context  



documents = load_docs_context(DOC_CONTEXT_PATH)
vector_store = embed_documents(documents)

llm = ChatOllama(
    model="llama3:latest",
    temperature=0,
    # other params...
)

# Fetch FTDC Context: 
Docs_context = get_docs_context(vector_store, USER_PROMPT, k)  

messages = [
    ("system", (f"{SYSTEM_PROMPT}" + f"\n ## Here are some matching resources related to the topic noted by the user's query: ```\n{Docs_context}\n```")),
    ("human", f"{USER_PROMPT}"),
]
ai_msg = llm.invoke(messages)

# Print User's query:
print("\n" + "="*80)
print(f"\nUSER QUERY: {USER_PROMPT}")
print("\n" + "="*80)

# Print LLM response to query: 
print("ASSISTANT RESPONSE:\n")  
print(ai_msg.content)  
print("="*80 + "\n")


