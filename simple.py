from agents import Agent,Runner,OpenAIChatCompletionsModel,set_tracing_disabled
from openai import AsyncOpenAI
from dotenv import load_dotenv
import os
from instructions import instructions
import streamlit as st
import asyncio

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

st.title("Agent")

prompt = st.text_area("chat..")
if "history" not in st.session_state:
    st.session_state.history = []

if st.button("chat Start."):
    with st.spinner("Submitting your Chat, please wait..."):
        st.session_state.history.append({"role": "user", "content": prompt})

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
        prompt = ""
        
        st.session_state.history.append({"role": "assistant", "content": result.final_output})

        st.success("Reply from Complaint Assistant:")
        st.write(result.final_output)