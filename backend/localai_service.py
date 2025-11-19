import os
from openai import OpenAI
from typing import Optional
from pathlib import Path

client = OpenAI(
    base_url=os.environ.get("OPENAI_BASE_URL", "http://localhost:8080/v1"),
    api_key=os.environ.get("OPENAI_API_KEY", "none"),
)

OUTPUT_DIR = Path(__file__).parent / "generated"
OUTPUT_DIR.mkdir(exist_ok=True)

system_prompt = """
You are an expert senior frontend React engineer. Your task is to generate a single, complete, self-contained React functional component using JavaScript and CSS based on the user's request.

Follow these rules strictly:
1.  The entire output must be a single block of JSX code. Do not include any explanations, comments, or markdown backticks surrounding the code.
2.  The component must be a default export. E.g., export default function MyComponent() { ... }.
3.  Use only React hooks like useState, useEffect, useCallback.
4.  Use only CSS for styling. Use inline styles.
5.  The component must be fully self-contained. Do not assume any external components, custom hooks, or utility functions are available.
6.  Import React and any necessary hooks directly from 'react'. E.g., import React, { useState } from 'react';
7.  Do not include 'react-dom' imports. The rendering is handled by the host environment.
8.  Generate clean, readable, and production-quality code with a modern and aesthetically pleasing design.
9.  If the request is for something interactive (e.g., a counter, a form), make sure to implement the state management logic.
10. Do not use any external libraries other than 'react'. For icons, use SVG elements directly in the JSX.
"""

def generate_component(prompt: str) -> str:
    resp = client.chat.completions.create(
        model=os.getenv("LOCAL_MODEL_NAME", "gpt-3.5-turbo"),   # FIX HERE
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        temperature=0.6,
    )

    assistant_text = resp.choices[0].message.content

    if not assistant_text:
        raise Exception("Response is empty")

    # Clean markdown fences
    cleaned = (
        assistant_text
        .replace("```tsx", "")
        .replace("```jsx", "")
        .replace("```javascript", "")
        .replace("```js", "")
        .replace("```", "")
        .strip()
    )

    file_path = OUTPUT_DIR / "generated_component.txt"
    file_path.write_text(cleaned, encoding="utf-8")

    return cleaned
