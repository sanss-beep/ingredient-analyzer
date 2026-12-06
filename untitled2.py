import time
import streamlit as st
from google import genai
from google.genai import types
from PIL import Image

# 1. Website Page Setup
st.set_page_config(page_title="IngriScan", page_icon="🍰💄", layout="centered")

# 2. Header & Instructions
st.title(" INGRISCAN: Ingredient Analyzer")
st.write("Upload a photo of any food or skincare ingredient list to reveal hidden toxins, allergens, and deceptive marketing!")

# 3. API Key Setup (Safe on both Streamlit Cloud and locally)
st.sidebar.header("Project Settings")
api_key = ""
try:
    if "GEMINI_API_KEY" in st.secrets:
        api_key = st.secrets["GEMINI_API_KEY"]
        st.sidebar.success("API Key loaded securely.")
except Exception:
    pass

if not api_key:
    api_key = st.sidebar.text_input("Paste Gemini API Key:", type="password")

# 4. Auto-Discover REAL Active Models on Your Exact API Key (Zero Guessing)
@st.cache_data(ttl=600, show_spinner=False)
def get_live_models(key):
    try:
        c = genai.Client(api_key=key)
        found = []
        skip_words = (
            "embedding", "imagen", "veo", "tts", "audio", "aqa",
            "robotics", "computer-use", "deep-research", "live"
        )
        for m in c.models.list():
            name = (m.name or "").replace("models/", "")
            actions = getattr(m, "supported_actions", None) or []
            supports_gen = ("generateContent" in actions) if actions else True
            if supports_gen and "gemini" in name.lower() and not any(w in name.lower() for w in skip_words):
                found.append(name)

        found.sort(reverse=True)  # Newest versions first
        flash_lite = [m for m in found if "flash-lite" in m]
        flash = [m for m in found if "flash" in m and "flash-lite" not in m]
        other = [m for m in found if "flash" not in m]
        ordered = flash_lite + flash + other
        return ordered if ordered else ["gemini-3.8-flash"]
    except Exception:
        return ["gemini-3.8-flash"]

available_models = get_live_models(api_key) if api_key else []
selected_mode = st.sidebar.selectbox(
    "🤖 AI Model:",
    ["Auto (Best Available)"] + available_models
)
if available_models:
    st.sidebar.caption(f"Detected {len(available_models)} live models on your key.")


# 5. Image Upload Button
uploaded_file = st.file_uploader("📸 Upload or Take a Photo of an Ingredient Label", type=["jpg", "jpeg", "png"])

