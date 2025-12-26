import streamlit as st
import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold
from PIL import Image
import io
import requests
import random

# --- Page Configuration ---
st.set_page_config(
    page_title="PackGen: Gemini 3 Edition",
    page_icon="🍌",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Custom CSS ---
st.markdown("""
<style>
    .stApp { background-color: #0e1117; color: #fafafa; }
    h1, h2, h3 { font-family: 'Helvetica Neue', sans-serif; font-weight: 700; color: #ffffff; }
    .stTextInput > div > div > input { background-color: #262730; color: white; border-radius: 8px; border: 1px solid #444; }
    .stButton > button {
        background: linear-gradient(90deg, #F4D03F, #E67E22);
        color: #000; border: none; border-radius: 8px; font-weight: 800;
        text-transform: uppercase; letter-spacing: 1px; transition: all 0.3s ease;
    }
    .stButton > button:hover { transform: scale(1.02); box-shadow: 0 4px 15px rgba(244, 208, 63, 0.4); color: #000; }
    section[data-testid="stSidebar"] { background-color: #16181e; }
</style>
""", unsafe_allow_html=True)

# --- Functions ---

def generate_native_gemini_image(api_key, reference_img, prompt, model_name):
    """
    Uses Gemini 3's native image generation capabilities (Nano Banana Pro).
    """
    genai.configure(api_key=api_key)
    
    # Configure strictly for image output
    generation_config = {
        "temperature": 0.4,
        "top_p": 1,
        "top_k": 32,
        "max_output_tokens": 2048,
    }
    
    safety_settings = {
        HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
    }

    model = genai.GenerativeModel(model_name=model_name, safety_settings=safety_settings)

    try:
        # Construct the multimodal prompt
        # We explicitly ask for an image in the prompt text as well to guide the model
        augmented_prompt = f"Generate a high-fidelity, photorealistic packaging image. {prompt}"
        
        inputs = [augmented_prompt]
        if reference_img:
            inputs.append(reference_img)

        # Call the API
        response = model.generate_content(inputs, generation_config=generation_config)
        
        # Check if we got an image back in the inline data
        if response.parts:
            for part in response.parts:
                if hasattr(part, "inline_data") and part.inline_data:
                    # Convert raw bytes to Image
                    image_bytes = part.inline_data.data
                    return Image.open(io.BytesIO(image_bytes)), "Native Generation Successful"
                
                # Handle case where it returns a URI (rare but possible in some versions)
                if hasattr(part, "file_data") and part.file_data:
                     return None, "Model returned a file URI (not supported in this demo yet)."

        # If we only got text back (fallback behavior)
        if response.text:
            return None, f"Model returned text instead of image: {response.text}"
            
    except Exception as e:
        return None, str(e)
    
    return None, "No image data found in response."

def get_gemini_text_response(api_key, image, prompt, model_name):
    """
    Standard text-only response for Prompt Engineering (Legacy/Fallback mode).
    """
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(model_name)
    try:
        if image:
            response = model.generate_content([prompt, image])
        else:
            response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"Error: {str(e)}"

def generate_image_with_pollinations(prompt_text, aspect_ratio="1:1"):
    """
    Fallback image generator (Pollinations AI).
    """
    dims = {"1:1": (1024, 1024), "16:9": (1280, 720), "9:16": (720, 1280)}
    width, height = dims.get(aspect_ratio, (1024, 1024))
    clean_prompt = prompt_text.replace("\n", " ").strip()[:1500] 
    encoded_prompt = requests.utils.quote(clean_prompt)
    url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width={width}&height={height}&nologo=true&seed={random.randint(0, 99999)}&model=flux"
    
    try:
        response = requests.get(url, timeout=30)
        if response.status_code == 200:
            return Image.open(io.BytesIO(response.content))
    except:
        return None

# --- Sidebar ---
with st.sidebar:
    st.image("https://em-content.zobj.net/source/microsoft-teams/337/banana_1f34c.png", width=50)
    st.title("Nano Banana Config")
    api_key = st.text_input("Gemini API Key", type="password")
    
    st.markdown("### 🧠 Brain Engine")
    model_choice = st.selectbox(
        "Select Model Power",
        options=[
            "gemini-3-pro-image-preview", # The User's Requested Model
            "gemini-2.0-flash-exp",
            "gemini-1.5-pro-002"
        ],
        index=0,
        help="Select 'gemini-3-pro-image-preview' for direct native generation."
    )
    
    st.markdown("---")
    aspect_ratio = st.select_slider("Aspect Ratio", options=["1:1", "16:9", "9:16"], value="1:1")

# --- Main Interface ---
st.title("📦 PackGen: Gemini 3 Edition")
st.markdown(f"### Powered by: `{model_choice}`")

col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("1. Input Specs")
    uploaded_file = st.file_uploader("Reference Image", type=["jpg", "png", "webp"])
    reference_image = Image.open(uploaded_file) if uploaded_file else None
    if reference_image: st.image(reference_image, caption="Reference", use_container_width=True)

    box_styles = ["Auto-Detect", "Custom Card Box", "Rigid Luxury Box", "Mylar Bag", "Glass Jar", "Eco Kraft Box"]
    selected_style = st.selectbox("Packaging Structure", box_styles)
    keyword = st.text_input("Product Keyword", placeholder="e.g., Cyberpunk Energy Drink")
    custom_instructions = st.text_area("Design Instructions", placeholder="e.g., Matte black, neon holographic text...")
    
    generate_btn = st.button("🍌 GENERATE DESIGN", use_container_width=True)

# --- Processing Logic ---
with col2:
    st.subheader("2. Visual Output")

    if generate_btn and api_key and keyword:
        # Check if we are using the Native Image model
        is_native_image_model = "image-preview" in model_choice
        
        with st.spinner(f"⚡ Processing with {model_choice}..."):
            
            # Common Prompt Construction
            style_txt = f"The packaging structure is {selected_style}." if selected_style != "Auto-Detect" else ""
            
            if is_native_image_model:
                # --- PATH A: Native Gemini 3 Image Generation ---
                native_prompt = f"""
                Create a photorealistic product shot of packaging for '{keyword}'.
                {style_txt}
                Design Style: {custom_instructions}
                Invent a unique, realistic brand name. Apply this branding to the packaging.
                Ensure the lighting is cinematic and the texture is high-fidelity.
                """
                
                final_image, status_msg = generate_native_gemini_image(api_key, reference_image, native_prompt, model_choice)
                
                if final_image:
                    st.image(final_image, caption="Generated by Gemini 3 Native", use_container_width=True)
                    st.session_state['last_image'] = final_image
                else:
                    st.error(f"Native Generation Failed: {status_msg}")
                    st.info("⚠️ Falling back to Prompt Engineering + Pollinations...")
                    is_native_image_model = False # Trigger fallback below

            if not is_native_image_model:
                # --- PATH B: Prompt Engineering (Fallback or older models) ---
                prompt_engineer_prompt = f"""
                You are a Packaging Designer.
                Product: {keyword}. {style_txt}. Instructions: {custom_instructions}.
                Task: Invent a brand name and write a detailed diffusion prompt for this packaging.
                Output: ONLY the prompt text.
                """
                
                # Get Text Prompt
                creative_prompt = get_gemini_text_response(api_key, reference_image, prompt_engineer_prompt, model_choice)
                
                if "Error" not in creative_prompt:
                    with st.expander("👀 Generated Prompt"):
                        st.write(creative_prompt)
                    
                    # Generate Image via Pollinations
                    final_image = generate_image_with_pollinations(creative_prompt, aspect_ratio)
                    if final_image:
                        st.image(final_image, caption="Generated via Pollinations", use_container_width=True)
                        st.session_state['last_image'] = final_image

    # Download Button
    if 'last_image' in st.session_state:
        buf = io.BytesIO()
        st.session_state['last_image'].save(buf, format="PNG")
        st.download_button("⬇️ Download Design", data=buf.getvalue(), file_name="packgen_result.png", mime="image/png", use_container_width=True)