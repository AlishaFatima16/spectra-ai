import json
import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "llama-3.3-70b-versatile"


def analyze_peaks_with_ai(spectrum_type: str, peaks: list[dict]) -> dict:
    peaks_text = "\n".join([
        f"  - {p['label']} (intensity: {p['intensity']:.2f})"
        for p in peaks
    ])

    system_prompt = (
        "You are an expert analytical chemist specializing in spectroscopic analysis. "
        "You provide detailed, accurate chemical reasoning for spectral peaks. "
        "Always respond in valid JSON format only. No markdown, no extra text."
    )

    user_prompt = f"""Analyze these {spectrum_type} spectrum peaks and assign functional groups.

Peaks detected:
{peaks_text}

Return a JSON object with this exact structure:
{{
  "assignments": [
    {{
      "peak_label": "1715 cm⁻¹",
      "functional_group": "C=O carbonyl",
      "bond_vibration": "C=O stretching vibration",
      "reasoning": "The absorption at 1715 cm⁻¹ falls within the typical carbonyl stretch range of 1700-1750 cm⁻¹. This position suggests a carboxylic acid or ketone.",
      "confidence": 0.92
    }}
  ],
  "spectrum_summary": "Brief summary of key chemical features found in this spectrum"
}}

Include one assignment per peak. Only return the JSON, nothing else."""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0.2,
        max_tokens=2048,
        response_format={"type": "json_object"}
    )

    return json.loads(response.choices[0].message.content)


def combine_spectral_evidence(all_analyses: list[dict]) -> dict:
    evidence_text = ""
    for analysis in all_analyses:
        spec_type = analysis["spectrum_type"]
        summary = analysis.get("summary", "")
        groups = [a["functional_group"] for a in analysis.get("assignments", [])]
        evidence_text += f"\n{spec_type}: {summary}\n  Groups found: {', '.join(groups)}\n"

    system_prompt = (
        "You are an expert analytical chemist. "
        "Based on multi-spectral evidence, determine the compound class. "
        "Respond in valid JSON only. No markdown, no extra text."
    )

    user_prompt = f"""Given this combined spectral evidence across multiple spectra, determine the compound class:

{evidence_text}

Return this exact JSON structure:
{{
  "compound_class": "aromatic carboxylic acid",
  "key_functional_groups": ["carbonyl", "hydroxyl", "aromatic ring"],
  "combined_reasoning": "Detailed explanation combining all spectral clues and how they point to this compound class."
}}

Only return the JSON, nothing else."""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0.2,
        max_tokens=1024,
        response_format={"type": "json_object"}
    )

    return json.loads(response.choices[0].message.content)