# How to Run Pytest

Pytest is a popular testing framework for Python. Here's a quick guide on how to run tests.

## Prerequisites

Make sure you have pytest installed:
```bash
pip install pytest
```

## Running Tests

### 1. Run All Tests in a File

To run all tests contained within a specific Python test file, navigate to your project's root directory in the terminal and execute:

```bash
pytest your_test_file.py
```

Replace `your_test_file.py` with the actual name of your test file (e.g., `test_createragmetrics.py`).

### 2. Run All Tests in a Specific Test Class

If you want to run all tests within a particular test class inside a test file, use the following command:

```bash
pytest your_test_file.py::YourTestClass
```

Replace `your_test_file.py` with your test file and `YourTestClass` with the name of the test class you want to run (e.g., `test_createragmetrics.py::TestFirstLLM`).

### 3. Run a Specific Test Function within a Test Class

To run a single test function within a test class, specify both the class and the function name:

```bash
pytest your_test_file.py::YourTestClass::test_your_function_name
```

Replace `your_test_file.py`, `YourTestClass`, and `test_your_function_name` with the appropriate names (e.g., `test_createragmetrics.py::TestFirstLLM::test_generate_queries`).

## Examples

Given the `test_createragmetrics.py` file:

-   **Run all tests in `test_createragmetrics.py`:**
    ```bash
    pytest test_createragmetrics.py
    ```

-   **Run all tests in the `TestFirstLLM` class:**
    ```bash
    pytest test_createragmetrics.py::TestFirstLLM
    ```

-   **Run the `test_generate_queries` function within `TestFirstLLM` class:**
    ```bash
    pytest test_createragmetrics.py::TestFirstLLM::test_generate_queries
    ```
