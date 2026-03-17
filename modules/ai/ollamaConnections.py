'''
Ollama (Local LLM) Connections
Provides local AI completion via Ollama for qualification checks and form questions.
Uses DeepSeek R1 or other locally installed models — no rate limits, no API costs.
'''

import requests
import re
from modules.helpers import print_lg, critical_error_log


def ollama_create_client(base_url: str = "http://localhost:11434", model: str = "deepseek-r1:14b"):
    """
    Verifies Ollama is running and the model is available.
    Returns a dict with connection info, or None on failure.
    """
    try:
        print_lg(f"Connecting to Ollama at {base_url}...")
        
        # Check if Ollama is running
        resp = requests.get(f"{base_url}/api/tags", timeout=5)
        resp.raise_for_status()
        
        available = resp.json().get("models", [])
        model_names = [m.get("name", "") for m in available]
        
        if not any(model in name for name in model_names):
            print_lg(f"Model '{model}' not found in Ollama. Available: {model_names}")
            print_lg(f"Install it with: ollama pull {model}")
            return None
        
        client = {
            "base_url": base_url,
            "model": model,
        }
        
        print_lg(f"---- OLLAMA CLIENT READY ----")
        print_lg(f"   URL: {base_url}")
        print_lg(f"   Model: {model}")
        print_lg(f"   No rate limits — runs locally")
        print_lg(f"-----------------------------")
        
        return client
    except requests.ConnectionError:
        print_lg("Ollama is not running! Start it with: ollama serve")
        return None
    except Exception as e:
        critical_error_log("Error connecting to Ollama", e)
        return None


def _strip_think_tags(text: str) -> str:
    """
    DeepSeek R1 outputs <think>...</think> reasoning blocks.
    Strip these to get just the final answer.
    """
    # Remove <think>...</think> blocks (including multiline)
    cleaned = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
    return cleaned.strip()


def ollama_completion(client: dict, prompt: str, timeout: int = 120) -> dict | str:
    """
    Sends a prompt to the local Ollama model and returns the response.
    Returns the response text, or a dict with 'error' key on failure.
    """
    if not client:
        return {"error": "Ollama client not available"}
    
    try:
        base_url = client["base_url"]
        model = client["model"]
        
        print_lg(f"Calling Ollama ({model}) locally...")
        
        resp = requests.post(
            f"{base_url}/api/generate",
            json={
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.3,      # Lower = more consistent
                    "num_predict": 2048,      # Max tokens
                }
            },
            timeout=timeout
        )
        resp.raise_for_status()
        
        result = resp.json().get("response", "")
        
        if not result:
            return {"error": "Empty response from Ollama"}
        
        # Strip <think> reasoning blocks from DeepSeek R1
        clean_result = _strip_think_tags(result)
        
        if not clean_result:
            # If stripping removed everything, use original
            clean_result = result
        
        return clean_result
        
    except requests.Timeout:
        print_lg(f"Ollama request timed out after {timeout}s")
        return {"error": f"Ollama timeout ({timeout}s)"}
    except Exception as e:
        critical_error_log("Error calling Ollama", e)
        return {"error": str(e)}


def ollama_answer_question(
    client: dict, question: str, options: list[str] | None = None,
    question_type: str = 'text',
    job_description: str = None, about_company: str = None,
    user_information_all: str = None
) -> str:
    """
    Answers a form question using the local Ollama model.
    Same signature as gemini_answer_question for drop-in compatibility.
    """
    if not client:
        return ""
    
    try:
        print_lg(f"Answering question using Ollama (local): {question}")
        
        user_info = user_information_all or ""
        
        prompt = f"""You are filling out a job application form. Answer the following question based on the candidate's information.

CANDIDATE INFORMATION:
{user_info[:2000]}

QUESTION: {question}
"""
        
        if options and question_type in ['single_select', 'multiple_select']:
            options_str = "\n".join(f"- {opt}" for opt in options)
            prompt += f"\nOPTIONS:\n{options_str}"
            if question_type == 'single_select':
                prompt += "\n\nSelect exactly ONE option. Reply with ONLY the option text, nothing else."
            else:
                prompt += "\n\nSelect the appropriate options. Reply with ONLY the selected options, one per line."
        else:
            prompt += "\n\nReply with ONLY the answer, nothing else. Be concise and direct."
        
        if job_description:
            prompt += f"\n\nJOB DESCRIPTION:\n{job_description[:2000]}"
        
        if about_company:
            prompt += f"\n\nABOUT COMPANY:\n{about_company[:1000]}"
        
        result = ollama_completion(client, prompt)
        
        if isinstance(result, dict):
            print_lg(f"   Ollama error for question: {result}")
            return ""
        
        return result.strip()
        
    except Exception as e:
        print_lg(f"Error answering question with Ollama: {e}")
        return ""
