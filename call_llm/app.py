import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from google import genai


PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env.txt")

st.set_page_config(
    page_title="The Pantry Table",
    page_icon="🍅",
    layout="wide",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Fraunces:opsz,wght@9..144,500;9..144,600&display=swap');

    :root {
        --ink: #202c27;
        --muted: #64736b;
        --leaf: #25634d;
        --tomato: #cb6045;
        --paper: #fbfaf6;
        --line: #e4e6dc;
    }
    .stApp {
        color: var(--ink);
        background-color: var(--paper);
        background-image: repeating-linear-gradient(
            0deg, transparent, transparent 39px, rgba(37, 99, 77, 0.035) 40px
        );
        font-family: 'DM Sans', sans-serif;
    }
    h1, h2, h3 { color: var(--ink); font-family: 'Fraunces', Georgia, serif; }
    h1 { font-size: 2.8rem; }
    [data-testid="stSidebar"] {
        background: #f0f2e9;
        border-right: 1px solid var(--line);
    }
    [data-testid="stSidebar"] h2 { font-size: 1.45rem; }
    .eyebrow {
        color: var(--tomato);
        font-size: 0.75rem;
        font-weight: 700;
        letter-spacing: 0.12em;
        text-transform: uppercase;
    }
    .stButton > button, [data-testid="stFormSubmitButton"] > button {
        min-height: 2.8rem;
        border: 0;
        border-radius: 5px;
        color: white;
        background: var(--leaf);
        font-weight: 700;
    }
    .stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {
        border: 0;
        color: white;
        background: #194b39;
    }
    [data-testid="stTextArea"] textarea, [data-testid="stTextInput"] input,
    [data-testid="stSelectbox"] [role="combobox"] {
        border-radius: 5px;
    }
    [data-testid="stMarkdownContainer"] hr { border-color: var(--line); }
    </style>
    """,
    unsafe_allow_html=True,
)


def generate_recipe(
    ingredients: list[str],
    cuisine: str,
    diet: str,
    servings: int,
    max_minutes: int,
    allergies: str,
) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is missing. Add it to the project root .env.txt file."
        )

    prompt = f"""Create one practical recipe using these available ingredients:
{", ".join(ingredients)}

Cuisine: {cuisine}
Diet: {diet}
Servings: {servings}
Maximum total time: {max_minutes} minutes
Allergies or ingredients to exclude: {allergies or "None specified"}

Use the available ingredients as the starting point and list any extra pantry
staples separately. Respect the diet and exclusions. If the time limit is tight,
choose a genuinely quick recipe. Format the answer with a recipe title, a short
description, prep and cook time, ingredients with amounts, and numbered steps.
Keep it concise and do not claim the recipe is medically safe for an allergy.
"""
    client = genai.Client(api_key=api_key)
    response = client.interactions.create(
        model="gemini-3.5-flash-lite",
        input=prompt,
    )
    if not response.output_text:
        raise RuntimeError("Gemini returned an empty recipe. Please try again.")
    return response.output_text


with st.sidebar:
    st.markdown('<p class="eyebrow">Your kitchen, your rules</p>', unsafe_allow_html=True)
    st.header("Build a recipe")
    with st.form("recipe_form"):
        ingredients_text = st.text_area(
            "What ingredients do you have?",
            placeholder="Chickpeas, spinach, lemon, garlic...",
            height=120,
            help="Separate ingredients with commas.",
        )
        cuisine = st.selectbox(
            "Cuisine",
            ["Any", "Indian", "Italian", "Mexican", "Mediterranean", "Japanese", "Thai"],
        )
        diet = st.selectbox(
            "Diet",
            ["No restriction", "Vegetarian", "Vegan", "Pescatarian", "Jain", "Gluten-free", "Dairy-free"],
        )
        servings = st.number_input("Servings", min_value=1, max_value=12, value=2)
        max_minutes = st.select_slider(
            "Maximum time",
            options=[15, 20, 30, 45, 60],
            value=30,
            format_func=lambda value: f"{value} min",
        )
        allergies = st.text_input(
            "Allergies or exclusions",
            placeholder="e.g. peanuts, shellfish",
        )
        submitted = st.form_submit_button("Generate recipe", use_container_width=True)

st.markdown('<p class="eyebrow">The Pantry Table · Gemini</p>', unsafe_allow_html=True)
st.title("Tonight, from your pantry.")
st.markdown("Good food starts with what you already have.")
st.divider()

if submitted:
    ingredients = [item.strip() for item in ingredients_text.split(",") if item.strip()]
    if not ingredients:
        st.warning("Add at least one ingredient in the panel to get started.")
    else:
        try:
            with st.spinner("Finding a delicious combination..."):
                st.session_state["recipe"] = generate_recipe(
                    ingredients=ingredients,
                    cuisine=cuisine,
                    diet=diet,
                    servings=int(servings),
                    max_minutes=max_minutes,
                    allergies=allergies.strip(),
                )
            st.session_state.pop("recipe_error", None)
        except Exception as error:
            st.session_state.pop("recipe", None)
            st.session_state["recipe_error"] = str(error)

if error_message := st.session_state.get("recipe_error"):
    st.error(error_message)
elif recipe := st.session_state.get("recipe"):
    st.markdown(recipe)
else:
    st.caption("Your next meal will show up here.")