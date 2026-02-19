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
from ragutility import (
    load_tvshow_dataset, log_dataset_profile, prepare_documents,
    summarize_documents_parallel, generate_document_embeddings,
    process_query, calculate_metrics, logger
)

profiler = cProfile.Profile()
profiler.enable()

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

df = load_tvshow_dataset(csv_path, low_memory=False)
log_dataset_profile(df)
ic(df.shape)
df.info()
print("start of the core program")

            

logger.info("Starting RAG system with Ollama and Nomic Embed Text model")
logger.info("[STARTUP] Logging configured - output to console and rag_system.log")

metadata_docs, documents = prepare_documents(df, limit=limit)
logger.info(f"Prepared {len(documents)} documents for embedding.")
documents, long_document_indices, long_document_docs = summarize_documents_parallel(documents)
logger.info("Completed document summarization and preparation.")
doc_embeddings = generate_document_embeddings(documents)
logger.info("[PROGRESS] Generated embeddings for all documents.")
logging.info("[MAIN] Successfully generated embeddings - proceeding to evaluation")

try:
   
    with open("rag_test_queries.json", "r") as d:
        data = json.load(d)
    logger.info("[evaluation_loop] JSON file loaded successfully")
    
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
for idx, query in enumerate(test_queries, 1):
  
    
    try:
        
        correct_titles = [doc['title'] for doc in query['relevant_docs']]
        
        query_k = query['num_relevant']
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
        retrieved_docs,meta_docs = process_query(query['query'], doc_embeddings=doc_embeddings, documents=documents,metadata_docs=metadata_docs, k=query_k)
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
        logger.info(f"Query #{idx}: {query['query']}")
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
