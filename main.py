from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Union
import concurrent.futures
from fractions import Fraction

# Initialize FastAPI app
app = FastAPI(
    title="Matrix Row Reducer API",
    description="Calculates the Reduced Row Echelon Form (RREF) for multiple matrices concurrently.",
    version="1.0.0"
)

# --- Pydantic Models for Input/Output Validation ---
class MatrixRequest(BaseModel):
    # Expects a list of matrices. Each matrix is a list of rows. Each row is a list of numbers.
    matrices: List[List[List[Union[int, float]]]]

class MatrixResult(BaseModel):
    matrix_id: int
    log: str

class MatrixResponse(BaseModel):
    results: List[MatrixResult]

# --- Core RREF Logic ---
def format_matrix(matrix, step_description):
    """Helper function to format the matrix into a string log."""
    output = [f"\n--- {step_description} ---"]
    for row in matrix:
        formatted_row = [str(val) for val in row]
        output.append("[" + ", ".join(f"{val:>8}" for val in formatted_row) + "]")
    output.append("-" * (10 + len(matrix[0]) * 10))
    return "\n".join(output)

def get_rref_steps_threaded(m, matrix_id):
    """Calculates RREF and returns a formatted string log of all steps."""
    try:
        # Convert inputs to string first, then Fraction, to avoid floating point precision issues
        matrix = [[Fraction(str(val)) for val in row] for row in m]
        rows = len(matrix)
        cols = len(matrix[0])
        lead = 0
        
        log = [f"\n{'='*50}\nSTARTING REDUCTION FOR MATRIX {matrix_id}\n{'='*50}"]
        log.append(format_matrix(matrix, "Initial Matrix"))
        
        for r in range(rows):
            if lead >= cols:
                break
                
            i = r
            while matrix[i][lead] == 0:
                i += 1
                if i == rows:
                    i = r
                    lead += 1
                    if cols == lead:
                        log.append(f"\nFinal RREF Reached for Matrix {matrix_id}.\n{'='*50}")
                        # FIXED LINE BELOW: Changed 'return log' to 'return "\n".join(log)'
                        return "\n".join(log)
                        
            if i != r:
                matrix[i], matrix[r] = matrix[r], matrix[i]
                log.append(format_matrix(matrix, f"Swap R{r+1} <-> R{i+1}"))
                
            pivot = matrix[r][lead]
            if pivot != 1 and pivot != 0:
                matrix[r] = [val / pivot for val in matrix[r]]
                log.append(format_matrix(matrix, f"R{r+1} -> R{r+1} / ({pivot})"))
                
            for i in range(rows):
                if i != r:
                    factor = matrix[i][lead]
                    if factor != 0:
                        matrix[i] = [row_val - factor * pivot_val for row_val, pivot_val in zip(matrix[i], matrix[r])]
                        if factor > 0:
                            op_str = f"R{i+1} -> R{i+1} - ({factor}) * R{r+1}"
                        else:
                            op_str = f"R{i+1} -> R{i+1} + ({abs(factor)}) * R{r+1}"
                        log.append(format_matrix(matrix, op_str))
                        
            lead += 1
            
        log.append(f"\nFinal RREF Reached for Matrix {matrix_id}.\n{'='*50}")
        return "\n".join(log)
        
    except Exception as e:
        return f"Error processing matrix {matrix_id}: {str(e)}"
    
# --- FastAPI Endpoints ---
@app.post("/solve", response_model=MatrixResponse)
def solve_matrices(request: MatrixRequest):
    """
    Accepts a JSON payload of matrices, processes them in parallel, 
    and returns the step-by-step mathematical logs.
    """
    if not request.matrices:
        raise HTTPException(status_code=400, detail="No matrices provided in the request.")

    results = []
    
    # Process matrices concurrently using a ThreadPool
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(request.matrices)) as executor:
        # Submit tasks and map the future to the matrix ID (i + 1)
        future_to_id = {
            executor.submit(get_rref_steps_threaded, matrix, i + 1): i + 1
            for i, matrix in enumerate(request.matrices)
        }
        
        # Gather results as they complete
        for future in concurrent.futures.as_completed(future_to_id):
            matrix_id = future_to_id[future]
            log = future.result()
            results.append(MatrixResult(matrix_id=matrix_id, log=log))
            
    # Sort results so the response array matches the order of the request array
    results.sort(key=lambda x: x.matrix_id)
    
    return MatrixResponse(results=results)