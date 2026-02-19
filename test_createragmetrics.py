import pytest
import import_ipynb
import nbimporter 
import json
import os
import sys
from unittest.mock import Mock, patch, MagicMock
import pandas as pd
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from ragmetrics import FirstLLM
from ragutility import DatasetProcessor, load_tvshow_dataset, prepare_documents


class TestFirstLLM:

    def test_check_generate_queries_output(self):
        """Method to check and log the output of generate_queries using real documents"""
        processor = DatasetProcessor(topk=5)
        documents = load_tvshow_dataset(processor.csv_path, fill_value='N/A', low_memory=False)
        first_llm = FirstLLM(top_k=5, max_queries=20)
        queries = first_llm.generate_queries(documents)
        
        print(f"\nGenerated Queries Output:\n{json.dumps(queries, indent=2)}")


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])