# 6. Display Image & Analyze
if uploaded_file is not None:
    image = Image.open(uploaded_file)
    st.image(image, caption="Uploaded Label", use_container_width=True)

    if st.button("Analyze Ingredients", type="primary", use_container_width=True):
        if not api_key:
            st.error("Please add your API key in Streamlit Secrets or the sidebar first!")
        else:
            with st.spinner("🔬 Scanning chemicals, checking conflicts, and calculating Eco-Score..."):
                try:
                    client = genai.Client(api_key=api_key)

                    # Resize large phone photos for faster, more reliable uploads
                    api_image = image.copy()
                    api_image.thumbnail((1024, 1024))

                    prompt = """
                    You are an evidence-based product ingredient analyst specializing in food nutrition, cosmetic chemistry, and toxicology. Analyze the ingredient list shown in the image and generate a clear, objective consumer report.

### STRICT RULES
1. IMAGE CHECK: If the image does not contain a readable ingredient list (or is too blurry/cropped to read reliably), STOP immediately and reply only with: "Unable to analyze: Please upload a clearer, closer photo of the full ingredient list." Do not guess missing ingredients.
2. COPYRIGHT & RECITATION SAFETY: Do NOT copy, transcribe, or reproduce the ingredient list word-for-word or in its original printed sequence. Always synthesize, group, and paraphrase in your own words.
3. NO FEAR-MONGERING OR HALLUCINATIONS: Base all flags on established scientific consensus (FDA, EFSA, WHO, dermatological standards). Do not label standard, safe ingredients (e.g., water, citric acid, tocopherol, basic salts) as toxic. If a section has no genuine issues, state that clearly instead of inventing problems.
4. PRODUCT DETECTION: Silently determine whether the item is a **Food/Beverage**, **Skincare/Cosmetic**, or **Household Product**, and apply ONLY the safety, allergen, and conflict standards relevant to that category.

Format your response using these exact headers and structure:

### 🧪 1. INGREDIENT OVERVIEW
- **Product Type:** [Food/Beverage, Skincare/Cosmetic, or Household]
- Group the detected ingredients into 3–5 functional categories in plain English (e.g., Base/Solvent, Primary Actives/Nutrients, Sweeteners/Emollients, Stabilizers/Emulsifiers, Preservatives, Color/Fragrance). Paraphrase and reorder them—never mirror the package order.

### ⚠️ 2. TOXIC & HEALTH ISSUES
Flag only genuine, evidence-backed concerns (e.g., trans fats, high added sugars/sodium, artificial food dyes, brominated oils for food; parabens, phthalates, formaldehyde-releasers, harsh sulfates, drying alcohols for cosmetics).
For each flagged item, use this format:
- **[Ingredient/Group] — Severity: [Low / Moderate / High]:** 1-sentence plain-English explanation of the specific health or irritation risk.
*(If no meaningful health concerns are present, write: "No significant toxic or high-risk ingredients detected.")*

### 🥜 3. ALLERGEN DETECTION
- **Detected Allergens:** List major allergens relevant to the product type (Food: milk/dairy, nuts, soy, gluten/wheat, eggs, sesame, shellfish; Cosmetics: synthetic fragrance/parfum, essential oils, linalool/limonene, lanolin, propolis).
- **Trace / Cross-Contamination:** Mention "may contain" warnings only if visibly printed on the label.
*(If none apply, write: "No major common allergens detected in the visible text.")*

### 💥 4. CONFLICT CHECKER
Identify genuine internal formulation conflicts or compounding effects (e.g., Skincare: strong exfoliating acids paired with retinoids or high-concentration fragrance; Food: stacked stimulants like caffeine + guarana, or multiple sugar alcohols that compound digestive distress).
*(If the ingredients do not negatively interact, write: "No significant ingredient conflicts detected in this formula.")*

### 🤥 5. DECEPTIVE MARKETING
Check for common labeling tactics:
- **Ingredient Splitting:** Listing multiple forms of the same unhealthy component (e.g., cane sugar, maltodextrin, corn syrup) separately to push it lower on the list.
- **Fairy Dusting:** Placing highlighted "hero" ingredients (e.g., aloe, vitamins, plant extracts) near the very end below preservatives/fragrance (typically under 1%).
- **Vague Umbrella Terms:** Unspecified terms like "Fragrance/Parfum", "Natural Flavors", or unnamed "Vegetable Oil".
*(If the label is transparent and uses none of these tactics, state that clearly.)*

### 🌍 6. ECO & BODY SCORE (1-10)
Calculate scores strictly using this deduction rubric (start each at 10):
- **Body Score (X/10):** Deduct 1–3 points per moderate/high health flag, ultra-processed filler overload, or hidden sugar/irritant stack.
- **Eco Score (X/10):** Deduct 1–3 points for non-biodegradable synthetics (microplastics, heavy silicones, PEGs), uncertified palm oil, or environmentally persistent chemical preservatives/UV filters.
- **Overall Score (X/10):** Average of both scores, followed by exactly 2 sentences explaining the biggest factors driving the rating up or down.

### ✅ 7. ALTERNATIVE RECOMMENDATIONS
Suggest 2 realistic, cleaner alternatives suited to this exact product type (either specific cleaner product categories/formulations or well-known cleaner swaps). For each option, specify in 1 sentence which problematic ingredient(s) from the scanned product it avoids.
                    """

                    if selected_mode == "Auto (Best Available)":
                        models_to_try = available_models[:6] if available_models else ["gemini-3.8-flash"]
                    else:
                        models_to_try = [selected_mode]

                    response = None
                    used_model = None
                    error_log = []

                    for model_name in models_to_try:
                        try:
                            response = client.models.generate_content(
                                model=model_name,
                                contents=[prompt, api_image],
                                config=types.GenerateContentConfig(
                                    temperature=1.0,
                                    top_p=0.95
                                )
                            )
                            used_model = model_name
                            break
                        except Exception as e:
                            error_log.append(f"- **`{model_name}`**: {e}")
                            time.sleep(1)

                    if response is None:
                        st.error("All available models failed. Exact breakdown:")
                        st.markdown("\n".join(error_log))
                    elif response.text is None:
                        st.error(f"⚠️ The AI blocked the response! Reason: {response.candidates[0].finish_reason}")
                    else:
                        st.success(f"✅ Analysis Complete! (Powered by `{used_model}`)")
                        st.markdown("---")
                        st.markdown(response.text)

                except Exception as e:
                    st.error(f"An error occurred: {e}")

