import ollama, pandas as pd
import numpy as np

df = pd.read_csv(r"C:\Users\User\Downloads\metacritic_tv_shows.csv",low_memory= False)

print(df.columns.tolist())

selected_columns=['title', 'seasonCount', 'releaseDate', 'description', 'genres', 'rating',  'director', 'writer', 'top_cast']
df['document']= df[selected_columns].apply( lambda row: f"Title: {row['title']}, Description: {row['description']}, Cast: {row['top_cast']},Genre:{row['genres']},Writer:{row['writer']},Seasoncount:{row['seasonCount']},Rating:{row['rating']},ReleaseDate:{row['releaseDate']},Director:{row['director']}", axis=1)
print(df['document'].head(15))
documents= df['document'].head(15).tolist()
embeddings = ollama.embed(model = "nomic-embed-text", input= documents)['embeddings']
query = "A show about nature and the ocean"

query_embedding = ollama.embed(model = "nomic-embed-text", input= query)['embeddings'][0]

similarities = np.array([np.dot(query_embedding, emb) / (np.linalg.norm(query_embedding) * np.linalg.norm(emb)) for emb in embeddings])
top_k = 2
top_indices = np.argsort(similarities)[-top_k:][::-1]
print("\n=== Top Retrieved Documents ===")
for i, idx in enumerate(top_indices):
      print(f"Document {i+1} (Similarity: {similarities[idx]:.4f}):\n{documents[idx]}\n")