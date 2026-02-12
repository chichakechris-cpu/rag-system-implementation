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

# Configure logging at module level
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),  # Console output
        logging.FileHandler('rag_system.log')  # File output
    ]
)
logger = logging.getLogger(__name__)

profiler = cProfile.Profile()
profiler.enable()
# top_k will be determined dynamically based on each query's relevant document count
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
print("start of the core program")
def process_document(args):
    tokenizer = AutoTokenizer.from_pretrained("nomic-ai/nomic-embed-text-v1.5", trust_remote_code=True)
    idx,doc = args
    token_count = len(tokenizer.encode(doc))
    if token_count > 2030:
               summary = ollama.generate(model="myollama", prompt=f"Summarize the following document in 1500 words output only the summary text — no introductory phrases (for example, Here is a summary), commentary, or metadata. Start directly with the summary. {doc}")['response']
               logger.info(f"Document {idx} summarized (original tokens: {token_count})")
               return idx, summary, doc
    else:
                logger.info(f"Document {idx} within token limit ({token_count} tokens)")
                return idx, doc, None

def process_query(query_text, doc_embeddings, documents, metadata_docs, k):
    logging.info(f"[process_query] Starting query processing")
    logging.info(f"[process_query] Query text: '{query_text}'")
    logging.info(f"[process_query] Number of documents: {len(documents)}")
    logging.info(f"[process_query] K value (top documents to retrieve): {k}")
    
    try:
        logging.info(f"[process_query] Creating embedding for query using ollama...")
        query_embedding = ollama.embed(model="nomic-embed-text", input=query_text)['embeddings'][0]
        logging.info(f"[process_query] Query embedding created successfully. Embedding dimensions: {len(query_embedding)}")
    except Exception as e:
        logging.error(f"[process_query] ERROR creating query embedding: {str(e)}", exc_info=True)
        raise
    
    try:
        logging.info(f"[process_query] Computing cosine similarity scores for all documents...")
        similarities = np.array([np.dot(query_embedding, emb) / (np.linalg.norm(query_embedding) * np.linalg.norm(emb)) for emb in doc_embeddings])
        logging.info(f"[process_query] Similarity scores computed. Min: {similarities.min():.4f}, Max: {similarities.max():.4f}, Mean: {similarities.mean():.4f}")
    except Exception as e:
        logging.error(f"[process_query] ERROR computing similarities: {str(e)}", exc_info=True)
        raise
    
    try:
        logging.info(f"[process_query] Finding top {k} indices by similarity score...")
        top_indices = np.argsort(similarities)[-k:][::-1]
        logging.info(f"[process_query] Top indices found: {top_indices}")
        logging.info(f"[process_query] Top similarity scores: {[similarities[i] for i in top_indices]}")
    except Exception as e:
        logging.error(f"[process_query] ERROR finding top indices: {str(e)}", exc_info=True)
        raise
    
    try:
        retrieved_docs = [documents[i] for i in top_indices]
        retrieved_metadata = [metadata_docs[i] for i in top_indices]
        logging.info(f"[process_query] Successfully retrieved {len(retrieved_docs)} documents")
        logging.info(f"[process_query] Query processing completed successfully")
        return retrieved_docs, retrieved_metadata
    except Exception as e:
        logging.error(f"[process_query] ERROR retrieving documents: {str(e)}", exc_info=True)
        raise

def calculate_metrics(retrieved_indices, founddocswithmetadata, relevant_titles, k):
    logging.info(f"[calculate_metrics] Starting metrics calculation")
    logging.info(f"[calculate_metrics] K value: {k}")
    logging.info(f"[calculate_metrics] Number of relevant titles expected: {len(relevant_titles)}")
    logging.info(f"[calculate_metrics] Relevant titles: {relevant_titles}")
    
    try:
        logging.info(f"[calculate_metrics] Extracting titles from all metadata documents...")
        found_titles = [doc['title'] for doc in founddocswithmetadata]
        logging.info(f"[calculate_metrics] Found {len(found_titles)} titles from metadata. First 5: {found_titles[:5]}")
    except Exception as e:
        logging.error(f"[calculate_metrics] ERROR extracting titles from metadata: {str(e)}", exc_info=True)
        raise
    
    try:
        logging.info(f"[calculate_metrics] Matching found titles against relevant titles...")
        matches = [t for t in found_titles if any(rt.lower() in t.lower() for rt in relevant_titles)]
        logging.info(f"[calculate_metrics] Number of matches found: {len(matches)}")
        logging.info(f"[calculate_metrics] Matched titles: {matches}")
    except Exception as e:
        logging.error(f"[calculate_metrics] ERROR matching titles: {str(e)}", exc_info=True)
        raise
    
    try:
        logging.info(f"[calculate_metrics] Calculating Precision@{k}...")
        precision = len(matches) / k
        logging.info(f"[calculate_metrics] Precision@{k} = {len(matches)} / {k} = {precision:.4f}")
    except Exception as e:
        logging.error(f"[calculate_metrics] ERROR calculating precision: {str(e)}", exc_info=True)
        precision = 0.0
    
    try:
        logging.info(f"[calculate_metrics] Calculating Recall@{k}...")
        if len(relevant_titles) == 0:
            logging.warning(f"[calculate_metrics] WARNING: No relevant titles provided for recall calculation")
            recall = 0.0
        else:
            recall = len(matches) / len(relevant_titles)
            logging.info(f"[calculate_metrics] Recall@{k} = {len(matches)} / {len(relevant_titles)} = {recall:.4f}")
    except Exception as e:
        logging.error(f"[calculate_metrics] ERROR calculating recall: {str(e)}", exc_info=True)
        recall = 0.0
    
    logging.info(f"[calculate_metrics] Final results - Precision: {precision:.4f}, Recall: {recall:.4f}, Matches: {len(matches)}")
    logging.info(f"[calculate_metrics] Metrics calculation completed successfully")
    return precision, recall,matches,found_titles
    
