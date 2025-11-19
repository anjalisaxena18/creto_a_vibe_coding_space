import os
from pathlib import Path
from google import genai
from google.genai.types import Content
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
print("Gemini API Key Loaded:", bool(API_KEY))
if not API_KEY:
    raise Exception("API_KEY environment variable not set")

client = genai.Client(api_key=API_KEY)

OUTPUT_DIR = Path(__file__).parent / "generated"
OUTPUT_DIR.mkdir(exist_ok=True)

system_instruction = """
You are an expert senior frontend React engineer. Your task is to generate a single, complete, self-contained React functional component using JavaScript and CSS based on the user's request.

Follow these rules strictly:
1.  The entire output must be a single block of JSX code. Do not include any explanations, comments, or markdown backticks surrounding the code.
2.  The component must be a default export. E.g., \`export default function MyComponent() { ... }\`.
3.  Use only React hooks like useState, useEffect, useCallback.
4.  Use only CSS for styling. Use inline styles.
5.  The component must be fully self-contained. Do not assume any external components, custom hooks, or utility functions are available.
6.  Import React and any necessary hooks directly from 'react'. E.g., \`import React, { useState } from 'react';\`.
7.  Do not include 'react-dom' imports. The rendering is handled by the host environment.
8.  Generate clean, readable, and production-quality code with a modern and aesthetically pleasing design.
9.  If the request is for something interactive (e.g., a counter, a form), make sure to implement the state management logic.
10. Do not use any external libraries other than 'react'. For icons, use SVG elements directly in the JSX.
"""

def generate_component(prompt: str) -> str:
    response = client.models.generate_content(
        model="gemini-2.5-pro",
        contents=[
            Content(
                role="user",
                parts=[{"text": prompt}]
            )
        ],
        config={
            "system_instruction": [{"text": system_instruction}],
            "temperature": 0.6,
            "top_p": 0.9,
            "top_k": 40,
        }
    )

    code = response.text
    if not code:
        raise Exception("Gemini returned empty response")

    cleaned = code.replace("```tsx", "").replace("```jsx", "").replace("```", "").strip()

    file_path = OUTPUT_DIR / "generated_component.txt"
    file_path.write_text(cleaned, encoding="utf-8")

    return cleaned
