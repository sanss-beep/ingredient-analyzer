import streamlit as st
from google import genai
from google.genai import types
from PIL import Image

# Page setup
st.set_page_config(page_title="IngriScan", page_icon="🧪", layout="centered")
st.title("IngriScan: Ingredient Analyzer")
st.write("Upload a photo of a food or skincare ingredient label to check for health risks, allergens, and eco-impact.")

# Load API key from Streamlit Secrets (or sidebar if running locally)
try:
    api_key = st.secrets["GEMINI_API_KEY"]
except Exception:
    api_key = st.sidebar.text_input("Enter Gemini API Key:", type="password")

# Replace this with the exact model name that worked on your key
MODEL_NAME = "gemini-3.8-flash"

# Prompt sent to Gemini along with the uploaded image
PROMPT = """
You are an evidence-based ingredient analyst for food, skincare, and household products. Analyze the ingredient list in the image and write an objective consumer report.

RULES:
1. If the image has no readable ingredient list or is too blurry, reply ONLY with: "Unable to analyze: Please upload a clearer photo of the full ingredient list."
2. Do NOT copy or transcribe the ingredient list word-for-word or in its original order. Paraphrase and group ingredients in your own words.
3. Base all warnings on scientific consensus (FDA, EFSA, WHO). Do not call safe basic ingredients (like water, salt, or citric acid) toxic. If a section has no real issues, say so clearly.
4. Identify whether the product is Food/Beverage, Skincare/Cosmetic, or Household, and only apply rules relevant to that category.

Use these exact headers:

### 🧪 1. INGREDIENT OVERVIEW
- **Product Type:** [Food/Beverage, Skincare/Cosmetic, or Household]
- Group ingredients into 3–5 simple categories (e.g., Base, Sweeteners/Actives, Stabilizers, Preservatives, Fragrance/Color) in plain English.

### ⚠️ 2. TOXIC & HEALTH ISSUES
List only genuine, evidence-backed concerns using this format:
- **[Ingredient] — Severity: [Low / Moderate / High]:** 1-sentence explanation of the risk.
*(If none exist, write: "No significant toxic or high-risk ingredients detected.")*

### 🥜 3. ALLERGEN DETECTION
- **Detected Allergens:** List major relevant allergens (Food: dairy, nuts, soy, gluten, eggs, sesame; Skincare: synthetic fragrance, essential oils, lanolin).
- **Trace Warnings:** Mention "may contain" labels only if visible.
*(If none apply, write: "No major common allergens detected.")*

### 💥 4. CONFLICT CHECKER
Mention any ingredients that react poorly together or worsen irritation/side effects (e.g., strong acids + retinoids in skincare, or stacked stimulants/sugar alcohols in food).
*(If none exist, write: "No significant ingredient conflicts detected.")*

### 🤥 5. DECEPTIVE MARKETING
Check for ingredient splitting (multiple hidden sugars), tiny amounts of advertised "hero" ingredients at the end of the list, or vague terms like "Fragrance" or unnamed "Vegetable Oil".
*(If the label is transparent, state that clearly.)*

### 🌍 6. ECO & BODY SCORE (1-10)
Start each score at 10 and deduct 1–3 points per major concern:
- **Body Score (X/10):** Based on health flags, heavy processing, or irritants.
- **Eco Score (X/10):** Based on non-biodegradable synthetics (microplastics, heavy silicones, PEGs) or uncertified palm oil.
- **Overall Score (X/10):** Average of both, followed by 2 sentences explaining the main reasons.

### ✅ 7. ALTERNATIVE RECOMMENDATIONS
Suggest 2 cleaner alternatives suited to this product type, with 1 sentence each explaining what harmful ingredient it avoids.
"""

# File upload
uploaded_file = st.file_uploader("Upload an ingredient label photo", type=["jpg", "jpeg", "png"])

if uploaded_file is not None:
    image = Image.open(uploaded_file)
    st.image(image, caption="Uploaded Image", use_container_width=True)

    if st.button("Analyze Ingredients", type="primary"):
        if not api_key:
            st.error("Please enter your Gemini API key in the sidebar.")
        else:
            with st.spinner("Analyzing ingredients..."):
                try:
                    # Resize large photos so the upload is faster
                    image.thumbnail((1024, 1024))

                    # Connect to Gemini and send both the prompt and image
                    client = genai.Client(api_key=api_key)
                    response = client.models.generate_content(
                        model=MODEL_NAME,
                        contents=[PROMPT, image],
                        config=types.GenerateContentConfig(temperature=0.3)
                    )

                    st.success("Analysis Complete!")
                    st.markdown(response.text)

                except Exception as e:
                    st.error(f"Something went wrong: {e}")