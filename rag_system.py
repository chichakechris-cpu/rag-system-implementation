import ollama, pandas as pd
import numpy as np
from transformers import AutoTokenizer
import logging
from icecream import ic
import os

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
for idx, doc in enumerate(documents):
    token_count = len(tokenizer.encode(doc))
    if token_count > 2030:
        summary = ollama.generate(model="myollama",prompt=f"summarise this document in less than 1500 words {doc}")['response']
        documents[idx] = summary
        long_document_indices.append(idx)
        logging.info(f"Document {idx} summarized (original tokens: {token_count})")
    else:
        logging.info(f"Document {idx} within token limit ({token_count} tokens)")
try:
   batch_embeddings = ollama.embed(model="nomic-embed-text", input=documents)['embeddings']
except Exception as e:
    raise e

with open("long_documents.txt", "w") as f:
    f.write(f"Long documents found at indices: {long_document_indices}\n")
embeddings = batch_embeddings
query = "A show about nature and the ocean"

query_embedding = ollama.embed(model = "nomic-embed-text", input= query)['embeddings'][0]

similarities = np.array([np.dot(query_embedding, emb) / (np.linalg.norm(query_embedding) * np.linalg.norm(emb)) for emb in embeddings])
top_k = 2
top_indices = np.argsort(similarities)[-top_k:][::-1]
print("\n=== Top Retrieved Documents ===")
for i, idx in enumerate(top_indices):
      print(f"Document {i+1} (Similarity: {similarities[idx]:.4f}):\n{documents[idx]}\n")