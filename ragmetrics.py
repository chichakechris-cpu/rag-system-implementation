import os
import pandas as pd
import logging 
import ollama 
from openai import OpenAI
import json
import re
import time 
from typing import List
from pydantic import BaseModel, RootModel, ValidationError, field_validator
from ragutility import (
    load_tvshow_dataset, log_dataset_profile,
    DatasetProcessor, logger
) 

class Query(BaseModel):
    query: str
    titles: List[str]

    @field_validator('titles')
    @classmethod
    def validate_titles_not_empty(cls, v):
        if not v:
            raise ValueError('titles must not be empty')
        return v

class QueryList(RootModel[List[Query]]):
    root: List[Query]
    
    @classmethod
    def validate_from_json(cls, json_text: str, max_queries: int, top_k: int):
        try:
            instance = cls.model_validate_json(json_text)
        except ValidationError as e:
            logger.error(f"[component2] Pydantic validation failed: {e}")
            raise
        
        if len(instance.root) != max_queries:
            error_msg = f"Expected {max_queries} queries, got {len(instance.root)}"
            logger.error(f"[component2] Query count validation failed: {error_msg}")
            raise ValueError(error_msg)
            
        for i, query in enumerate(instance.root):
            if len(query.titles) != top_k:
                error_msg = f"Query {i} expected {top_k} titles, got {len(query.titles)}"
                logger.error(f"[component2] Title count validation failed: {error_msg}")
                raise ValueError(error_msg)
                
        return instance

def convert_to_dict_list(query_list: QueryList) -> List[dict]:
    return [{"query": query.query, "titles": query.titles} for query in query_list.root]

dataset_processor = DatasetProcessor()
dataset = dataset_processor.csv_path

class FirstLLM:
    def __init__(self, top_k, model_name="tvclassifier", max_queries=10):
        self.model_name = model_name
        self.max_queries = max_queries
        self.top_k = top_k
        self.generated_queries = []
        logger.info(f"[component2] FirstLLM ready with model: {self.model_name}, top_k: {self.top_k}")
    
    def generate_queries(self, documents = load_tvshow_dataset(dataset, fill_value='N/A', low_memory=False)):
        logger.info("[component2] Starting query generation with Ollama LLM")
        prompt = f"""
max_queries: {self.max_queries}
top_k: {self.top_k}

Dataset:
{documents}
"""
        response = ollama.generate(model=self.model_name, prompt=prompt, format="json")
        logger.error(f"[component2] Raw LLM response: {response['response']}")
        validated_query_list = self._validate_queries(response['response'])
        self.generated_queries = convert_to_dict_list(validated_query_list)
        return self.generated_queries
    
    def _validate_queries(self, json_text):
        try:
            validated_queries = QueryList.validate_from_json(json_text, self.max_queries, self.top_k)
            logger.info(f"[component2] Successfully validated {len(validated_queries.root)} queries")
            return validated_queries
        except (ValidationError, ValueError) as e:
            logger.error(f"[component2] Validation failed: {e}")
            raise e

    def get_status_snapshot(self):
        return {
            "queries_generated": len(self.generated_queries),
            "target_query_count": self.max_queries,
            "generation_complete": len(self.generated_queries) == self.max_queries,
            "model_used": self.model_name
        }

