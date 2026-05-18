import os
import PIL.Image
from google import genai

def analyze_skin_with_llm(image_path: str, additional_context: str = "") -> str:
    """
    Sends the image and context to Google GenAI for skin analysis.
    """
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        return "Error: GOOGLE_API_KEY environment variable not set. Please set it in .env file."

    try:
        client = genai.Client(api_key=api_key)
        
        # Load image with PIL
        if not os.path.exists(image_path):
            return "Error: Image file not found."
            
        image = PIL.Image.open(image_path)
        
        prompt = (
            "You are an expert dermatologist assistant. Analyze the provided facial skin image. "
            "Identify visible skin conditions, texture, pigmentation, and pores. "
            "Provide a concise summary of the skin condition and suggest general care recommendations. "
        )
        if additional_context:
            prompt += f"\nAdditional Context: {additional_context}"

        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=[prompt, image]
        )
        
        return response.text
    except Exception as e:
        return f"Error analyzing image with LLM: {str(e)}"
