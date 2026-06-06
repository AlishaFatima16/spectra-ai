import json
import os
import base64
import urllib.parse
import urllib.request
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "llama-3.3-70b-versatile"


def predict_structures(analysis_result: dict) -> dict:
    system_prompt = (
        "You are an expert chemist. Predict candidate molecular structures "
        "based on spectral evidence. Use only real, known compounds. "
        "Return valid SMILES strings. Respond in JSON only. No markdown, no extra text."
    )

    user_prompt = f"""Based on this spectral analysis, predict the top 3 most likely molecules:

Compound class: {analysis_result.get('compound_class', 'unknown')}
Key functional groups: {', '.join(analysis_result.get('key_functional_groups', []))}
Reasoning: {analysis_result.get('combined_reasoning', '')}

Return this exact JSON structure:
{{
  "candidates": [
    {{
      "name": "Benzoic acid",
      "iupac_name": "benzene-1-carboxylic acid",
      "smiles": "OC(=O)c1ccccc1",
      "molecular_formula": "C7H6O2",
      "molecular_weight": 122.12,
      "confidence": 0.85,
      "reasoning": "All spectral evidence is consistent with benzoic acid because...",
      "matching_features": ["carbonyl at 1715 cm⁻¹", "aromatic protons at 7.2-8.0 ppm", "M+ at 122 in MS"]
    }}
  ],
  "overall_reasoning": "Overall explanation of why these structures were selected."
}}

List candidates from most likely to least likely. Only return the JSON, nothing else."""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0.3,
        max_tokens=2048,
        response_format={"type": "json_object"}
    )

    return json.loads(response.choices[0].message.content)


def generate_molecule_image(smiles: str, molecule_name: str) -> str:
    """
    Generate molecule structure image using the free NIH CACTUS web service.
    No RDKit or any extra library needed.
    """
    encoded_smiles = urllib.parse.quote(smiles, safe="")
    url = (
        f"https://cactus.nci.nih.gov/chemical/structure/"
        f"{encoded_smiles}/image?width=400&height=300"
    )

    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "SpectraAI/1.0"}
        )
        with urllib.request.urlopen(req, timeout=15) as response:
            image_bytes = response.read()
        return base64.b64encode(image_bytes).decode("utf-8")

    except urllib.error.HTTPError as e:
        raise ValueError(f"CACTUS API error for '{molecule_name}': HTTP {e.code}")
    except urllib.error.URLError as e:
        raise ValueError(f"Network error generating image for '{molecule_name}': {e.reason}")
    except Exception as e:
        raise ValueError(f"Could not generate image for '{molecule_name}': {e}")