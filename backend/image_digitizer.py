import base64
import json
import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
VISION_MODEL = "meta-llama/llama-4-maverick-17b-128e-instruct-fp8"


def digitize_spectrum_image(image_path: str, spectrum_type: str) -> str:
    """
    Use Groq vision model to read a spectrum image and extract
    peak positions as CSV data (x,y format).
    Much more accurate than pixel-based digitization.
    """
    # Read image and encode as base64
    with open(image_path, "rb") as f:
        image_bytes = f.read()
    b64_image = base64.b64encode(image_bytes).decode("utf-8")

    # Determine file extension for MIME type
    ext = os.path.splitext(image_path)[1].lower().strip(".")
    mime_map = {"jpg": "jpeg", "jpeg": "jpeg", "png": "png", "bmp": "bmp", "tif": "png", "tiff": "png"}
    mime_type = f"image/{mime_map.get(ext, 'png')}"

    # Axis units per spectrum type
    axis_info = {
        "IR":     "X axis is wavenumber in cm⁻¹ (typically 4000 on left to 400 on right). Y axis is % Transmittance (0-100) or Absorbance.",
        "NMR":    "X axis is chemical shift in ppm (typically 0-12 ppm, higher values on left). Y axis is signal intensity.",
        "MS":     "X axis is m/z ratio. Y axis is relative intensity (0-100%).",
        "UV-Vis": "X axis is wavelength in nm (typically 200-800 nm). Y axis is absorbance."
    }

    prompt = f"""This is a {spectrum_type} spectrum image.
{axis_info.get(spectrum_type, "")}

Look carefully at the graph and extract all significant peaks (absorption bands, signals, or peaks visible in the spectrum).

For each peak you can clearly see:
- Read the X axis value at the peak position as accurately as possible
- Read the Y axis value (intensity or transmittance) at that peak

Return ONLY a CSV with two columns: x_value,y_value
One peak per line. No headers, no extra text, no explanation.

Example format:
1715,0.15
3400,0.30
1450,0.55

Extract ALL visible significant peaks from the spectrum. Be as accurate as possible reading the axis values."""

    response = client.chat.completions.create(
        model=VISION_MODEL,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{b64_image}"
                        }
                    },
                    {
                        "type": "text",
                        "text": prompt
                    }
                ]
            }
        ],
        temperature=0.1,
        max_tokens=1024
    )

    csv_text = response.choices[0].message.content.strip()

    # Clean up any accidental markdown code blocks
    csv_text = csv_text.replace("```csv", "").replace("```", "").strip()

    return csv_text