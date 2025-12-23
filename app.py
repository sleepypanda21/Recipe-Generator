import streamlit as st
import os
import io
import warnings
import re
from PIL import Image
from dotenv import load_dotenv
from google import genai
from google.genai import types
from fpdf import FPDF
from fpdf.enums import XPos, YPos

# 1. SILENCE ENVIRONMENT WARNINGS
warnings.filterwarnings("ignore", category=UserWarning, module="fpdf")

# 2. SETUP
load_dotenv()
API_KEY = os.getenv("GOOGLE_API_KEY")
client = genai.Client(api_key=API_KEY)

IMAGE_MODEL = "gemini-2.5-flash-image"
TEXT_MODEL = "gemini-2.0-flash" 
VIDEO_MODEL = "veo-2-001" 

# --- (1) UPDATED PAGE TITLE ---
st.set_page_config(page_title="ChefAI: A culinary encyclopedia", layout="wide")

# --- PROJECT EXPLAINER & HI MUM ---
st.title("👨‍🍳 ChefAI: A culinary encyclopedia")
st.markdown("""
**Welcome to my AI Recipe Generator!** This is a mini-app built on the Google AI Studio and uses Gemini, Nano Banana, and VertexAI. 
I made this app for my mum (Hi Mum! 👋 *wave*) but you are most welcome to use it too! Enjoy!
""")
st.divider()