#@timer_decorator
def run_summarization_parallel(documents):
     long_document_indices = []
     long_document_docs = []
     logger.info(f"[run_summarization_parallel] Starting parallel summarization of {len(documents)} documents")
     with ThreadPoolExecutor(max_workers=5) as executor:
          logger.info(f"[run_summarization_parallel] Created ThreadPoolExecutor with 5 max workers")
          futures = {}
          for idx, doc in enumerate(documents):
               future = executor.submit(process_document,(idx,doc))
               futures[future] = idx
          logger.info(f"[run_summarization_parallel] Submitted {len(futures)} futures to executor")
          
          completed_count = 0
          for future in as_completed(futures):
               idx = futures[future]
               logger.info(f"[run_summarization_parallel] Future {idx} completed ({completed_count + 1}/{len(futures)})")
               result = future.result()
               returned_id, doccontent, original = result
               if original is not None:
                    documents[returned_id] = doccontent
                    long_document_indices.append(idx)
                    long_document_docs.append(original)
                    logger.info(f"[run_summarization_parallel] Document {returned_id} was summarized and replaced")
               else:
                    logger.info(f"[run_summarization_parallel] Document {returned_id} was within token limit, no changes")
               completed_count += 1
          
          logger.info(f"[run_summarization_parallel] All futures completed. {len(long_document_indices)} documents were summarized")
     return documents, long_document_indices, long_document_docs
            

logger.info("Starting RAG system with Ollama and Nomic Embed Text model")
logger.info("[STARTUP] Logging configured - output to console and rag_system.log")

def preparedocs(df, limit=1000):
    docs_with_metadata = []
    selected_columns=['title', 'seasonCount', 'releaseDate', 'description', 'genres', 'rating',  'director', 'writer', 'top_cast']
    df['document']= df[selected_columns].apply(lambda row: f"Title: {row['title']}, Description: {row['description']}, Cast: {row['top_cast']},Genre:{row['genres']},Writer:{row['writer']},Seasoncount:{row['seasonCount']},Rating:{row['rating']},ReleaseDate:{row['releaseDate']},Director:{row['director']}", axis=1)
    docs_with_metadata = df[['title','document']].head(limit).to_dict(orient='records')
    documents = [d['document'] for d in docs_with_metadata]
    return docs_with_metadata, documents

metadata_docs, documents = preparedocs(df, limit=limit)
logger.info(f"Prepared {len(documents)} documents for embedding.")
documents, long_document_indices, long_document_docs = run_summarization_parallel(documents)
logger.info("Completed document summarization and preparation.")
doc_embeddings = ollama.embed(model="nomic-embed-text", input=documents)['embeddings']
logger.info("[PROGRESS] Generated embeddings for all documents.")
logging.info("[MAIN] Successfully generated embeddings - proceeding to evaluation")

try:
    logger.info("[evaluation_loop] Opening and loading evaluation data from JSON file...")
    logger.info("[PROGRESS] Loading evaluation data from rag_test_queries.json...")
    with open("rag_test_queries.json", "r") as d:
        data = json.load(d)
    logger.info("[evaluation_loop] JSON file loaded successfully")
    logger.info("[PROGRESS] JSON loaded successfully")
except FileNotFoundError as e:
    logger.error(f"[evaluation_loop] ERROR: Evaluation file not found: {str(e)}", exc_info=True)
    logger.error(f"[ERROR] File not found: {str(e)}")
    raise
except json.JSONDecodeError as e:
    logger.error(f"[evaluation_loop] ERROR: Invalid JSON format in evaluation file: {str(e)}", exc_info=True)
    logger.error(f"[ERROR] Invalid JSON: {str(e)}")
    raise
except Exception as e:
    logger.error(f"[evaluation_loop] ERROR loading evaluation file: {str(e)}", exc_info=True)
    logger.error(f"[ERROR] Unexpected error loading file: {str(e)}")
    raise

try:
    logger.info("[evaluation_loop] Extracting first 5 queries from evaluation data...")
    test_queries = data['queries'][:5]
    logger.info(f"[evaluation_loop] Successfully extracted {len(test_queries)} test queries")
    logger.info(f"[PROGRESS] Extracted {len(test_queries)} test queries")
