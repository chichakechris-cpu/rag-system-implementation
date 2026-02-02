import ollama, pandas as pd
import numpy as np
from transformers import AutoTokenizer
import logging
from icecream import ic
import os
import time
from concurrent.futures import ThreadPoolExecutor
import cProfile
import pstats

profiler = cProfile.Profile()
profiler.enable()

def timer_decorator(func):
    def wrapper(*args, **kwargs):
         start_time = time.perf_counter()
         result = func(*args,**kwargs)
         end_time = time.perf_counter()
         logging.info(f"Function '{func.__name__}' took {end_time - start_time:.4f} seconds to complete")
         return result
    return wrapper

def process_document(args):
    idx,doc = args
    token_count = len(tokenizer.encode(doc))
    if token_count > 2030:
               summary = ollama.generate(model="myoproceedllama", prompt=f"Summarize the following document in 1500 words output only the summary text — no introductory phrases (for example, Here is a summary), commentary, or metadata. Start directly with the summary. {doc}")['response']
               logging.info(f"Document {idx} summarized (original tokens: {token_count})")
               return idx, summary, doc
    else:
                logging.info(f"Document {idx} within token limit ({token_count} tokens)")
                return idx, doc, None

@timer_decorator
def run_summarization_parallel(documents):
     with ThreadPoolExecutor(max_workers=5) as executor:
logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'        
)
logging.info("Starting RAG system with Ollama and Nomic Embed Text model")

csv_path= r"C:\Users\User\Downloads\metacritic_tv_shows.csv"

if not os.path.exists(csv_path):
    logging.error(f"CSV file not found at path: {csv_path}")
    exit(1)
else:
    logging.info(f"Loading CSV file from path: {csv_path}") 

df = pd.read_csv(csv_path,low_memory= False)
df = df.fillna("N/A")
ic(df.shape)
df.info()

selected_columns=['title', 'seasonCount', 'releaseDate', 'description', 'genres', 'rating',  'director', 'writer', 'top_cast']
df['document']= df[selected_columns].apply( lambda row: f"Title: {row['title']}, Description: {row['description']}, Cast: {row['top_cast']},Genre:{row['genres']},Writer:{row['writer']},Seasoncount:{row['seasonCount']},Rating:{row['rating']},ReleaseDate:{row['releaseDate']},Director:{row['director']}", axis=1)
documents= df['document'].tolist()
tokenizer = AutoTokenizer.from_pretrained("nomic-ai/nomic-embed-text-v1.5", trust_remote_code=True)
long_document_indices = []
long_document_docs = []
for idx, doc in enumerate(documents):
    token_count = len(tokenizer.encode(doc))
    if token_count > 2030:
        summary = ollama.generate(model="myollama",prompt=f"Sum marize the following document in 1500 words output only the summary text — no introductory phrases (for example, Here is a summary), commentary, or metadata. Start directly with the summary. {doc}")['response']
        documents[idx] = summary
        long_document_indices.append(idx)
        long_document_docs.append(doc)
        logging.info(f"Document {idx} summarized (original tokens: {token_count})")
    else:
        logging.info(f"Document {idx} within token limit ({token_count} tokens)")
try:
   batch_embeddings = ollama.embed(model="nomic-embed-text", input=documents)['embeddings']
except Exception as e:
    raise e

with open("long_documents.txt", "w") as f:
    f.write(f"Long documents found at indices: {long_document_indices}\n")
    f.write(f"Long documents found at indices: {long_document_docs}\n")
embeddings = batch_embeddings
query = "Detailed overviews of a classic war-themed dramedy set in Korea and a 90s family sitcom about a tool-show host"

query_embedding = ollama.embed(model = "nomic-embed-text", input= query)['embeddings'][0]

similarities = np.array([np.dot(query_embedding, emb) / (np.linalg.norm(query_embedding) * np.linalg.norm(emb)) for emb in embeddings])
top_k = 2
top_indices = np.argsort(similarities)[-top_k:][::-1]
print("\n=== Top Retrieved Documents ===")
for i, idx in enumerate(top_indices):
      print(f"Document {i+1} (Similarity: {similarities[idx]:.4f}):\n{documents[idx]}\n")

profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats('cumtime')
profiler.dump_stats('profile_results.prof')