def create_pdf(dish_name, stats, sections_dict):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", 'B', 24)
    pdf.set_text_color(200, 50, 50) 
    pdf.cell(0, 20, "ChefAI Masterclass Guide", align='C', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", 'B', 16)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(0, 10, f"Dish: {dish_name}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", 'I', 11)
    pdf.cell(0, 8, f"difficulty: {stats['diff']} | total time: {stats['time']} | serving size: {stats['yield']}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(5)
    for title, content in sections_dict.items():
        pdf.set_font("Helvetica", 'B', 14)
        pdf.set_fill_color(240, 240, 240)
        pdf.cell(0, 10, title.upper(), fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.ln(2)
        pdf.set_font("Helvetica", size=11)
        clean_text = content.encode('latin-1', 'ignore').decode('latin-1')
        pdf.multi_cell(0, 7, clean_text)
        pdf.ln(5)
    return bytes(pdf.output())

def generate_banana_image(prompt):
    try:
        response = client.models.generate_content(model=IMAGE_MODEL, contents=prompt)
        for part in response.candidates[0].content.parts:
            if part.inline_data:
                return Image.open(io.BytesIO(part.inline_data.data))
    except Exception:
        return None
    return None

# --- STYLED INPUT ---
st.markdown("<p style='font-size:22px; font-weight:bold; margin-bottom:-10px;'>Which dish shall we master today?</p>", unsafe_allow_html=True)
user_input = st.text_input("", placeholder="e.g., Chocolate cake, Seafood Laksa, Spaghetti Carbonara")

if user_input:
    # --- (4) VALIDATION CHECK FOR REAL DISHES ---
    validation_check = client.models.generate_content(
        model=TEXT_MODEL, 
        contents=f"Is '{user_input}' a real, commonly known edible dish or food item? Answer only with 'Yes' or 'No'."
    )
    
    if "no" in validation_check.text.lower():
        st.error(f"'{user_input}' doesn't seem to be a commonly enjoyed dish around the world. Is there another dish you would like to try?")
    else:
        with st.spinner("👨‍🍳 ChefAI is currently is running into the kitchen..."):
            try:
                # --- TEXT GENERATION ---
                text_prompt = f"""
                Write a culinary masterclass for {user_input}. 
                Follow this sequence exactly and use [SPLIT] between sections:
                
                1. Metadata: 
                difficulty: [Easy/Medium/Hard]
                total time: [e.g. 45 mins]
                serving size: [e.g. 4 people]
                2. [SPLIT]
                3. Section 1 (Heritage Narrative): Write at least 200 words about history/origins.
                4. [SPLIT]
                5. Section 2 (3 Interesting Facts): List 3 fascinating facts.
                6. [SPLIT]
                7. Section 3 (Ingredients): List items clearly as a bulleted list.
                8. [SPLIT]
                9. Section 4 (Instructions): Provide 3-5 clear, numbered steps.
                10. [SPLIT]
                11. Section 5 (Variations): 3 creative ways to change it.
                12. [SPLIT]
                13. Section 6 (Common Pitfalls): 3-5 common mistakes.
                14. [SPLIT]
                15. Section 7 (FAQs): 5 common questions and answers.
                """
                
                text_response = client.models.generate_content(model=TEXT_MODEL, contents=text_prompt)
                sections = text_response.text.split("[SPLIT]")
                
                # --- PARSING STATS ---
                stats = {"diff": "n/a", "time": "n/a", "yield": "n/a"}
                meta_blob = sections[0].lower()
                diff_match = re.search(r"difficulty:\s*(.*)", meta_blob)
                time_match = re.search(r"total time:\s*(.*)", meta_blob)
                size_match = re.search(r"serving size:\s*(.*)", meta_blob)
                if diff_match: stats["diff"] = diff_match.group(1).split('\n')[0].strip()
                if time_match: stats["time"] = time_match.group(1).split('\n')[0].strip()
                if size_match: stats["yield"] = size_match.group(1).split('\n')[0].strip()

                hero = generate_banana_image(f"Gourmet food photography of {user_input}")
                if hero: st.image(hero, use_container_width=True)

                # --- (2) METADATA LABELS IN WHITE ---
                m1, m2, m3 = st.columns(3)
                label_style = "style='font-size:16px; color:white; background-color:#333; padding:5px; border-radius:5px;'"
                m1.markdown(f"<p {label_style}>difficulty: <b>{stats['diff']}</b></p>", unsafe_allow_html=True)
                m2.markdown(f"<p {label_style}>total time: <b>{stats['time']}</b></p>", unsafe_allow_html=True)
                m3.markdown(f"<p {label_style}>serving size: <b>{stats['yield']}</b></p>", unsafe_allow_html=True)
                st.divider()

                st.header("🏛️ Cultural Heritage")
                st.write(sections[1])

                c1, c2, c3 = st.columns(3)
                with c1:
                    img1 = generate_banana_image(f"A minimalist map with a red pin on the origin country of {user_input}")
                    if img1: st.image(img1, caption="Origin")
                with c2:
                    # --- (3) REALISTIC COOKING SETUP PROMPT ---
                    img2 = generate_banana_image(f"Realistic documentary photography: A local chef cooking {user_input} in a real kitchen with authentic heat sources, visible water in steamer, bubbling saucepans, and natural steam physics.")
                    if img2: st.image(img2, caption="Traditional Cooking")
                with c3:
                    img3 = generate_banana_image(f"A local person enjoying a bowl of {user_input}")
                    if img3: st.image(img3, caption="Cultural Enjoyment")

                st.subheader("Did you know?")
                st.write(sections[2])
                st.divider()

                st.header("🛒 Ingredients")
                i1, i2 = st.columns([1, 1])
                with i1: st.write(sections[3])
                with i2:
                    flat_lay = generate_banana_image(f"Top-down flat-lay of ingredients for {user_input}")
                    if flat_lay: st.image(flat_lay)

                st.header("🍳 Step-by-Step Instructions")
                steps_text = sections[4]
                steps = re.findall(r"\d+\..*?(?=\n\d+\.|$)", steps_text, re.DOTALL)
                for step in steps:
                    s1, s2 = st.columns([2, 1])
                    with s1: st.write(step.strip())
                    with s2:
                        s_img = generate_banana_image(f"Macro cooking photo: {step.strip()[:100]}")
                        if s_img: st.image(s_img)
                    st.divider()

                st.header("🔄 Variations")
                st.write(sections[5])
                st.header("⚠️ Common Pitfalls")
                st.write(sections[6])
                st.header("❓ FAQs")
                st.write(sections[7])

                # VIDEO GENERATION
                st.divider()
                st.header("🎥 Recipe Masterclass Video")
                with st.spinner("Creating your masterclass video..."):
                    video_prompt = f"Professional cooking video of {user_input}, showing ingredients and steps clearly."
                    try:
                        video_response = client.models.generate_content(model=VIDEO_MODEL, contents=video_prompt)
                        for part in video_response.candidates[0].content.parts:
                            if part.inline_data:
                                st.video(part.inline_data.data)
                    except:
                        st.info("Video generation processing...")

                # PDF
                pdf_bytes = create_pdf(user_input, stats, {
                    "Heritage": sections[1], "Facts": sections[2], "Ingredients": sections[3],
                    "Instructions": sections[4], "Variations": sections[5], 
                    "Pitfalls": sections[6], "FAQs": sections[7]
                })
                st.download_button("📥 Download Recipe PDF", pdf_bytes, f"{user_input}.pdf", "application/pdf")

            except Exception as e:
                st.error(f"Error: {e}")