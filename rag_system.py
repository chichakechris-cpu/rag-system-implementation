import ollama, pandas as pd
import numpy as np
from transformers import AutoTokenizer
import logging
from icecream import ic
import os
import time
from concurrent.futures import ThreadPoolExecutor,as_completed
import cProfile
import pstats
import json

profiler = cProfile.Profile()
profiler.enable()
top_k = int(input("Enter the number of top documents to retrieve (K): "))
limit = int(input("Enter the number for limit of documents for the dataframe : "))
csv_path= r"C:\Users\User\Downloads\metacritic_tv_shows.csv"
"""def timer_decorator(func):
    def wrapper(*args, **kwargs):
         start_time = time.perf_counter()
         result = func(*args,**kwargs)
         end_time = time.perf_counter()
         logging.info(f"Function '{func.__name__}' took {end_time - start_time:.4f} seconds to complete")
         return result
    return wrapper"""

if not os.path.exists(csv_path):
    logging.error(f"CSV file not found at path: {csv_path}")
    exit(1)
else:
    logging.info(f"Loading CSV file from path: {csv_path}") 

df = pd.read_csv(csv_path,low_memory= False)
df = df.fillna("N/A")
ic(df.shape)
df.info()

def process_document(args):
    tokenizer = AutoTokenizer.from_pretrained("nomic-ai/nomic-embed-text-v1.5", trust_remote_code=True)
    idx,doc = args
    token_count = len(tokenizer.encode(doc))
    if token_count > 2030:
               summary = ollama.generate(model="myollama", prompt=f"Summarize the following document in 1500 words output only the summary text — no introductory phrases (for example, Here is a summary), commentary, or metadata. Start directly with the summary. {doc}")['response']
               logging.info(f"Document {idx} summarized (original tokens: {token_count})")
               return idx, summary, doc
    else:
                logging.info(f"Document {idx} within token limit ({token_count} tokens)")
                return idx, doc, None

def process_query(query_text, doc_embeddings, documents, k):
    query_embedding = ollama.embed(model="nomic-embed-text", input=query_text)['embeddings'][0]
    similarities = np.array([np.dot(query_embedding, emb) / (np.linalg.norm(query_embedding) * np.linalg.norm(emb)) for emb in doc_embeddings])
    top_indices = np.argsort(similarities)[-k:][::-1]
    return [documents[i] for i in top_indices]

def calculate_metrics(retrieved_indices, founddocswithmetadata, relevant_titles, k):
    found_titles = [doc['title'] for doc in founddocswithmetadata]
    matches = [t for t in found_titles if any(rt.lower() in t.lower() for rt in relevant_titles)]
    precision = len(matches) / k
    recall = len(matches) / len(relevant_titles)
    return precision, recall,matches,found_titles
    
#@timer_decorator
def run_summarization_parallel(documents):
     with ThreadPoolExecutor(max_workers=5) as executor:
          futures = {}
          for idx, doc in enumerate(documents):
               future = executor.submit(process_document,(idx,doc))
               futures[future] = idx
          for future in as_completed(futures):
               idx = futures[future]
               result = future.result()
               returned_id, doccontent, original = result
               if original is not None:
                    documents[returned_id] = doccontent
                    long_document_indices.append(idx)
                    long_document_docs.append(original)
     return documents
            

logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'        
)
logging.info("Starting RAG system with Ollama and Nomic Embed Text model")

def preparedocs(df, limit=1000):
    docs_with_metadata = []
    selected_columns=['title', 'seasonCount', 'releaseDate', 'description', 'genres', 'rating',  'director', 'writer', 'top_cast']
    df['document']= df[selected_columns].apply(lambda row: f"Title: {row['title']}, Description: {row['description']}, Cast: {row['top_cast']},Genre:{row['genres']},Writer:{row['writer']},Seasoncount:{row['seasonCount']},Rating:{row['rating']},ReleaseDate:{row['releaseDate']},Director:{row['director']}", axis=1)
    docs_with_metadata = df[['title','document']].head(limit).to_dict(orient='records')
    documents = [d['document'] for d in docs_with_metadata]
    return docs_with_metadata, documents

metadata_docs, documents = preparedocs(df, limit=limit)
documents = run_summarization_parallel(documents)

doc_embeddings = ollama.embed(model="nomic-embed-text", input=documents)['embeddings']

with open("rag_evaluation_detailed.json", "r") as d:
         data = json.load(d)
         test_queries = data['queries'][:5]
         for q in test_queries:
            correct_titles = [doc['title'] for doc in q['relevant_documents']]
            retrieved_docs = process_query(q['query'], doc_embeddings=doc_embeddings, documents=documents, k=top_k)
            precision, recall, matches, found_titles = calculate_metrics(retrieved_docs, metadata_docs, correct_titles, k=top_k)

long_document_indices = []
long_document_docs = []
run_summarization_parallel(documents)
with open("long_documents.txt", "w") as f:
    f.write(f"Long documents found at indices: {long_document_indices}\n")
    f.write(f"Long documents found at indices: {long_document_docs}\n")


profiler.disable()
