
from agents import Agent, Runner, OpenAIChatCompletionsModel, set_tracing_disabled
from openai import AsyncOpenAI
from dotenv import load_dotenv
import os
import streamlit as st
import asyncio
from instructions import instructions

# Load API Key and Model
load_dotenv()
set_tracing_disabled(True)

API = os.getenv("GEMINI_API_KEY")
MODEL = "gemini-2.5-flash"

external_client = AsyncOpenAI(
    api_key=API,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
)

model = OpenAIChatCompletionsModel(
    model=MODEL,
    openai_client=external_client
)

quiz_agent = Agent(
    name="Quiz Agent",
    instructions=instructions,
    model=model
)

# Initialize Streamlit Session State
st.set_page_config(page_title="Quiz Agent", page_icon="🧠")
st.title("🧠 Quiz Agent")

if "step" not in st.session_state:
    st.session_state.step = 1
if "history" not in st.session_state:
    st.session_state.history = []

# Step 1: Collect Quiz Info
if st.session_state.step == 1:
    st.subheader("Step 1: Quiz Information")
    subject = st.text_input("Subject")
    topic = st.text_input("Topic")
    level = st.radio("Level", ["Easy", "Medium", "Hard"])

    if st.button("➡️ Next"):
        if subject and topic:
            st.session_state.quiz_info = {
                "subject": subject,
                "topic": topic,
                "level": level
            }
            st.session_state.step = 2
            st.rerun()
        else:
            st.warning("Please fill all the fields.")

# Step 2: Collect Student Info
elif st.session_state.step == 2:
    st.subheader("Step 2: Student Information")
    name = st.text_input("Name")
    student_class = st.text_input("Class")
    roll_no = st.text_input("Roll No")

    if st.button("▶️ Start Quiz"):
        if name and student_class and roll_no:
            st.session_state.student_info = {
                "name": name,
                "class": student_class,
                "roll_no": roll_no
            }
            st.session_state.step = 3
            # st.experimental_rerun()
        else:
            st.warning("Please enter all student details.")

# Step 3: Start Quiz with Agent
elif st.session_state.step == 3:
    st.subheader("Step 3: Quiz Time!")

    intro_prompt = f"""
Start a quiz for the following details:

Subject: {st.session_state.quiz_info['subject']}
Topic: {st.session_state.quiz_info['topic']}
Level: {st.session_state.quiz_info['level']}

Student Name: {st.session_state.student_info['name']}
Class: {st.session_state.student_info['class']}
Roll No: {st.session_state.student_info['roll_no']}
Begin the quiz with the first question.
"""

    st.text_area("Agent Prompt (auto-filled)", value=intro_prompt, height=200)

    if st.button("🚀 Start Now"):
        st.session_state.history.append({"role": "user", "content": intro_prompt})

        with st.spinner("Getting questions from the Quiz Agent..."):
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)

            result = loop.run_until_complete(
                Runner.run(
                    starting_agent=quiz_agent,
                    input=st.session_state.history
                )
            )

            st.session_state.history.append({"role": "assistant", "content": result.final_output})

            st.success("Quiz Started! Here's your first question:")
            st.markdown(result.final_output)

# Step 4 and Beyond: You can add more logic to handle questions one-by-one, score tracking, etc.