except KeyError as e:
    logger.error(f"[evaluation_loop] ERROR: 'queries' key not found in JSON data: {str(e)}", exc_info=True)
    logger.error(f"[ERROR] Missing 'queries' key in JSON: {str(e)}")
    raise
except Exception as e:
    logger.error(f"[evaluation_loop] ERROR extracting test queries: {str(e)}", exc_info=True)
    logger.error(f"[ERROR] Error extracting queries: {str(e)}")
    raise

logger.info("[PROGRESS] Starting main evaluation loop...")
logger.info("[evaluation_loop] Starting main evaluation loop...")
for idx, q in enumerate(test_queries, 1):
    logger.info(f"\n[evaluation_loop] Processing Query #{idx}")
    logger.info(f"\n[PROCESSING] Query #{idx}/{len(test_queries)}")
    
    try:
        logger.info(f"[evaluation_loop] Query #{idx}: Extracting correct/relevant titles...")
        correct_titles = [doc['title'] for doc in q['relevant_docs']]
        # Determine K dynamically based on the number of relevant documents for this query
        query_k = q['num_relevant']
        logger.info(f"[evaluation_loop] Query #{idx}: Found {len(correct_titles)} correct titles: {correct_titles}")
        logger.info(f"[evaluation_loop] Query #{idx}: Using K={query_k} (number of relevant documents)")
    except KeyError as e:
        logger.error(f"[evaluation_loop] Query #{idx} ERROR: Missing 'relevant_docs' or 'title' key: {str(e)}", exc_info=True)
        logger.error(f"[ERROR] Query #{idx}: Missing key in JSON: {str(e)}")
        continue
    except Exception as e:
        logger.error(f"[evaluation_loop] Query #{idx} ERROR extracting correct titles: {str(e)}", exc_info=True)
        logger.error(f"[ERROR] Query #{idx}: Error extracting titles: {str(e)}")
        continue
    
    try:
        logger.info(f"[evaluation_loop] Query #{idx}: Calling process_query function...")
        logger.info(f"  [STEP 1/3] Retrieving top {query_k} documents...")
        retrieved_docs,meta_docs = process_query(q['query'], doc_embeddings=doc_embeddings, documents=documents,metadata_docs=metadata_docs, k=query_k)
        logger.info(f"[evaluation_loop] Query #{idx}: process_query returned {len(retrieved_docs)} documents")
        logger.info(f"  [STEP 1/3] OK Retrieved {len(retrieved_docs)} documents")
    except Exception as e:
        logger.error(f"[evaluation_loop] Query #{idx} ERROR in process_query: {str(e)}", exc_info=True)
        logger.error(f"[ERROR] Query #{idx}: Error in process_query: {str(e)}")
        continue
    
    try:
        logger.info(f"[evaluation_loop] Query #{idx}: Calling calculate_metrics function...")
        logger.info(f"  [STEP 2/3] Calculating metrics...")
        precision, recall, matches, found_titles = calculate_metrics(retrieved_docs, meta_docs, correct_titles, k=query_k)
        logger.info(f"[evaluation_loop] Query #{idx}: Metrics calculated successfully - Precision: {precision:.4f}, Recall: {recall:.4f}")
        logger.info(f"  [STEP 2/3] OK Metrics calculated")
    except Exception as e:
        logger.error(f"[evaluation_loop] Query #{idx} ERROR in calculate_metrics: {str(e)}", exc_info=True)
        logger.error(f"[ERROR] Query #{idx}: Error in calculate_metrics: {str(e)}")
        continue
    
    try:
        logger.info(f"[evaluation_loop] Query #{idx}: Logging final results...")
        logger.info(f"  [STEP 3/3] Displaying results...")
        logger.info(f"\n{'='*80}")
        logger.info(f"Query #{idx}: {q['query']}")
        logger.info(f"{'='*80}")
        logger.info(f"Precision@{query_k}: {precision:.4f}")
        logger.info(f"Recall@{query_k}: {recall:.4f}")
        logger.info(f"Number of Matches: {len(matches)}")
        logger.info(f"Correct Titles: {correct_titles}")
        logger.info(f"Found Titles: {found_titles}")
        logger.info(f"Matched Titles: {matches}")
        logger.info(f"{'='*80}\n")
        logger.info(f"  [STEP 3/3] OK Results displayed")
        logger.info(f"[evaluation_loop] Query #{idx} completed successfully")
    except Exception as e:
        logger.error(f"[evaluation_loop] Query #{idx} ERROR logging results: {str(e)}", exc_info=True)
        logger.error(f"[ERROR] Query #{idx}: Error logging results: {str(e)}")
        continue

logger.info("\n[COMPLETE] All evaluation queries processed successfully")
logger.info("[evaluation_loop] All evaluation queries processed successfully")

with open("long_documents.txt", "w") as f:
    f.write(f"Long documents found at indices: {long_document_indices}\n")
    f.write(f"Long documents found at indices: {long_document_docs}\n")


profiler.disable()
