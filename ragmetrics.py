import os
import pandas as pd
import logging 
import ollama 
from openai import OpenAI
import json
import re
import time 
from ragutility import (
    load_tvshow_dataset, log_dataset_profile,
    DatasetProcessor, logger
) 
dataset_processor = DatasetProcessor()
dataset = dataset_processor.csv_path
class FirstLLM:
    def __init__(self, top_k, model_name="tvclassifier", max_queries=10):
        self.model_name = model_name
        self.max_queries = max_queries
        self.top_k = top_k
        self.generated_queries = []
        logger.info(f"[component2] FirstLLM ready with model: {self.model_name}, top_k: {self.top_k}")
    
   
    def generate_queries(self, documents  = load_tvshow_dataset(dataset, fill_value='N/A', low_memory=False)):
        logger.info("[component2] Starting query generation with Ollama LLM")
        prompt = f"""
max_queries: {self.max_queries}
top_k: {self.top_k}

Dataset:
{documents}
"""
        response = ollama.generate(model=self.model_name, prompt=prompt)
        queries_json = _extract_json_with_regex(response['response'])
        logger.error(f"[component2] Raw LLM response: {response['response']}") 
        self.generated_queries = self._validate_queries(queries_json)
        return self.generated_queries
    
    
    def _validate_queries(self, json_text):
        try:
            queries = json.loads(json_text)
        except json.JSONDecodeError as e:
            logger.error(f"[component2] JSON decode error: {e}")
            raise e
           
        if len(queries) != self.max_queries:
            raise ValueError(f"Expected {self.max_queries} queries, got {len(queries)}")
            
        validated_queries = []
        for i, query in enumerate(queries):
            if not all(key in query for key in ['query', 'titles']):
                logger.warning(f"[component2] Query {i} missing required fields, skipping")
                continue
                
            if len(query['titles']) != self.top_k:
                logger.warning(f"[component2] Query {i} has {len(query['titles'])} titles, expected {self.top_k}")
                
            validated_queries.append(query)
            
        logger.info(f"[component2] Validated {len(validated_queries)} queries")
        return validated_queries

    def get_status_snapshot(self):
        return {
            "queries_generated": len(self.generated_queries),
            "target_query_count": self.max_queries,
            "generation_complete": len(self.generated_queries) == self.max_queries,
            "model_used": self.model_name
        }
    
def _extract_json_with_regex(raw_text):
    pattern = r'\[.*?\]'
    matches = re.findall(pattern, raw_text, re.DOTALL)
    if not matches:
        raise ValueError("No JSON array found in LLM response")
    else:
        logger.info(f"the found match is {matches[0]}")
        return matches[0]

