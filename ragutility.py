import pandas as pd
import os 
import logging 
from transformers import AutoTokenizer
import ollama
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed

DEFAULT_SELECTED_COLUMNS = [
    'title',
    'seasonCount',
    'releaseDate',
    'description',
    'genres',
    'rating',
    'director',
    'writer',
    'top_cast'
]

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),  # Console output
        logging.FileHandler('rag_system.log')  # File output
    ]
)
logger = logging.getLogger(__name__)

def load_tvshow_dataset(csv_path, fill_value="N/A", low_memory=False):
    
    if not os.path.exists(csv_path):
        logger.error(f"CSV file not found at path: {csv_path}")
        raise FileNotFoundError(f"CSV file not found at path: {csv_path}")
    logger.info(f"[dataset] Loading CSV file from path: {csv_path}")
    df = pd.read_csv(csv_path, low_memory=low_memory)
    logger.info(f"[dataset] DataFrame loaded with shape: {df.shape}")
    return df.fillna(fill_value)


def log_dataset_profile(df):
    
    rows, cols = df.shape
    logger.info(f"[dataset_profile] Rows: {rows}, Columns: {cols}")
    null_percentage = (df.isna().sum() / len(df) * 100).sort_values(ascending=False)
    logger.info("[dataset_profile] Top columns by null percentage:")
    for column, percentage in null_percentage.head(5).items():
        logger.info(f"[dataset_profile] {column}: {percentage:.2f}% null values")


def prepare_documents(df, limit=1000, selected_columns=None):
    columns = selected_columns or DEFAULT_SELECTED_COLUMNS
    missing_columns = [col for col in columns if col not in df.columns]
    if missing_columns:
        raise KeyError(f"Missing required columns: {missing_columns}")
    df = df.copy()
    df['document'] = df[columns].apply(
        lambda row: (
            f"Title: {row['title']}, Description: {row['description']}, Cast: {row['top_cast']}, "
            f"Genre: {row['genres']}, Writer: {row['writer']}, SeasonCount: {row['seasonCount']}, "
            f"Rating: {row['rating']}, ReleaseDate: {row['releaseDate']}, Director: {row['director']}"
        ),
        axis=1
    )
    docs_with_metadata = df[['title', 'document']].head(limit).to_dict(orient='records')
    documents = [doc['document'] for doc in docs_with_metadata]
    logger.info(f"[documents] Prepared {len(documents)} documents for downstream tasks")
    return docs_with_metadata, documents


def summarize_documents_parallel(
    listofdocuments,
    token_limit=2030,
    tokenizer_model="nomic-ai/nomic-embed-text-v1.5",
    summary_model="myollama",
    max_workers=5,
    summary_prompt_template=None
):

    summary_prompt_template = (
            "Summarize the following document in 1500 words. "
            "Output only the summary text with no commentary:{doc}"
        )
    tokenizer = AutoTokenizer.from_pretrained(tokenizer_model, trust_remote_code=True)
    long_document_indices = []
    long_document_docs = []

    def worker(payload):
        idx, doc = payload
        token_count = len(tokenizer.encode(doc))
        if token_count > token_limit:
            prompt = summary_prompt_template.format(doc=doc)
            summary = ollama.generate(model=summary_model, prompt=prompt)['response']
            return idx, summary, doc
        return idx, doc, None

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(worker, (idx, doc)): idx for idx, doc in enumerate(listofdocuments)}
        for future in as_completed(futures):
            idx = futures[future]
            returned_id, doccontent, original = future.result()
            if original is not None:
                listofdocuments[returned_id] = doccontent
                long_document_indices.append(idx)
                long_document_docs.append(original)

    logger.info(f"[summaries] Summarized {len(long_document_indices)} long documents")
    return listofdocuments, long_document_indices, long_document_docs


def generate_document_embeddings(documents, model_name="nomic-embed-text"):
    
    logger.info(f"[embeddings] Generating embeddings with model: {model_name}")
    response = ollama.embed(model=model_name, input=documents)
    embeddings = response.get('embeddings', [])
    logger.info(f"[embeddings] Generated {len(embeddings)} embeddings")
    return embeddings


def process_query(query_text, doc_embeddings, documents, metadata_docs, k, embed_model="nomic-embed-text"):

    logger.info(f"[process_query] Processing query with k={k}")
    query_embedding = ollama.embed(model=embed_model, input=query_text)['embeddings'][0]
    similarities = np.array([
        np.dot(query_embedding, emb) / (np.linalg.norm(query_embedding) * np.linalg.norm(emb))
        for emb in doc_embeddings
    ])
    top_indices = np.argsort(similarities)[-k:][::-1]
    retrieved_docs = [documents[i] for i in top_indices]
    retrieved_metadata = [metadata_docs[i] for i in top_indices]
    logger.info(f"[process_query] Retrieved documents at indices: {top_indices}")
    return retrieved_docs, retrieved_metadata


def calculate_metrics(retrieved_docs, metadata_docs, relevant_titles, k):

    found_titles = [doc['title'] for doc in metadata_docs]
    matches = [title for title in found_titles if any(r.lower() == title.lower() for r in relevant_titles)]
    precision = len(matches) / k 
    recall = len(matches) / len(relevant_titles) 
    logger.info(
        f"[metrics] Precision@{k}: {precision:.4f}, Recall@{k}: {recall:.4f}, Matches: {len(matches)}"
    )
    return precision, recall, matches, found_titles


class DatasetProcessor:
    def __init__(self, csv_path=r"C:\Users\User\projects\rag retrieval projects\tvshows.csv",topk= 1 ):
        self.csv_path = csv_path
        self.topk = topk
        self.dataset= None

    def load_dataset(self, fill_value="N/A", low_memory=False):
        df = load_tvshow_dataset(self.csv_path, fill_value=fill_value, low_memory=low_memory)
        log_dataset_profile(df)
        docswithmetadata, documents = prepare_documents(df)
        documents, long_doc_indices, long_doc_docs = summarize_documents_parallel(documents)
        logger.info(f"First document in dataset: {documents[0] if documents else 'No documents'}")
        return documents ,docswithmetadata, long_doc_indices, long_doc_docs
